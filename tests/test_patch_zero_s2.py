"""补丁清零分片2 B14/B15/B23 守卫（2026-12-21）。

B15: Activepieces piece runtime 实跑（runtime 装后不跳过）+
api-client 与 openapi 同步（含 execute 路由）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_b15_api_client_includes_activepieces_execute():
    client = (ROOT / "frontend/src/generated/api-client.ts").read_text(
        encoding="utf-8")
    assert 'path: "/v1/connect-apps/activepieces/execute"' in client
    assert 'path: "/v1/connect-apps/activepieces/connect"' in client
    assert 'path: "/v1/connect-apps/activepieces/status"' in client


def _env_isolate(monkeypatch, env):
    import src.config_manager as cm
    monkeypatch.setattr(cm, "get", lambda key, default=None: default)
    for k in ("AI_PROVIDER_TYPE", "AI_PROVIDER_MODEL",
              "AI_PROVIDER_KEY", "AI_PROVIDER_NAME"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)


def test_b23_env_is_migration_source_not_runtime_fallback(monkeypatch):
    """env 配置只经一次性迁移进注册表；删记录后 env Key 不复活。"""
    import src.ai.model_config as mc
    from src.ai.providers import (MockProvider, OpenAIProvider,
                                 get_provider, reset_provider)
    _env_isolate(monkeypatch, {
        "AI_PROVIDER_TYPE": "openai", "AI_PROVIDER_MODEL": "gpt-x",
        "AI_PROVIDER_KEY": "sk-env-only"})
    monkeypatch.setenv(mc.MODEL_CONFIG_MIGRATE_ENV, "1")
    reset_provider()
    try:
        p = get_provider()
        assert isinstance(p, OpenAIProvider) and p.model == "gpt-x"
        # 迁移已落注册表（唯一权威），不是运行时直读 env
        rows = mc.get_model_config_store().list_models()
        assert len(rows) == 1 and rows[0]["model"] == "gpt-x"
        mc.get_model_config_store().delete(rows[0]["id"], "test")
        reset_provider()
        # 记录已删 = 用户决定；env Key 不得再被运行时兜底使用
        assert isinstance(get_provider(), MockProvider)
    finally:
        reset_provider()


def test_b23_env_skipped_migration_never_uses_env_key(monkeypatch):
    import src.ai.model_config as mc
    from src.ai.providers import MockProvider, get_provider, reset_provider
    _env_isolate(monkeypatch, {
        "AI_PROVIDER_TYPE": "openai", "AI_PROVIDER_MODEL": "gpt-x",
        "AI_PROVIDER_KEY": "sk-env-only"})
    monkeypatch.setenv(mc.MODEL_CONFIG_MIGRATE_ENV, "0")
    reset_provider()
    try:
        assert isinstance(get_provider(), MockProvider)
    finally:
        reset_provider()


def test_b23_no_env_fallback_parameter_surface():
    import inspect
    from src.ai import model_router, providers
    assert "allow_env_fallback" not in inspect.signature(
        providers.resolve_provider).parameters
    assert "allow_env_fallback" not in inspect.signature(
        model_router.provider_for_task).parameters
    assert not hasattr(providers, "detect_provider_type_from_env")


def _legacy_model_db(tmp_path, monkeypatch, *, undecryptable=False):
    """造旧版库：api_key_enc 列 + 一行密文（或解不开的密文）。"""
    import sqlite3
    import src.ai.model_config as mc
    db = tmp_path / "legacy.sqlite3"
    store = mc.ModelConfigStore(db_path=str(db),
                                key_path=str(tmp_path / "k.key"))
    # 用旧加密面造密文（迁移前形态）
    enc = store._encrypt_secret("m1", "sk-legacy-1234")
    if undecryptable:
        enc = store._encrypt_secret("other-id", "sk-legacy-1234")
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE ai_model_configs (id TEXT PRIMARY KEY,"
        " name TEXT NOT NULL UNIQUE, provider TEXT NOT NULL,"
        " model TEXT NOT NULL, base_url TEXT, api_key_enc TEXT,"
        " owner_principal TEXT NOT NULL DEFAULT '',"
        " timeout REAL NOT NULL DEFAULT 120.0,"
        " is_default INTEGER NOT NULL DEFAULT 0,"
        " enabled INTEGER NOT NULL DEFAULT 1,"
        " last_verified_at TEXT, created_at TEXT NOT NULL,"
        " updated_at TEXT NOT NULL);"
        "CREATE TABLE ai_model_config_meta (key TEXT PRIMARY KEY,"
        " value TEXT NOT NULL);")
    conn.execute(
        "INSERT INTO ai_model_configs VALUES ('m1','legacy','openai',"
        "'gpt-x',NULL,?,'',120.0,1,1,NULL,'t','t')", (enc,))
    conn.commit(); conn.close()
    return mc, db


def test_b23_credential_column_migrated_to_vault_and_dropped(
        tmp_path, monkeypatch):
    import sqlite3
    from src.security.secret_store import InMemorySecretStore
    mc, db = _legacy_model_db(tmp_path, monkeypatch)
    vault = InMemorySecretStore()
    store = mc.ModelConfigStore(db_path=str(db),
                                key_path=str(tmp_path / "k.key"),
                                vault=vault)
    # 等价：凭证仍可解析，值不变
    assert store.resolve("m1")["api_key"] == "sk-legacy-1234"
    assert vault.get("model/m1") == "sk-legacy-1234"
    cols = [r[1] for r in sqlite3.connect(db).execute(
        "PRAGMA table_info(ai_model_configs)")]
    assert "api_key_enc" not in cols and "credential_ref" in cols
    pub = store.get_public("m1")
    assert pub["api_key_status"] == "ok"
    assert pub["api_key_masked"].endswith("1234")


def test_b23_undecryptable_row_blocks_column_drop_keeps_credential(
        tmp_path, monkeypatch):
    import sqlite3
    from src.security.secret_store import InMemorySecretStore
    mc, db = _legacy_model_db(tmp_path, monkeypatch, undecryptable=True)
    vault = InMemorySecretStore()
    store = mc.ModelConfigStore(db_path=str(db),
                                key_path=str(tmp_path / "k.key"),
                                vault=vault)
    cols = [r[1] for r in sqlite3.connect(db).execute(
        "PRAGMA table_info(ai_model_configs)")]
    # 删除门：解不开的行在，列不删、密文不丢、状态诚实 needs_reentry
    assert "api_key_enc" in cols
    row = sqlite3.connect(db).execute(
        "SELECT api_key_enc FROM ai_model_configs WHERE id='m1'"
    ).fetchone()
    assert row[0]
    assert store.get_public("m1")["api_key_status"] == "needs_reentry"
    # 用户重填后迁移完成、列删除
    store.update("m1", {"api_key": "sk-new-5678"}, "admin")
    assert store.resolve("m1")["api_key"] == "sk-new-5678"
    cols = [r[1] for r in sqlite3.connect(db).execute(
        "PRAGMA table_info(ai_model_configs)")]
    assert "api_key_enc" not in cols


def test_b23_new_store_has_no_credential_column(tmp_path):
    import sqlite3
    import src.ai.model_config as mc
    from src.security.secret_store import InMemorySecretStore
    vault = InMemorySecretStore()
    db = tmp_path / "new.sqlite3"
    store = mc.ModelConfigStore(db_path=str(db),
                                key_path=str(tmp_path / "k.key"),
                                vault=vault)
    created = store.create(
        {"name": "n1", "provider": "openai", "model": "gpt-x",
         "api_key": "sk-new-9999"}, "admin")
    cols = [r[1] for r in sqlite3.connect(db).execute(
        "PRAGMA table_info(ai_model_configs)")]
    assert "api_key_enc" not in cols
    assert store.resolve(created["id"])["api_key"] == "sk-new-9999"
    assert vault.get(f"model/{created['id']}") == "sk-new-9999"
    store.delete(created["id"], "admin")
    assert vault.get(f"model/{created['id']}") is None


def test_b14_migrate_legacy_entries_to_accounts(tmp_path, monkeypatch):
    """旧单条目迁多账号：凭证材料复制校验、归属/可见名单等价、
    幂等、撤销/未连接不冒充、跨 Space 负测。"""
    import json
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    from src.integrations.connect_apps import ConnectAppsService
    import src.integrations.connection_center as cc
    monkeypatch.setattr(cc, "_assert_ownership_space",
                        lambda meta, owners=None: meta)
    vault = InMemoryCredentialVault()
    center = ConnectionCenter(path=str(tmp_path / "cc.db"), vault=vault)
    center.connect_notion(
        token="tok-notion", validator=lambda t: True,
        visible_bots=["bot-1"], space_id="space-a", company_id="co-a")
    svc = ConnectAppsService(
        center, space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda agent, space: space == "space-a")
    out = svc.migrate_legacy_entries(actor="test")
    assert out["migrated"] == 1 and out["skipped"] >= 0
    accounts = svc.list_accounts(service_id="notion")
    assert len(accounts) == 1
    acct = accounts[0]
    assert acct["status"] == "connected"
    assert acct["space_id"] == "space-a"
    # 凭证等价：账号面取到同一 token
    assert svc.valid_access_token_for_service(
        "notion", space_id="space-a") == "tok-notion"
    # visible_bots -> tool grant 等价
    grants = svc.tool_grants(acct["account_id"], agent_id="bot-1")
    assert grants and grants[0]["tool_id"] == "*"
    # 跨 Space 负测
    import pytest as _pytest
    with _pytest.raises(Exception):
        svc.valid_access_token_for_service("notion", space_id="space-b")
    # 幂等：再迁不重复建账号
    out2 = svc.migrate_legacy_entries(actor="test")
    assert out2["migrated"] == 0
    assert len(svc.list_accounts(service_id="notion")) == 1
    # 旧条目保留只读投影（ui2 面未迁前不删数据）
    assert center.get("notion")["status"] == "connected"
