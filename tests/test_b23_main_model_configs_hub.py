"""B23 续轮守卫（2026-12-23）：ai_model_configs 主表并入 Hub DB。

非凭证模型配置主表（ai_model_configs + ai_model_config_meta）默认
落 Model Hub catalogue DB（model_hub.db，与 custom presets /
key_limits 同库一职责一权威）；旧独立 model_registry.sqlite3 只作
一次性迁移源：行迁入 Hub、旧表 DROP（文件保留供备份保护名单/
安装面识别）。凭证材料仍只进 vault，表内只留 credential_ref；
旧 api_key_enc 先迁 vault 再迁行，解不开的行保留旧表待重试，
绝不把密文/明文写进 Hub DB。显式 db_path /
JARVIS_MODEL_CONFIG_DB 仍为覆盖落点（测试/验收隔离），覆盖时
不迁旧库（除非 JARVIS_MODEL_CONFIG_LEGACY_DB 明示迁移源）。
账号域可见性（owner_principal）语义不变。
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest


def _tables(path: Path) -> set:
    if not path.is_file():
        return set()
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        conn.close()


def _columns(path: Path, table: str) -> set:
    conn = sqlite3.connect(path)
    try:
        return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    finally:
        conn.close()


def _hub_env(tmp_path, monkeypatch):
    hub = tmp_path / "model_hub.db"
    legacy = tmp_path / "model_registry.sqlite3"
    monkeypatch.setenv("JARVIS_MODEL_HUB_DB", str(hub))
    monkeypatch.delenv("JARVIS_MODEL_CONFIG_DB", raising=False)
    monkeypatch.setenv("JARVIS_MODEL_CONFIG_LEGACY_DB", str(legacy))
    monkeypatch.setenv("JARVIS_MODEL_CONFIG_KEY", "pytest-b23-main-key")
    return hub, legacy


def _make_legacy(legacy: Path, rows, meta=(), *, with_enc=False):
    conn = sqlite3.connect(legacy)
    enc_col = ", api_key_enc TEXT" if with_enc else ""
    conn.executescript(
        "CREATE TABLE ai_model_configs (id TEXT PRIMARY KEY,"
        " name TEXT NOT NULL UNIQUE, provider TEXT NOT NULL,"
        " model TEXT NOT NULL, base_url TEXT, credential_ref TEXT"
        f"{enc_col},"
        " owner_principal TEXT NOT NULL DEFAULT '',"
        " timeout REAL NOT NULL DEFAULT 120.0,"
        " is_default INTEGER NOT NULL DEFAULT 0,"
        " enabled INTEGER NOT NULL DEFAULT 1,"
        " last_verified_at TEXT, created_at TEXT NOT NULL,"
        " updated_at TEXT NOT NULL);"
        "CREATE TABLE ai_model_config_meta (key TEXT PRIMARY KEY,"
        " value TEXT NOT NULL);")
    for row in rows:
        cols = ("id,name,provider,model,base_url,credential_ref,"
                + ("api_key_enc," if with_enc else "")
                + "owner_principal,timeout,is_default,enabled,"
                  "last_verified_at,created_at,updated_at")
        conn.execute(
            f"INSERT INTO ai_model_configs ({cols}) VALUES "
            f"({','.join('?' * len(row))})", row)
    for key, value in meta:
        conn.execute(
            "INSERT INTO ai_model_config_meta VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()


def test_default_store_lives_in_hub_db(tmp_path, monkeypatch):
    from src.ai.model_config import ModelConfigStore
    from src.security.secret_store import InMemorySecretStore

    hub, legacy = _hub_env(tmp_path, monkeypatch)
    store = ModelConfigStore(vault=InMemorySecretStore())
    assert store._db_path == str(hub)
    created = store.create(
        {"name": "hub-main", "provider": "deepseek",
         "model": "deepseek-chat", "api_key": "sk-hub-1234"}, "test")
    assert "ai_model_configs" in _tables(hub)
    assert "ai_model_config_meta" in _tables(hub)
    assert not legacy.exists()  # 旧独立文件不再被创建/写入
    assert store.resolve(created["id"])["api_key"] == "sk-hub-1234"
    # 凭证材料不进 Hub DB 明文
    assert b"sk-hub-1234" not in hub.read_bytes()


def test_legacy_registry_migrated_then_dropped(tmp_path, monkeypatch):
    from src.ai.model_config import ModelConfigStore
    from src.security.secret_store import InMemorySecretStore

    hub, legacy = _hub_env(tmp_path, monkeypatch)
    vault = InMemorySecretStore()
    vault.set("model/m1", "sk-legacy-1")
    _make_legacy(legacy, [
        ("m1", "root-model", "openai", "gpt-x", None, "model/m1",
         "", 120.0, 1, 1, "2026-01-01T00:00:00Z", "t1", "t1"),
        ("m2", "member-model", "deepseek", "deepseek-chat", None, None,
         "member-7", 60.0, 0, 1, None, "t2", "t2"),
    ], meta=[("env_config_migrated", "migrated"),
             ("timeout_floor_120", "1")])

    store = ModelConfigStore(vault=vault)
    # 账号域可见性不回退：成员只见自己的，根视角见空归属+自己
    assert [r["id"] for r in store.list_models(
        visible_to=["member-7"])] == ["m2"]
    assert [r["id"] for r in store.list_models(
        visible_to=["root"], allow_unowned=True)] == ["m1"]
    assert store.resolve("m1")["api_key"] == "sk-legacy-1"
    assert store.default_id() == "m1"
    # 旧表真 DROP，文件保留；meta 标记迁入 Hub（删记录不复活的前提）
    assert "ai_model_configs" not in _tables(legacy)
    assert "ai_model_config_meta" not in _tables(legacy)
    conn = sqlite3.connect(hub)
    meta = dict(conn.execute("SELECT key, value FROM ai_model_config_meta"))
    ids = [r[0] for r in conn.execute(
        "SELECT id FROM ai_model_configs ORDER BY id")]
    conn.close()
    assert ids == ["m1", "m2"]
    assert meta["env_config_migrated"] == "migrated"
    # 幂等：新实例重开不重复、不报错
    again = ModelConfigStore(vault=vault)
    assert [r["id"] for r in again.list_models()] == ["m1", "m2"]


def test_legacy_encrypted_credential_migrates_via_vault(tmp_path, monkeypatch):
    from src.ai.model_config import ModelConfigStore
    from src.security.secret_store import InMemorySecretStore

    hub, legacy = _hub_env(tmp_path, monkeypatch)
    vault = InMemorySecretStore()
    maker = ModelConfigStore(db_path=str(tmp_path / "maker.sqlite3"),
                             vault=vault)
    enc = maker._encrypt_secret("m1", "sk-enc-legacy-9")
    _make_legacy(legacy, [
        ("m1", "enc-model", "openai", "gpt-x", None, None, enc,
         "", 120.0, 1, 1, None, "t1", "t1"),
    ], with_enc=True)

    store = ModelConfigStore(vault=vault)
    assert store.resolve("m1")["api_key"] == "sk-enc-legacy-9"
    assert vault.get("model/m1") == "sk-enc-legacy-9"
    assert "ai_model_configs" not in _tables(legacy)
    assert "api_key_enc" not in _columns(hub, "ai_model_configs")
    assert b"sk-enc-legacy-9" not in hub.read_bytes()
    assert enc.encode() not in hub.read_bytes()


def test_undecryptable_legacy_retained_then_recovers(tmp_path, monkeypatch):
    from src.ai.model_config import ModelConfigStore
    from src.security.secret_store import InMemorySecretStore

    hub, legacy = _hub_env(tmp_path, monkeypatch)
    vault = InMemorySecretStore()
    maker = ModelConfigStore(db_path=str(tmp_path / "maker.sqlite3"),
                             vault=vault)
    bad = maker._encrypt_secret("other-id", "sk-blocked-1")
    _make_legacy(legacy, [
        ("m1", "blocked-model", "openai", "gpt-x", None, None, bad,
         "", 120.0, 1, 1, None, "t1", "t1"),
    ], with_enc=True)

    store = ModelConfigStore(vault=vault)
    # 非凭证配置已迁入 Hub 可见；密文不进 Hub，旧表保留待重试
    assert [r["id"] for r in store.list_models()] == ["m1"]
    assert "ai_model_configs" in _tables(legacy)
    assert bad.encode() not in hub.read_bytes()
    assert b"sk-blocked-1" not in hub.read_bytes()

    # 凭证恢复可解后，下次打开同步 credential_ref 并 DROP 旧表
    good = maker._encrypt_secret("m1", "sk-blocked-1")
    conn = sqlite3.connect(legacy)
    conn.execute("UPDATE ai_model_configs SET api_key_enc = ?", (good,))
    conn.commit(); conn.close()
    reopened = ModelConfigStore(vault=vault)
    assert reopened.resolve("m1")["api_key"] == "sk-blocked-1"
    assert "ai_model_configs" not in _tables(legacy)


def test_name_conflict_retains_legacy(tmp_path, monkeypatch):
    from src.ai.model_config import ModelConfigStore
    from src.security.secret_store import InMemorySecretStore

    hub, legacy = _hub_env(tmp_path, monkeypatch)
    vault = InMemorySecretStore()
    store = ModelConfigStore(vault=vault)
    store.create({"name": "same-name", "provider": "openai",
                  "model": "gpt-new"}, "test")
    _make_legacy(legacy, [
        ("old1", "same-name", "openai", "gpt-old", None, None,
         "", 120.0, 0, 1, None, "t1", "t1"),
    ])
    reopened = ModelConfigStore(vault=vault)
    models = reopened.list_models()
    assert [r["model"] for r in models] == ["gpt-new"]  # Hub 为准不覆盖
    assert "ai_model_configs" in _tables(legacy)  # 未迁行不假删


def test_explicit_db_path_override_skips_legacy(tmp_path, monkeypatch):
    from src.ai.model_config import ModelConfigStore
    from src.security.secret_store import InMemorySecretStore

    hub, legacy = _hub_env(tmp_path, monkeypatch)
    monkeypatch.delenv("JARVIS_MODEL_CONFIG_LEGACY_DB", raising=False)
    _make_legacy(legacy, [
        ("m1", "legacy-only", "openai", "gpt-x", None, None,
         "", 120.0, 1, 1, None, "t1", "t1"),
    ])
    explicit = tmp_path / "explicit.sqlite3"
    store = ModelConfigStore(db_path=str(explicit),
                             vault=InMemorySecretStore())
    assert store._db_path == str(explicit)
    assert store.list_models() == []
    assert "ai_model_configs" in _tables(legacy)  # 覆盖落点不碰旧库


def test_diagnostics_reads_hub_default(tmp_path, monkeypatch):
    from src.ai.model_config import ModelConfigStore
    from src.desktop import diagnostics
    from src.security.secret_store import InMemorySecretStore

    hub, _legacy = _hub_env(tmp_path, monkeypatch)
    store = ModelConfigStore(vault=InMemorySecretStore())
    store.create({"name": "diag-model", "provider": "deepseek",
                  "model": "deepseek-chat", "api_key": "sk-diag-1"}, "test")
    monkeypatch.delenv("JARVIS_MODEL_CONFIG_DB", raising=False)
    got = diagnostics._read_providers()
    assert got["available"] is True
    assert [m["name"] for m in got["models"]] == ["diag-model"]
    assert got["models"][0]["has_key"] is True
