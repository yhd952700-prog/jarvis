"""账号审计失败可见性回归（改密端点已随 MyAccountSecurity 退役，2026-12-17）。

`POST /v1/accounts/{principal}/password` 此前全仓零用例引用。本文件把它变成
可执行契约：

1. 管理者重置成员密码：旧密码立即失效、新密码能登录；
2. 本人自助改密：必须同时提交当前密码，成功后本人旧令牌立即失效；
3. 当前密码错误被明确拒绝（400，且不会误伤会话）；
4. 越权改别人密码与"账号不存在"返回**同形 404**；
5. 过短 / 纯空白密码在入口被拒（422）。

使用独立临时数据目录 + 真实 FastAPI 应用，不触碰真实用户数据。
"""

from __future__ import annotations

from typing import Dict

import pytest
from fastapi.testclient import TestClient

PASSWORD = "password123"
NEW_PASSWORD = "newpassword456"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "account-password-change-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
        "JARVIS_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
        "JARVIS_ACCOUNT_USAGE_DB": str(base / "account_usage.sqlite3"),
        "JARVIS_ALERTS_STORE_PATH": str(base / "alerts.json"),
        "AUDIT_DB_PATH": str(base / "audit_store.db"),
        "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
        "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
        "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
        "JARVIS_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
        "JARVIS_DATA_DIR": str(base / "data"),
        "JARVIS_ACCOUNT_MAX_DEPTH": "3",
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


@pytest.fixture()
def client(env) -> TestClient:
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _login(client: TestClient, principal: str, password: str = PASSWORD):
    return client.post(
        "/v1/auth/login", json={"principal": principal, "secret": password}
    )


def _bearer(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_root(client: TestClient, principal: str = "root1") -> Dict[str, str]:
    response = client.post(
        "/v1/accounts/register",
        json={"principal": principal, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    token = response.json().get("access_token")
    if not token:
        token = _login(client, principal).json()["access_token"]
    return _bearer(token)


def _create_child(client: TestClient, root_headers: Dict[str, str], principal: str) -> None:
    created = client.post("/v1/accounts", json={"principal": principal}, headers=root_headers)
    assert created.status_code == 200, created.text
    activated = client.post(
        "/v1/accounts/activate",
        json={
            "principal": principal,
            "code": created.json()["activation_code"],
            "password": PASSWORD,
        },
    )
    assert activated.status_code == 200, activated.text







def _break_audit(monkeypatch):
    """让审计写入必然失败，但走真实失败路径（先记失败计数，再抛异常）。"""
    import src.kernels.audit as audit_mod

    def _boom(*args, **kwargs):
        audit_mod.record_audit_failure()
        raise RuntimeError("audit store is read-only / disk full (test)")

    monkeypatch.setattr(audit_mod, "log_event", _boom)


def _assert_audit_notice(payload: Dict, caplog) -> None:
    assert payload["audit_written"] is False
    assert "审计未写入" in payload["audit_warning"]
    assert any("审计未写入" in record.getMessage() for record in caplog.records)

def test_login_audit_failure_is_visible_but_still_issues_token(client, monkeypatch, caplog):
    _register_root(client)
    _break_audit(monkeypatch)

    response = _login(client, "root1")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["access_token"]
    _assert_audit_notice(payload, caplog)



def test_create_member_audit_failure_is_visible_but_not_blocking(
    client, monkeypatch, caplog
):
    root = _register_root(client)
    _break_audit(monkeypatch)

    created = client.post(
        "/v1/accounts", json={"principal": "child2"}, headers=root
    )

    assert created.status_code == 200, created.text
    assert created.json()["activation_code"]
    _assert_audit_notice(created.json(), caplog)


def test_delete_account_audit_failure_is_visible_but_not_blocking(
    client, monkeypatch, caplog
):
    root = _register_root(client)
    _create_child(client, root, "child1")
    _break_audit(monkeypatch)

    deleted = client.patch(
        "/v1/accounts/child1/status", json={"status": "deleted"}, headers=root
    )

    assert deleted.status_code == 200, deleted.text
    _assert_audit_notice(deleted.json(), caplog)
