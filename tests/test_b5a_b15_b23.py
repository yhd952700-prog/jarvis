"""B5 分片A 守卫（2026-12-23）：B15 正式包带 Activepieces runtime
node_modules 机制 + B23 非凭证存储并入 Hub catalogue DB。

B15：packaging/activepieces-manifest.json 钉版（piece 名/版本/lock
sha256/integrity），stage_payload.copy_activepieces_runtime 按 lock
精确集校验后把 node_modules 带进 payload 的 adapter 运行时路径，
缺失/漂移/ee 件 fail-closed；必备清单含 piece package.json +
runner + manifest（五面同步由 test_installer_required_files 守）。
正式包未真打 formal_package_built=false 如实。

B23 切片：custom vendor presets（原独立 JSON overlay）与
key_limits（原独立 key_limits.sqlite3）两处非凭证存储并入 Model
Hub DB（model_hub.db 的 custom_vendor_presets / key_limits 表），
旧文件只作一次性迁移源、不再写；ai_model_configs 主表
（owner/key 语义）未等价合并，仍为剩余阻塞，不冒充全清。
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RUNTIME_REL = "src/integrations/activepieces/runtime"


def _stage():
    import importlib.util
    import sys
    spec = importlib.util.spec_from_file_location(
        "stage_payload_b5a", ROOT / "packaging" / "stage_payload.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["stage_payload_b5a"] = mod
    spec.loader.exec_module(mod)
    return mod


def _fake_runtime(tmp_path: Path, *, version="0.13.8", extra=None) -> Path:
    """造一个 npm ci 后的 runtime 目录（package/lock/runner/node_modules）。"""
    src = ROOT / RUNTIME_REL
    rt = tmp_path / "runtime"
    (rt / "node_modules/@activepieces/piece-http").mkdir(parents=True)
    for name in ("package.json", "package-lock.json", "runner.cjs"):
        (rt / name).write_bytes((src / name).read_bytes())
    pkg = rt / "node_modules/@activepieces/piece-http/package.json"
    pkg.write_text(json.dumps(
        {"name": "@activepieces/piece-http", "version": version}),
        encoding="utf-8")
    (rt / "node_modules/@activepieces/piece-http/index.js").write_text(
        "module.exports={};", encoding="utf-8")
    if extra:
        p = rt / extra
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x", encoding="utf-8")
    return rt


# ---------------- B15 ----------------

def test_b15_manifest_pinned_to_lock():
    manifest = json.loads(
        (ROOT / "packaging/activepieces-manifest.json").read_text("utf-8"))
    lock = ROOT / RUNTIME_REL / "package-lock.json"
    assert manifest["name"] == "@activepieces/piece-http"
    assert manifest["version"] == "0.13.8"
    assert manifest["license"] == "MIT"
    assert manifest["lock_sha256"] == hashlib.sha256(
        lock.read_bytes()).hexdigest()
    lock_doc = json.loads(lock.read_text("utf-8"))
    assert manifest["integrity"] == lock_doc["packages"][
        "node_modules/@activepieces/piece-http"]["integrity"]
    assert manifest["bundling"]["formal_package_built"] is False
    for rel in manifest["bundling"]["payload_paths"]:
        assert rel in _stage()._INSTALL_REQUIRED_PATHS


def test_b15_copy_runtime_bundles_node_modules(tmp_path):
    stage = _stage()
    rt = _fake_runtime(tmp_path)
    app = tmp_path / "app"
    info = stage.copy_activepieces_runtime(app, runtime_dir=rt)
    assert info["activepieces_runtime"] == "bundled"
    dest = app / RUNTIME_REL
    meta = json.loads((dest / "node_modules/@activepieces/piece-http"
                       / "package.json").read_text("utf-8"))
    assert meta == {"name": "@activepieces/piece-http", "version": "0.13.8"}
    assert (dest / "runner.cjs").is_file()
    assert (app / "packaging/activepieces-manifest.json").is_file()


def test_b15_copy_runtime_missing_fail_closed(tmp_path):
    stage = _stage()
    with pytest.raises(SystemExit, match="activepieces"):
        stage.copy_activepieces_runtime(
            tmp_path / "app", runtime_dir=tmp_path / "nope")
    info = stage.copy_activepieces_runtime(
        tmp_path / "app2", require=False, runtime_dir=tmp_path / "nope")
    assert info["activepieces_runtime"] == "skipped-missing"


def test_b15_copy_runtime_version_drift_and_ee_rejected(tmp_path):
    stage = _stage()
    rt = _fake_runtime(tmp_path / "a", version="9.9.9")
    with pytest.raises(SystemExit, match="activepieces"):
        stage.copy_activepieces_runtime(tmp_path / "app", runtime_dir=rt)
    rt2 = _fake_runtime(
        tmp_path / "b",
        extra="node_modules/@activepieces/piece-cloud-oauth2/package.json")
    with pytest.raises(SystemExit, match="activepieces"):
        stage.copy_activepieces_runtime(tmp_path / "app2", runtime_dir=rt2)


def test_b15_required_paths_include_runtime():
    stage = _stage()
    for rel in (
        f"{RUNTIME_REL}/node_modules/@activepieces/piece-http/package.json",
        f"{RUNTIME_REL}/runner.cjs",
        "packaging/activepieces-manifest.json",
    ):
        assert rel in stage._INSTALL_REQUIRED_PATHS


# ---------------- B23 ----------------

def test_b23_custom_presets_live_in_hub_db(tmp_path, monkeypatch):
    hub_db = tmp_path / "model_hub.db"
    legacy = tmp_path / "vendor_presets_custom.json"
    legacy.write_text(json.dumps([{
        "id": "acme", "label": "Acme", "base_url": "https://api.acme.test/v1",
        "model": "acme-1", "hint": ""}]), encoding="utf-8")
    monkeypatch.setenv("JARVIS_MODEL_HUB_DB", str(hub_db))
    monkeypatch.setenv("JARVIS_VENDOR_PRESETS_FILE", str(legacy))
    from src.ai.vendor_presets import load_custom_presets
    assert [p["id"] for p in load_custom_presets()] == ["acme"]
    # 已迁入 Hub DB 表；删旧 JSON 后仍读得到（旧文件不再是权威）
    conn = sqlite3.connect(hub_db)
    rows = conn.execute(
        "SELECT preset_id FROM custom_vendor_presets").fetchall()
    conn.close()
    assert rows == [("acme",)]
    legacy.unlink()
    assert [p["id"] for p in load_custom_presets()] == ["acme"]


def test_b23_key_limits_default_to_hub_db(tmp_path, monkeypatch):
    hub_db = tmp_path / "model_hub.db"
    legacy = tmp_path / "key_limits.sqlite3"
    conn = sqlite3.connect(legacy)
    conn.execute(
        "CREATE TABLE key_limits (config_id TEXT PRIMARY KEY,"
        " allowed_models TEXT, period_days INTEGER NOT NULL DEFAULT 30,"
        " spend_cap REAL, status TEXT NOT NULL DEFAULT 'active',"
        " status_reason TEXT NOT NULL DEFAULT '',"
        " updated_at TEXT NOT NULL DEFAULT '',"
        " updated_by TEXT NOT NULL DEFAULT '')")
    conn.execute("INSERT INTO key_limits (config_id, spend_cap)"
                 " VALUES ('cfg1', 12.5)")
    conn.commit(); conn.close()
    monkeypatch.setenv("JARVIS_MODEL_HUB_DB", str(hub_db))
    monkeypatch.delenv("JARVIS_KEY_LIMITS_DB", raising=False)
    monkeypatch.setenv("JARVIS_KEY_LIMITS_LEGACY_DB", str(legacy))
    from src.ai.key_limits import KeyLimitStore
    store = KeyLimitStore()
    assert store._db_path == str(hub_db)
    got = store.get("cfg1")  # 一次性迁入
    assert got is not None and got["spend_cap"] == 12.5
    store.set_limits("cfg2", spend_cap=3.0, actor="test")
    conn = sqlite3.connect(hub_db)
    ids = [r[0] for r in conn.execute(
        "SELECT config_id FROM key_limits ORDER BY config_id")]
    conn.close()
    assert ids == ["cfg1", "cfg2"]
