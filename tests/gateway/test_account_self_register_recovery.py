"""自助注册/恢复码 HTTP 面已删除的回归（遗留清理批2）。

原文件测 self-register 建号给恢复码、rotate 补发、reset 重置闭环。
self-register、recovery/rotate、recovery/reset、register、login 路由
已随注册/登录面删除：本机与远程都只拿到 404、不建号。旧 pending
账号经 authenticate() 内部校验自动开通的语义保留（锁屏方案 A）。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

ROOT_PASSWORD = "initpass123"
MEMBER_PASSWORD = "selfpass1234"
NEW_PASSWORD = "selfreset456"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "self-register-recovery-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
        "JARVIS_ALERTS_STORE_PATH": str(base / "alerts.json"),
        "AUDIT_DB_PATH": str(base / "audit_store.db"),
        "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
        "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
        "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
        "JARVIS_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
        "JARVIS_DATA_DIR": str(base / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)

    import src.ai.conversation_store as conversation_store
    import src.kernels.identity as identity_module
    from src.ai.model_config import reset_model_config_store
    from src.gateway.ai_management import AIStateManager
    from src.gateway.projects import ProjectStore

    monkeypatch.setattr(identity_module, "_global_manager", None)
    monkeypatch.setattr(AIStateManager, "_instance", None)
    monkeypatch.setattr(ProjectStore, "_instance", None)
    monkeypatch.setattr(
        conversation_store,
        "_conversation_store",
        conversation_store.ConversationStore(str(base / "conversation_store.db")),
    )
    reset_model_config_store()
    yield values
    reset_model_config_store()


def test_self_register_and_recovery_routes_are_gone(env):
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager
    from tests.auth_fixture import auth_headers

    app = get_app()
    root = auth_headers("alice", ROOT_PASSWORD)
    for client_addr in (("127.0.0.1", 50000), ("203.0.113.9", 50000)):
        with TestClient(app, client=client_addr) as client:
            registered = client.post(
                "/v1/accounts/self-register",
                json={"principal": "carol", "password": MEMBER_PASSWORD},
            )
            assert registered.status_code in (400, 404, 405), registered.text
            assert get_identity_manager().get_account("carol") is None
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        assert client.post(
            "/v1/accounts/self-register",
            json={"principal": "carol", "password": MEMBER_PASSWORD},
        ).status_code in (404, 405)
        assert client.post(
            "/v1/accounts/recovery/rotate", headers=root
        ).status_code == 404
        assert client.post(
            "/v1/accounts/recovery/reset",
            json={"recovery_code": "RC-AAAA", "password": NEW_PASSWORD},
        ).status_code == 404
        # auth/me 保留：根身份如实回报。
        me = client.get("/v1/auth/me", headers=root)
        assert me.status_code == 200, me.text
        assert me.json()["is_root"] is True


def test_existing_pending_account_local_login_auto_activates(env):
    """已建的 pending 账号（旧版真机遗留）authenticate 自动开通，不再死锁。"""
    from src.gateway.auth import authenticate, rotate_credential
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager
    from tests.auth_fixture import ensure_test_principal

    # 与旧 HTTP 登录同境：应用已启动、身份管理器为同一实例时校验。
    with TestClient(get_app(), client=("127.0.0.1", 50000)):
        ensure_test_principal("alice", ROOT_PASSWORD)
        manager = get_identity_manager()
        manager.register_self_service_account(
            "legacy-pending", initial_status="pending_approval"
        )
        assert rotate_credential("legacy-pending", MEMBER_PASSWORD)
        result = authenticate("legacy-pending", MEMBER_PASSWORD)
        assert result["access_token"]
        assert manager.get_account("legacy-pending").status == "active"
