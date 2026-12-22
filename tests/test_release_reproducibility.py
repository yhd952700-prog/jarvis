"""可重现打包：--released-at 钉死全部时间源，同树两次构建字节一致。

覆盖 Phase 3 repro 线修的三处未钉时间源：

1. ``make_release`` 外层清单 ``generated_at``（原 ``_now_iso()``）；
2. ``dev-path-report.txt`` 的「生成时间」；
3. ``console/console-build.json`` 的 ``built_at``（经
   ``console_provenance.write_canonical_dist_metadata(built_at=...)`` /
   ``write_build_metadata(built_at=...)`` 钉死；console 签章 built_at 与
   包内 marker 本就由 ``--released-at`` 覆盖）。

夹具复用 tests/test_upgrade_v5_release_pipeline.py 的最小安装树做法
（真实 console/ 正典 dist 原样复制 + 来源记录），但把 built_at 显式钉死。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import struct
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
RELEASED_AT = "2026-12-08T22:01:35+00:00"


def _load(name: str, relpath: str):
    spec = importlib.util.spec_from_file_location(name, REPO / relpath)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def provenance():
    return _load("repro_console_provenance", "packaging/console_provenance.py")


@pytest.fixture(scope="module")
def make_release():
    return _load("repro_make_release", "packaging/make_release.py")


_NODE_LICENSE_HEAD = (
    "Node.js is licensed for use as follows:\n\n\"\"\"\n"
    "Copyright Node.js contributors. All rights reserved.\n")


def _fake_pe(path: Path) -> None:
    """Minimal win-amd64 PE32+ form past the payload size floor."""
    header = bytearray(512)
    header[0:2] = b"MZ"
    struct.pack_into("<I", header, 0x3C, 0x80)
    header[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", header, 0x84, 0x8664)
    struct.pack_into("<H", header, 0x98, 0x20B)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(header) + b"\0" * (600 * 1024))


def _write_dual_engine_surface(app: Path, repo: Path) -> None:
    """A payload tree the real dual-engine gate accepts.

    make_release now runs dual_engine_payload.check_dual_engine_payload
    on the app tree: manifest/SBOM/sidecar must byte-match the source
    root and node.exe/LICENSE must match the registered hashes. The
    official node.exe is not in the repo, so -- exactly like
    tests/test_dual_engine_node_bundle.py -- the fixture registers a
    stand-in exe hash in its own manifest+SBOM and mirrors that
    surface into the fixture repo (the gate's source root, wired in
    _build). The gate itself runs for real; nothing is stubbed.
    """
    exe_bytes = b"fake official node.exe bytes"
    (app / "runtime-node").mkdir(parents=True, exist_ok=True)
    (app / "runtime-node" / "node.exe").write_bytes(exe_bytes)
    (app / "runtime-node" / "LICENSE").write_text(
        _NODE_LICENSE_HEAD, encoding="utf-8")
    _fake_pe(app / "go-engine" / "bin" / "jarvis-go-engine.exe")
    manifest = json.loads(
        (REPO / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))
    exe_sha = hashlib.sha256(exe_bytes).hexdigest()
    license_sha = hashlib.sha256(_NODE_LICENSE_HEAD.encode()).hexdigest()
    manifest["node"]["official_sha256"]["win-x64/node.exe"] = exe_sha
    manifest["node"]["license_sha256"] = license_sha
    registration = json.loads(
        (REPO / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    for entry in registration["components"]:
        if entry.get("name") == "node":
            entry["official_sha256"]["win-x64/node.exe"] = exe_sha
            entry["license_sha256"] = license_sha
    # manifest 校验器须在源根/安装根在位（dual gate fail-closed 查
    # src/dual_engine/manifest.py）；复制真校验器 + gate 声明进安装树
    # （源根不放 src/dual_engine，ported_into 目标核对以真源树为准，
    # 夹具最小 sidecar 不冒充全集登记目标）。
    validator_dir = app / "src" / "dual_engine"
    validator_dir.mkdir(parents=True, exist_ok=True)
    for name in ("manifest.py", "gate.py"):
        shutil.copy2(REPO / "src" / "dual_engine" / name,
                     validator_dir / name)
    for root in (app, repo):
        (root / "packaging").mkdir(parents=True, exist_ok=True)
        (root / "packaging" / "dual-engine-manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8")
        (root / "compliance").mkdir(parents=True, exist_ok=True)
        (root / "compliance" / "DUAL-ENGINE-SBOM.json").write_text(
            json.dumps(registration), encoding="utf-8")
        (root / "sidecar" / "src").mkdir(parents=True, exist_ok=True)
        for name in ("package.json", ".nvmrc", "tsconfig.json", "NOTICE.md"):
            shutil.copy2(REPO / "sidecar" / name, root / "sidecar" / name)
        (root / "sidecar" / "src" / "server.ts").write_text(
            'import "./budget-policy.ts";\nexport {};', encoding="utf-8")
        (root / "sidecar" / "src" / "budget-policy.ts").write_text(
            "export const budget = 1;", encoding="utf-8")

def _fixture_repo(root: Path) -> Path:
    """假仓库根：docs 白名单 3 文件 + console/ 正典 dist 原样复制。"""
    repo = root / "repo"
    for rel in ("docs/END-USER-GUIDE.md", "docs/USER-GUIDE.md", "docs/faq.md"):
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# fixture doc\n", encoding="utf-8")
    shutil.copytree(REPO / "console", repo / "console")
    return repo


def _fixture_app_tree(root: Path, repo: Path, version: str, released_at: str,
                      provenance, make_release) -> Path:
    app = root / "app"
    for rel in (
        "src/gateway/main.py",
        "src/gateway/chat.py",
        "src/upgrade/manager.py",
        "src/version.py",
    ):
        path = app / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# fixture\n", encoding="utf-8")
    (app / "src" / "gateway" / "contract.py").write_text(
        (REPO / "src" / "gateway" / "contract.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (app / "pyproject.toml").write_text(
        f'[project]\nname = "jarvis-ai-os"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    for name in (
        "capability-registry.yaml",
        "requirements.txt",
        "oss-registry.yaml",
        "Jarvis.bat",
        "START-HERE.txt",
        "THIRD-PARTY-NOTICES.txt",
        "sbom-cyclonedx.json",
        "LICENSE",
    ):
        (app / name).write_text("fixture\n", encoding="utf-8")
    (app / "assets").mkdir(parents=True, exist_ok=True)
    (app / "assets" / "jarvis.ico").write_bytes(b"\x00\x00\x01\x00")
    licenses = app / "licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    for name in make_release.APP_TREE_LICENSE_FILES:
        rel = name.split("/", 1)[1]
        (licenses / rel).write_text("license fixture\n", encoding="utf-8")
    shutil.copytree(repo / "console", app / "console")
    provenance.write_canonical_dist_metadata(
        app / "console", canonical_dir=repo / "console",
        version=version, built_at=released_at,
    )
    # 同步 make_release 的真实关键文件清单（含 ui2-workbench 两文件）：
    # 缺哪项补哪项桩，已造的真文件不动；门禁本身不降级。
    for rel in make_release.REQUIRED_RELEASE_FILES:
        path = app / rel
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# fixture\n", encoding="utf-8")
    # 双引擎随包面必须是真合格面（make_release 组装后完整性门），
    # 不能再用 "# fixture" 桩顶替 manifest/SBOM/sidecar/node/go。
    _write_dual_engine_surface(app, repo)
    return app


def _build(make_release, app: Path, out: Path, monkeypatch, repo: Path) -> Path:
    monkeypatch.setattr(make_release, "REPO_ROOT", repo)
    # dual_engine_payload 的源根默认是真仓库；夹具面登记的是 stand-in
    # node 哈希，源根须指向镜像了同一登记面的夹具 repo（门照常真跑）。
    dual = _load("dual_engine_payload", "packaging/dual_engine_payload.py")
    monkeypatch.setattr(dual, "REPO_ROOT", repo)
    args = argparse.Namespace(
        app_root=str(app),
        out=str(out),
        version=None,
        notes=None,
        channel="stable",
        released_at=RELEASED_AT,
        signing_key=None,
        strict_dev_paths=False,
        no_cli_check=True,  # 夹具 src 是桩，CLI 端到端在 build_release 演练里跑
    )
    assert make_release.build(args) == 0
    return out


def test_released_at_pins_all_timestamps(make_release, provenance, tmp_path, monkeypatch):
    version = "0.5.1"
    repo = _fixture_repo(tmp_path)
    app = _fixture_app_tree(tmp_path, repo, version, RELEASED_AT, provenance, make_release)
    out = _build(make_release, app, tmp_path / "release", monkeypatch, repo)

    manifest = json.loads((out / "JARVIS_RELEASE.json").read_text(encoding="utf-8"))
    assert manifest["generated_at"] == RELEASED_AT
    assert manifest["releases"][0]["released_at"] == RELEASED_AT

    report = (out / "dev-path-report.txt").read_text(encoding="utf-8")
    assert f"生成时间：{RELEASED_AT}" in report

    with zipfile.ZipFile(out / f"jarvis-{version}-upgrade.zip") as zf:
        marker = json.loads(zf.read("JARVIS_RELEASE.json").decode("utf-8"))
        assert marker["released_at"] == RELEASED_AT
        stamp = json.loads(zf.read("console/console-contract.json").decode("utf-8"))
        assert stamp["built_at"] == RELEASED_AT
        build_meta = json.loads(zf.read("console/console-build.json").decode("utf-8"))
        assert build_meta["built_at"] == RELEASED_AT
        for info in zf.infolist():
            assert info.date_time == make_release.FIXED_ZIP_TIME, info.filename


def test_two_builds_byte_identical(make_release, provenance, tmp_path, monkeypatch):
    version = "0.5.1"
    repo = _fixture_repo(tmp_path)
    app = _fixture_app_tree(tmp_path, repo, version, RELEASED_AT, provenance, make_release)
    out_a = _build(make_release, app, tmp_path / "release-a", monkeypatch, repo)
    out_b = _build(make_release, app, tmp_path / "release-b", monkeypatch, repo)

    for name in (f"jarvis-{version}-upgrade.zip", "JARVIS_RELEASE.json",
                 "dev-path-report.txt"):
        assert (out_a / name).read_bytes() == (out_b / name).read_bytes(), name


def test_provenance_built_at_param(provenance, tmp_path):
    canonical = tmp_path / "canonical"
    (canonical / "assets").mkdir(parents=True)
    (canonical / "index.html").write_text("<html>wb</html>\n", encoding="utf-8")
    (canonical / "assets" / "app.js").write_text("console.log('wb')\n", encoding="utf-8")
    dest = tmp_path / "dest"
    shutil.copytree(canonical, dest)
    meta = provenance.write_canonical_dist_metadata(
        dest, canonical_dir=canonical, version="0.5.1", built_at=RELEASED_AT
    )
    assert meta["built_at"] == RELEASED_AT
    written = json.loads((dest / "console-build.json").read_text(encoding="utf-8"))
    assert written["built_at"] == RELEASED_AT

    dest2 = tmp_path / "dest2"
    shutil.copytree(canonical, dest2)
    source_dir = tmp_path / "src"
    (source_dir / "src").mkdir(parents=True)
    (source_dir / "src" / "main.ts").write_text("export {}\n", encoding="utf-8")
    meta2 = provenance.write_build_metadata(
        dest2, source_dir=source_dir, version="0.5.1",
        command="npm run build", built_at=RELEASED_AT,
    )
    assert meta2["built_at"] == RELEASED_AT
