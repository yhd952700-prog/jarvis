"""python-tuf 整套官方用法 POC（Actions 真跑，本机轻量可跑）。

官方 Metadata API 建四角色仓库（root/targets/snapshot/timestamp，
securesystemslib CryptoSigner Ed25519 签名）-> localhost 静态服务
-> Jarvis 单出口 src.upgrade.tuf_client 走官方 ngclient.Updater
refresh/get_targetinfo/download_target 全流程。
断言：正常 target 内容一致；篡改 target 字节后校验必须失败；
过期 timestamp 元数据必须被拒。密钥仅 POC 内存临时生成，
不落盘、不进仓，生产 root 密钥托管另行决策。
"""
from __future__ import annotations

import datetime as dt
import functools
import http.server
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from securesystemslib.signer import CryptoSigner  # noqa: E402
from tuf.api.metadata import Metadata, MetaFile, Root, Snapshot, TargetFile, Targets, Timestamp  # noqa: E402

from src.upgrade.tuf_client import TufNotReady, fetch_verified_target  # noqa: E402

ROLES = ("root", "targets", "snapshot", "timestamp")
TARGET_NAME = "jarvis-release.zip"
TARGET_BYTES = b"jarvis tuf poc target bytes\n"


def build_repo(repo: Path, *, timestamp_expired: bool = False) -> bytes:
    now = dt.datetime.now(dt.UTC).replace(microsecond=0)
    signers = {role: CryptoSigner.generate_ed25519() for role in ROLES}
    metadata_dir = repo / "metadata"
    targets_dir = repo / "targets"
    metadata_dir.mkdir(parents=True)
    targets_dir.mkdir(parents=True)
    (targets_dir / TARGET_NAME).write_bytes(TARGET_BYTES)
    # consistent_snapshot 官方布局：target 文件名带哈希前缀。
    import hashlib

    digest = hashlib.sha256(TARGET_BYTES).hexdigest()
    (targets_dir / f"{digest}.{TARGET_NAME}").write_bytes(TARGET_BYTES)

    root = Root(expires=now + dt.timedelta(days=365),
                consistent_snapshot=True)
    for role in ROLES:
        root.add_key(signers[role].public_key, role)

    targets = Targets(expires=now + dt.timedelta(days=30))
    targets.targets[TARGET_NAME] = TargetFile.from_data(
        TARGET_NAME, TARGET_BYTES)

    snapshot = Snapshot(expires=now + dt.timedelta(days=7))
    snapshot.meta["targets.json"] = MetaFile(version=targets.version)

    timestamp = Timestamp(
        expires=now - dt.timedelta(days=1) if timestamp_expired
        else now + dt.timedelta(days=1))
    timestamp.snapshot_meta = MetaFile(version=snapshot.version)

    signed = {}
    for role, obj in (("root", root), ("targets", targets),
                      ("snapshot", snapshot), ("timestamp", timestamp)):
        meta = Metadata(obj)
        meta.sign(signers[role])
        filename = ("timestamp.json" if role == "timestamp"
                    else f"{obj.version}.{role}.json")
        meta.to_file(str(metadata_dir / filename))
        signed[role] = (metadata_dir / filename).read_bytes()
    return signed["root"]


def serve(repo: Path):
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(repo))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def fetch(base: str, root: bytes, work: Path) -> Path:
    return fetch_verified_target(
        TARGET_NAME,
        metadata_dir=work / "metadata",
        metadata_base_url=f"{base}/metadata/",
        target_dir=work / "targets",
        target_base_url=f"{base}/targets/",
        bootstrap_root=root,
    )


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root_dir = Path(tmp)
        repo = root_dir / "repo"
        bootstrap = build_repo(repo)
        server, base = serve(repo)
        try:
            downloaded = fetch(base, bootstrap, root_dir / "client")
            assert downloaded.read_bytes() == TARGET_BYTES, downloaded
            print("tuf poc: verified target download PASS")

            for target_file in (repo / "targets").iterdir():
                target_file.write_bytes(b"X"*len(TARGET_BYTES))
            try:
                fetch(base, bootstrap, root_dir / "client2")
            except TufNotReady as exc:
                print(f"tuf poc: tampered target rejected PASS ({exc})")
            else:
                raise AssertionError("tampered target was accepted")
        finally:
            server.shutdown()

        expired_repo = root_dir / "expired-repo"
        expired_root = build_repo(expired_repo, timestamp_expired=True)
        server, base = serve(expired_repo)
        try:
            try:
                fetch(base, expired_root, root_dir / "client3")
            except TufNotReady as exc:
                print(f"tuf poc: expired timestamp rejected PASS ({exc})")
            else:
                raise AssertionError("expired timestamp was accepted")
        finally:
            server.shutdown()
    print("tuf poc PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
