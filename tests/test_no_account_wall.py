"""无账号墙回归（Hughes 2026-12-15 并入 V1.0.0）。

打开 -> 直达控制台 -> 连模型（可跳过）-> 第一句聊天，全程无账号屏：
回环本机会话静默换主人令牌、无系统预建 Bot（Hughes 裁定空列表起步，
第一个 Bot 由主人自己创建）、待批准链整条去掉、已有数据沿用不重建、
审批/围栏保留。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "no-account-wall-test-key",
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
        "JARVIS_WORKBENCH_DB": str(base / "workbench.sqlite3"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    import src.ai.conversation_store as conversation_store
    import src.kernels.identity as identity_module
    from src.ai.model_config import reset_model_config_store
    from src.gateway.ai_management import AIStateManager
    from src.gateway.projects import ProjectStore
    from src.workbench import store as workbench_store

    monkeypatch.setattr(identity_module, "_global_manager", None)
    monkeypatch.setattr(AIStateManager, "_instance", None)
    monkeypatch.setattr(ProjectStore, "_instance", None)
    monkeypatch.setattr(
        conversation_store,
        "_conversation_store",
        conversation_store.ConversationStore(str(base / "conversation_store.db")),
    )
    # 单例是 _store_singleton（LazySingleton），旧 _global_store 名已不存在，
    # 不复位会串上个用例的 workbench 库（跨文件跑时 Bot 查不到）。
    workbench_store._reset_workbench_store()
    reset_model_config_store()
    yield values
    reset_model_config_store()


def _local_client(app) -> TestClient:
    return TestClient(
        app, base_url="http://127.0.0.1:8080", client=("127.0.0.1", 54321)
    )


def _remote_client(app) -> TestClient:
    return TestClient(
        app, base_url="http://203.0.113.9:8080", client=("203.0.113.9", 54321)
    )


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_open_direct_to_console_empty_bot_list_no_account_screen(env):
    from src.gateway.main import get_app

    app = get_app()
    with _local_client(app) as client:
        # 未带令牌的业务接口仍拒绝（鉴权/围栏没关）。
        assert client.get("/v1/workbench/bots").status_code == 401

        # 打开即直达：静默本机会话，无注册/登录。
        session = client.post("/v1/auth/local-session", json={"client": "desktop"})
        assert session.status_code == 200, session.text
        body = session.json()
        assert body["auth_method"] == "local"
        assert body["provisioned"] is True
        # 唯一关卡：未配模型时提示连模型一屏（前端可跳过）。
        assert body["needs_model_setup"] is True
        token = body["access_token"]

        me = client.get("/v1/auth/me", headers=_bearer(token))
        assert me.status_code == 200, me.text
        assert me.json()["is_root"] is True

        # 无系统预建 Bot（Hughes 裁定）：首次打开列表为空，第一个 Bot
        # 由主人自己创建（此处建 CEO「贾维斯」，非系统预置）。
        bots = client.get("/v1/workbench/bots", headers=_bearer(token))
        assert bots.status_code == 200, bots.text
        assert bots.json()["bots"] == []
        created = client.post(
            "/v1/workbench/bots", json={"name": "贾维斯"}, headers=_bearer(token)
        )
        assert created.status_code == 201, created.text
        jarvis = created.json()["bot"]

        # 第一句聊天：跳过连模型也能发，未配模型时如实提示不编假回复。
        chat = client.post(
            "/v1/chat/stream",
            json={"message": "你好贾维斯", "session_id": f"workbench-{jarvis['id']}"},
            headers=_bearer(token),
        )
        assert chat.status_code == 200, chat.text
        assert "模型" in chat.text

        # 审批面保留（不是把安全一起删掉）。
        approvals = client.get(
            "/v1/approvals", params={"status": "pending"}, headers=_bearer(token)
        )
        assert approvals.status_code == 200, approvals.text

        # 第二次打开：同一主人、不重建、自建 Bot 不重复。
        again = client.post("/v1/auth/local-session", json={})
        assert again.status_code == 200, again.text
        assert again.json()["principal"] == body["principal"]
        assert again.json()["provisioned"] is False
        bots2 = client.get(
            "/v1/workbench/bots", headers=_bearer(again.json()["access_token"])
        ).json()["bots"]
        assert len([b for b in bots2 if b["name"] == "贾维斯"]) == 1


def test_remote_gets_no_local_session_and_no_pending_registration(env):
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager

    app = get_app()
    with _remote_client(app) as client:
        denied = client.post("/v1/auth/local-session", json={})
        # Host 守卫可能先行 400，端点本身 403：两种都是拒绝直达。
        assert denied.status_code in (400, 403), denied.text

        registered = client.post(
            "/v1/accounts/self-register",
            json={"principal": "mallory", "password": "Mallory12345"},
        )
        # 注册路由已于遗留清理批2删除（远程可能先被 Host 守卫 400）。
        assert registered.status_code in (400, 404, 405), registered.text
        # 待批准链整条去掉：不产生待批准账号。
        assert get_identity_manager().get_account("mallory") is None

    # 本机同样没有注册/登录配置面：self-register 被 GET /{principal}
    # 模式吞成 405，config 404——都不是可用的注册面。
    with _local_client(app) as client:
        assert client.post(
            "/v1/accounts/self-register",
            json={"principal": "mallory", "password": "Mallory12345"},
        ).status_code in (404, 405)
        assert client.get("/v1/auth/config").status_code == 404
        assert get_identity_manager().get_account("mallory") is None


def test_existing_data_reused_and_pending_migrated(env):
    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager

    app = get_app()
    manager = get_identity_manager()
    # 旧数据目录：已有根账号 alice + 一枚旧待批准成员。
    manager.register_root_account("alice", display_name="Alice")
    assert rotate_credential("alice", "AlicePassword123")
    manager.register_self_service_account(
        "carol", display_name="Carol", initial_status="pending_approval"
    )
    assert manager.get_account("carol").status == "pending_approval"

    with _local_client(app) as client:
        session = client.post("/v1/auth/local-session", json={})
        assert session.status_code == 200, session.text
        # 沿用已有根，不预建新主人、不重建数据。
        assert session.json()["principal"] == "alice"
        assert session.json()["provisioned"] is False
    # 旧待批准迁移开通。
    assert manager.get_account("carol").status == "active"
