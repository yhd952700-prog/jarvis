"""自动更新全链模拟：本地假更新源 + 通道 + 策略门 + supervisor 编排。

覆盖升级制度线A：查版稳定/测试通道、下载、SHA256 必验、签名缺失明示
不冒充、备份、停进程、应用、迁移阶段、启动、健康检查、提交标记、
失败恢复回滚、更新器自恢复（committing 中断 finalize）、程序数据分离。
"""

from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

import src.upgrade.orchestrator as orchestrator
import src.upgrade.update_check as update_check
from src.upgrade import LocalDirectorySource, UpgradeConfig, UpgradeManager
from src.upgrade.autoupdate import run_auto_update
from src.upgrade.channels import infer_channel, normalize_channel
from src.upgrade.dataversion import DATA_SCHEMA_VERSION
from src.upgrade.errors import ManifestError, PreflightError
from src.upgrade.filemanifest import build_file_manifest_for_zip
from src.upgrade.models import CheckStatus
from src.upgrade.separation import audit_program_data_separation
from src.upgrade.sources import parse_manifest, select_latest
from src.upgrade.versioning import read_current_version


def _setup_app(root: Path, version: str = "0.1.0") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "jarvis-ai-os"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "src" / "gateway").mkdir(exist_ok=True)
    (root / "src" / "gateway" / "main.py").write_text(
        "from fastapi import FastAPI\n\n"
        "app = FastAPI()\n\n"
        "@app.get('/health')\n"
        "def health():\n"
        "    return {'ok': True}\n",
        encoding="utf-8",
    )
    (root / "data").mkdir(exist_ok=True)
    conn = sqlite3.connect(root / "data" / "app.db")
    conn.execute("CREATE TABLE t(v TEXT)")
    conn.execute("INSERT INTO t VALUES ('keep')")
    conn.commit()
    conn.close()
    return root


def _release_entry(release_dir: Path, version: str, **extra) -> dict:
    release_dir.mkdir(parents=True, exist_ok=True)
    artifact = f"jarvis-{version}.zip"
    zip_path = release_dir / artifact
    files = {
        "pyproject.toml": (
            f'[project]\nname = "jarvis-ai-os"\nversion = "{version}"\n'
        ),
        "src/app.py": f"VALUE = {version!r}\n",
    }
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    entry = {
        "version": version,
        "artifact": artifact,
        "sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest(),
        "size": zip_path.stat().st_size,
        "files": build_file_manifest_for_zip(zip_path),
        "data_schema_version": DATA_SCHEMA_VERSION,
    }
    entry.update(extra)
    return entry


def _write_manifest(release_dir: Path, entries: list[dict]) -> None:
    manifest = {"schema": "jarvis.release-manifest/1", "releases": entries}
    (release_dir / "release-manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )


def _manager(app_root: Path, release_dir: Path, **kwargs) -> UpgradeManager:
    return UpgradeManager(
        UpgradeConfig(
            app_root=app_root,
            data_dir=app_root / "data",
            source=LocalDirectorySource(release_dir),
            **kwargs,
        )
    )


# ----------------------------------------------------------------------
# 通道
# ----------------------------------------------------------------------

def test_channel_inference_and_validation() -> None:
    assert infer_channel("2.0.1") == "stable"
    assert infer_channel("2.1.0rc1") == "testing"
    assert infer_channel("2.1.0", "testing") == "testing"
    assert normalize_channel(None) == "stable"
    with pytest.raises(ValueError):
        normalize_channel("beta")
    with pytest.raises(ValueError):
        infer_channel("2.1.0", "nightly")


def test_select_latest_respects_channel(tmp_path: Path) -> None:
    release_dir = tmp_path / "releases"
    _write_manifest(
        release_dir,
        [
            _release_entry(release_dir, "0.2.0"),
            _release_entry(release_dir, "0.3.0rc1"),  # 无 channel：推断 testing
            _release_entry(release_dir, "0.4.0", channel="testing"),
            # 误标 stable 的预发布版也不许进稳定通道
            _release_entry(release_dir, "0.5.0rc1", channel="stable"),
        ],
    )
    manifest = parse_manifest((release_dir / "release-manifest.json").read_bytes())
    assert select_latest(manifest).version == "0.2.0"
    assert select_latest(manifest, "stable").version == "0.2.0"
    assert select_latest(manifest, "testing").version == "0.5.0rc1"


def test_manifest_invalid_channel_rejected(tmp_path: Path) -> None:
    release_dir = tmp_path / "releases"
    _write_manifest(
        release_dir, [_release_entry(release_dir, "0.2.0", channel="beta")]
    )
    with pytest.raises(ManifestError, match="channel"):
        parse_manifest((release_dir / "release-manifest.json").read_bytes())


def test_check_stable_ignores_testing_newer(tmp_path: Path) -> None:
    app_root = _setup_app(tmp_path / "app")
    release_dir = tmp_path / "releases"
    _write_manifest(
        release_dir,
        [_release_entry(release_dir, "0.3.0rc1", channel="testing")],
    )
    manager = _manager(app_root, release_dir)
    try:
        result = manager.check()
        assert result.status is CheckStatus.UP_TO_DATE
        assert result.channel == "stable"
        assert "稳定通道暂无可用发布" in result.message
    finally:
        manager.close()

    testing = _manager(app_root, release_dir, channel="testing")
    try:
        result = testing.check()
        assert result.status is CheckStatus.UPDATE_AVAILABLE
        assert result.latest_version == "0.3.0rc1"
        assert result.channel == "testing"
        assert result.release is not None
        assert result.release.channel == "testing"
    finally:
        testing.close()


# ----------------------------------------------------------------------
# 自动策略门
# ----------------------------------------------------------------------

def test_auto_policy_off_and_notify_do_not_install(tmp_path: Path) -> None:
    app_root = _setup_app(tmp_path / "app")
    release_dir = tmp_path / "releases"
    _write_manifest(release_dir, [_release_entry(release_dir, "0.2.0")])
    manager = _manager(app_root, release_dir)
    try:
        off = run_auto_update(manager, policy="off")
        assert off["action"] == "none"
        notify = run_auto_update(manager, policy="notify")
        assert notify["action"] == "notify"
        assert notify["target_version"] == "0.2.0"
        assert read_current_version(app_root)[0] == "0.1.0"
    finally:
        manager.close()


def test_auto_policy_refuses_unsigned_by_default(tmp_path: Path) -> None:
    app_root = _setup_app(tmp_path / "app")
    release_dir = tmp_path / "releases"
    _write_manifest(release_dir, [_release_entry(release_dir, "0.2.0")])
    manager = _manager(app_root, release_dir)
    requested: list[dict] = []
    try:
        result = run_auto_update(
            manager,
            policy="auto",
            request_apply=lambda **kw: requested.append(kw) or {},
        )
        assert result["action"] == "refused_unsigned"
        assert result["download"]["signature_verified"] is False
        assert "仅哈希校验，无签名" in result["download"]["signature_note"]
        assert requested == []
        assert read_current_version(app_root)[0] == "0.1.0"
    finally:
        manager.close()


def test_auto_policy_signed_requests_orchestration(tmp_path: Path) -> None:
    app_root = _setup_app(tmp_path / "app")
    release_dir = tmp_path / "releases"
    entry = _release_entry(release_dir, "0.2.0")
    private = ed25519.Ed25519PrivateKey.generate()
    public_pem = private.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    artifact_bytes = (release_dir / entry["artifact"]).read_bytes()
    entry["signature"] = base64.b64encode(private.sign(artifact_bytes)).decode()
    _write_manifest(release_dir, [entry])
    manager = _manager(app_root, release_dir, public_key=public_pem)
    requested: list[dict] = []
    try:
        result = run_auto_update(
            manager,
            policy="auto",
            request_apply=lambda **kw: requested.append(kw) or {"ok": True},
        )
        assert result["action"] == "orchestrated_apply_requested"
        assert result["download"]["signature_verified"] is True
        assert requested and requested[0]["version"] == "0.2.0"
    finally:
        manager.close()


def test_auto_policy_unsigned_explicitly_allowed(tmp_path: Path) -> None:
    app_root = _setup_app(tmp_path / "app")
    release_dir = tmp_path / "releases"
    _write_manifest(release_dir, [_release_entry(release_dir, "0.2.0")])
    manager = _manager(app_root, release_dir)
    try:
        result = run_auto_update(
            manager,
            policy="auto",
            allow_unsigned=True,
            request_apply=lambda **kw: {"ok": True},
        )
        assert result["action"] == "orchestrated_apply_requested"
        assert any(
            stage.get("status") == "unsigned_explicitly_allowed"
            for stage in result["stages"]
        )
    finally:
        manager.close()


# ----------------------------------------------------------------------
# 程序 / 数据分离
# ----------------------------------------------------------------------

def test_separation_audit_layouts(tmp_path: Path) -> None:
    app = tmp_path / "Jarvis"
    data = tmp_path / "JarvisData"
    separated = audit_program_data_separation(app_root=app, data_dir=data)
    assert separated["ok"] and separated["layout"] == "separated"

    portable = audit_program_data_separation(
        app_root=app, data_dir=app / "data", protected_paths=("data",)
    )
    assert portable["ok"] and portable["layout"] == "portable"

    unprotected = audit_program_data_separation(
        app_root=app, data_dir=app / "userdata", protected_paths=("data",)
    )
    assert not unprotected["ok"] and unprotected["issues"]

    same = audit_program_data_separation(app_root=app, data_dir=app)
    assert not same["ok"]


def test_apply_refused_when_data_unprotected_inside_app(tmp_path: Path) -> None:
    app_root = _setup_app(tmp_path / "app")
    (app_root / "userdata").mkdir()
    release_dir = tmp_path / "releases"
    _write_manifest(release_dir, [_release_entry(release_dir, "0.2.0")])
    manager = UpgradeManager(
        UpgradeConfig(
            app_root=app_root,
            data_dir=app_root / "userdata",
            source=LocalDirectorySource(release_dir),
        )
    )
    try:
        assert not manager.separation_status()["ok"]
        check = manager.check()
        assert check.release is not None
        download = manager.download(check.release)
        with pytest.raises(PreflightError, match="程序/数据分离"):
            manager.apply(download.path, check.release)
        assert read_current_version(app_root)[0] == "0.1.0"
    finally:
        manager.close()


# ----------------------------------------------------------------------
# 全链编排模拟（本地假更新源 + 假网关进程）
# ----------------------------------------------------------------------

class _FakeProc:
    pid = 424242

    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):
        return 0

    def kill(self):
        pass


def _wire_orchestrator(monkeypatch, manager, health_results: list[bool]):
    monkeypatch.setattr(
        update_check, "build_manager_from_env", lambda: manager
    )
    monkeypatch.setattr(
        orchestrator,
        "stop_recorded_gateway",
        lambda **kw: {"stopped": True, "pid": 111, "port": kw.get("port")},
    )
    monkeypatch.setattr(
        orchestrator,
        "wait_for_lock_release",
        lambda data_dir, pid=None, timeout=0: {"released": True, "attempts": 1},
    )
    calls = {"n": 0}

    def fake_start_and_check(**kw):
        index = min(calls["n"], len(health_results) - 1)
        calls["n"] += 1
        ok = health_results[index]
        kw["journal"].update(
            "starting", message="假网关已拉起", gateway_pid=_FakeProc.pid
        )
        return {
            "proc": _FakeProc(),
            "health": {"ok": ok, "error": "" if ok else "假健康失败"},
        }

    monkeypatch.setattr(orchestrator, "_start_and_check", fake_start_and_check)


def test_full_chain_orchestrated_commit(tmp_path: Path, monkeypatch) -> None:
    app_root = _setup_app(tmp_path / "app")
    release_dir = tmp_path / "releases"
    _write_manifest(release_dir, [_release_entry(release_dir, "0.2.0")])
    manager = _manager(app_root, release_dir)
    _wire_orchestrator(monkeypatch, manager, [True])
    journal = orchestrator.Journal(app_root / "data")
    try:
        result = orchestrator.orchestrate(
            app_root=app_root,
            data_dir=app_root / "data",
            request={"version": "0.2.0"},
            journal=journal,
            port=8765,
            python="python",
        )
        assert result["ok"] and result["phase"] == "completed"
        assert read_current_version(app_root)[0] == "0.2.0"
        phases = [event["phase"] for event in journal.data["events"]]
        for expected in (
            "checking",
            "prepared",
            "stopping",
            "waiting_lock",
            "applying",
            "migrating",
            "starting",
            "committing",
            "completed",
        ):
            assert expected in phases, phases
        marker = orchestrator.load_commit_marker(app_root / "data")
        assert marker is not None
        assert marker["from_version"] == "0.1.0"
        assert marker["to_version"] == "0.2.0"
        # 用户数据未被覆盖
        conn = sqlite3.connect(app_root / "data" / "app.db")
        try:
            assert conn.execute("SELECT v FROM t").fetchall() == [("keep",)]
        finally:
            conn.close()
        # 备份在位可回滚
        assert manager.list_backups(limit=5)
    finally:
        manager.close()


def test_full_chain_health_failure_rolls_back(tmp_path: Path, monkeypatch) -> None:
    app_root = _setup_app(tmp_path / "app")
    release_dir = tmp_path / "releases"
    _write_manifest(release_dir, [_release_entry(release_dir, "0.2.0")])
    manager = _manager(app_root, release_dir)
    # 新版健康失败，旧版（回滚后）健康通过
    _wire_orchestrator(monkeypatch, manager, [False, True])
    journal = orchestrator.Journal(app_root / "data")
    try:
        result = orchestrator.orchestrate(
            app_root=app_root,
            data_dir=app_root / "data",
            request={"version": "0.2.0"},
            journal=journal,
            port=8765,
            python="python",
        )
        assert result["phase"] == "rolled_back"
        assert read_current_version(app_root)[0] == "0.1.0"
        assert orchestrator.load_commit_marker(app_root / "data") is None
    finally:
        manager.close()


def test_recover_committing_finalizes_without_rollback(
    tmp_path: Path, monkeypatch
) -> None:
    """更新器自恢复：committing 阶段被杀、commit 标记在位 → finalize。"""
    app_root = _setup_app(tmp_path / "app", version="0.2.0")
    release_dir = tmp_path / "releases"
    _write_manifest(release_dir, [_release_entry(release_dir, "0.2.0")])
    manager = _manager(app_root, release_dir)
    _wire_orchestrator(monkeypatch, manager, [True])
    data_dir = app_root / "data"
    orchestrator.write_commit_marker(
        data_dir,
        {"from_version": "0.1.0", "to_version": "0.2.0", "backup_id": "b1"},
    )
    journal = orchestrator.Journal(data_dir)
    journal.update(
        "committing",
        message="健康复核通过，正在提交",
        from_version="0.1.0",
        target_version="0.2.0",
        backup_id="b1",
    )
    try:
        result = orchestrator.recover(
            app_root=app_root,
            data_dir=data_dir,
            journal=journal,
            port=8765,
            python="python",
        )
        assert result["ok"] and result["finalized"] is True
        assert journal.data["phase"] == "completed"
        assert read_current_version(app_root)[0] == "0.2.0"
    finally:
        manager.close()
