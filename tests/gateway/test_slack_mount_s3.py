"""Slack 挂载回归（Step 1 Slack 小建造，2026-12-02）。

钉住本轮接通的三处挂载与门控：

* 入站接收端（``/v1/slack/events``、``/v1/slack/interactive``）已随
  遗留清理批5 删除（Hughes 2026-12-21 批准删 Slack 旧通道）：
  两路径一律 404。Slack 连接中心发送/历史/连接面保留，下方照测。
* 发消息是写操作：管理面无 bearer → 401；有 bearer 但没带已批准
  的审批单号 → 403（网关层）；单号未批准 → 403（中央审批门
  fail-closed，方法体不执行）；已批准 → 200 且适配器收到调用。
  读频道历史是只读：未接通 → 409，接通 → 200。

本文件用 ``get_app()`` 起整机（不是只挂 Slack 路由的裸 FastAPI），
验挂载后的真实行为。全部 fake 签名 / fake token / 临时数据目录，
不用真实 Slack 账号、不发真实消息。签名按 Slack 官方文档算法独立
算（不调生产函数，避免自证自）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_account_backup_endpoint_stream_r1 import PASSWORD
from test_account_backup_exportfix_r1 import _seed_full
from tests.auth_fixture import login_response

_FAKE_BOT_TOKEN = "xoxb-" + "fake-bot-token"
_FAKE_SIGNING_SECRET = "fake-signing-secret"



@pytest.fixture(autouse=True)
def _fake_upstream_validators(monkeypatch):
    """假上游验证通过：本文件不测上游校验口径（回归测试锁定），
    避免假 token 碰真网。"""
    import src.integrations.connection_center as _cc
    monkeypatch.setattr(_cc, "_default_slack_validator",
                        lambda token: True)
    monkeypatch.setattr(_cc, "_default_wordpress_validator",
                        lambda u, n, p: True)

@pytest.fixture
def _env(monkeypatch, tmp_path):
    """每个测试一套独立路径（沿用连接中心回调轮 _env 搭法）。"""
    import src.ai.conversation_store as conversation_module
    import src.kernels.identity as identity_module

    def apply(prefix: str) -> dict:
        base = tmp_path / prefix
        base.mkdir(parents=True, exist_ok=True)
        values = {
            "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
            "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": f"{prefix}-integrity-key",
            "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
            "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
            "JARVIS_ACCOUNT_BACKUP_DB": str(base / "account_backup.sqlite3"),
            "JARVIS_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
            "JARVIS_ACCOUNT_USAGE_DB": str(base / "account_usage.db"),
            "CONVERSATION_DB_PATH": str(base / "conversation_store.db"),
            "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
            "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
            "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
            "MEMORY_DB_PATH": str(base / "kernel_memory.db"),
            "PERSONAL_CONTEXT_DB_PATH": str(base / "personal_context.db"),
            "JARVIS_KNOWLEDGE_DB": str(base / "knowledge_vectors.sqlite3"),
            "JARVIS_WORKBENCH_DB": str(base / "workbench.sqlite3"),
            "JARVIS_KNOWLEDGE_ENTERPRISE_DB": str(
                base / "knowledge_enterprise.sqlite3"
            ),
            "JARVIS_KNOWLEDGE_MEMORY_DB": str(base / "knowledge_memory.sqlite3"),
            "JARVIS_KNOWLEDGE_FILES_DIR": str(base / "knowledge_files"),
            "JARVIS_DATA_DIR": str(base / "data"),
            "AUDIT_DB_PATH": str(base / "audit_store.db"),
            "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
            "JARVIS_ALERTS_STORE_PATH": str(base / "alerts.json"),
            "JARVIS_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
            "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "0",
            "JARVIS_CONNECTION_CENTER_DB": str(base / "connection_center.db"),
        }
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
        monkeypatch.setattr(identity_module, "_global_manager", None)
        monkeypatch.setattr(
            conversation_module,
            "_conversation_store",
            conversation_module.ConversationStore(values["CONVERSATION_DB_PATH"]),
        )
        return values

    return apply


@pytest.fixture(autouse=True)
def _reset_center_singleton():
    import src.gateway.connect_apps as cc_module

    cc_module.set_center(None)
    cc_module.set_service(None)
    yield
    cc_module.set_center(None)
    cc_module.set_service(None)


def _inject_center(monkeypatch, tmp_path, prefix="cc"):
    """注入 stub 中心（内存 vault），返回中心实例。"""
    import src.gateway.connect_apps as cc_module
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter,
        InMemoryCredentialVault,
    )

    center = ConnectionCenter(
        path=str(tmp_path / f"{prefix}.db"), vault=InMemoryCredentialVault()
    )
    cc_module.set_center(center)
    cc_module.set_service(ConnectAppsService(center))
    return center


def _connect_slack(center):
    # 账号面连接（旧单条目面已删）
    import src.gateway.connect_apps as cc_module
    svc = cc_module.get_service()
    account = svc.create_account(
        "slack", label="slack", owner_principal="root1")
    return svc.connect_slack(
        account["account_id"],
        bot_token=_FAKE_BOT_TOKEN,
        signing_secret=_FAKE_SIGNING_SECRET,
        actor="root1",
        validator=lambda token: True,  # 假上游 auth.test 通过
    )


def _owner_headers(_env):
    """Owner bearer（沿用备份轮种子 + 登录模式）。"""
    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app

    _seed_full(_env)
    assert rotate_credential("root1", PASSWORD) is True
    with TestClient(get_app()) as client:
        login = login_response(principal="root1", secret=PASSWORD)
        assert login.status_code == 200, login.text
        return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _fake_slack_client(monkeypatch):
    """网关发消息/读历史用的假适配器：中央审批门 stub + 假传输。

    门 checker 只认 "ok-1" 为已批准，其余一律 pending；传输层按
    Slack 方法名回假成功，不碰真网。
    """
    from src.integrations.approval_gate import WriteApprovalGate
    from src.integrations.base_adapter import AuthType, IntegrationConfig
    from src.integrations.slack_adapter import SlackAdapter

    adapter = SlackAdapter(
        IntegrationConfig(
            name="slack",
            base_url="https://slack.com/api",
            auth_type=AuthType.BEARER_TOKEN,
            api_key=_FAKE_BOT_TOKEN,
            webhook_secret=_FAKE_SIGNING_SECRET,
        )
    )
    adapter.set_central_approval_gate(
        WriteApprovalGate(checker=lambda aid: "approved" if aid == "ok-1" else "pending")
    )
    seen: dict = {}

    def _fake_api_call(self, method, params=None, http_method="POST"):
        seen["method"] = method
        seen["params"] = params
        if method == "chat.postMessage":
            return {"ok": True, "channel": params["channel"], "ts": "123.456"}
        if method == "conversations.history":
            return {
                "ok": True,
                "messages": [{"type": "message", "text": "hi", "ts": "1.0"}],
                "has_more": False,
            }
        return {"ok": True}

    monkeypatch.setattr(SlackAdapter, "_api_call", _fake_api_call)
    monkeypatch.setattr(
        "src.integrations.slack_status._default_client",
        lambda center=None, space_id=None: adapter,
    )
    return adapter, seen


# ---------------------------------------------------------------- 入站（已删）


def test_slack_webhook_routes_removed_return_404(_env, monkeypatch, tmp_path):
    """批5删 Slack 旧通道：events/interactive 两入站路径一律 404，
    即使 Slack 已连接也不复活。"""
    from src.gateway.main import get_app

    _env("sl404")
    _connect_slack(_inject_center(monkeypatch, tmp_path, "sl404"))
    with TestClient(get_app()) as client:
        for path in ("/v1/slack/events", "/v1/slack/interactive"):
            resp = client.post(path, content=b"{}")
            assert resp.status_code == 404, (path, resp.text)




# ---------------------------------------------------------------- 管理面


def test_slack_send_requires_human(_env, monkeypatch, tmp_path):
    """挂载改动没有削弱管理面：发消息无 bearer → 401。"""
    from src.gateway.main import get_app

    _env("slmgmt401")
    _inject_center(monkeypatch, tmp_path, "slmgmt401")
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/connections/slack/send",
            json={"channel": "C123", "text": "hi", "approval_id": "ok-1"},
        )
    assert resp.status_code == 401, resp.text


def test_slack_send_approved_returns_200(_env, monkeypatch, tmp_path):
    """已批准的单号 → 200，适配器收到调用（方法 + 频道 + 文本）。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slsend200"))
    _, seen = _fake_slack_client(monkeypatch)
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/connections/slack/send",
            json={"channel": "C123", "text": "hello slack", "approval_id": "ok-1"},
            headers=headers,
        )
    assert resp.status_code == 200, resp.text
    assert resp.json().get("ok") is True
    assert seen["method"] == "chat.postMessage"
    assert seen["params"]["channel"] == "C123"
    assert seen["params"]["text"] == "hello slack"


def test_slack_send_missing_approval_id_returns_403(_env, monkeypatch, tmp_path):
    """没带审批单号 → 403：网关层先拦，适配器没收到调用。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slsend403"))
    _, seen = _fake_slack_client(monkeypatch)
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/connections/slack/send",
            json={"channel": "C123", "text": "hello slack"},
            headers=headers,
        )
    assert resp.status_code == 403, resp.text
    assert "approval_required" in resp.text
    assert "method" not in seen


def test_slack_send_pending_approval_returns_403(_env, monkeypatch, tmp_path):
    """单号未批准 → 403：中央审批门 fail-closed，方法体不执行。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slsendpend"))
    _, seen = _fake_slack_client(monkeypatch)
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/connections/slack/send",
            json={"channel": "C123", "text": "hello slack", "approval_id": "other-1"},
            headers=headers,
        )
    assert resp.status_code == 403, resp.text
    assert "method" not in seen


def test_slack_send_not_connected_returns_409(_env, monkeypatch, tmp_path):
    """未接通时发消息 → 409，不编发送结果。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "slsend409")
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/connections/slack/send",
            json={"channel": "C123", "text": "hi", "approval_id": "ok-1"},
            headers=headers,
        )
    assert resp.status_code == 409, resp.text
    assert "not_configured" in resp.text


def test_slack_history_connected_returns_200(_env, monkeypatch, tmp_path):
    """读频道历史：接通 → 200，消息列表在位（只读，不用审批）。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slhist200"))
    _fake_slack_client(monkeypatch)
    with TestClient(get_app()) as client:
        resp = client.get(
            "/v1/connections/slack/history",
            params={"channel": "C123", "limit": 5},
            headers=headers,
        )
    assert resp.status_code == 200, resp.text
    assert resp.json()["count"] == 1
    assert resp.json()["messages"][0]["text"] == "hi"


def test_slack_history_not_connected_returns_409(_env, monkeypatch, tmp_path):
    """读频道历史：未接通 → 409。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "slhist409")
    with TestClient(get_app()) as client:
        resp = client.get(
            "/v1/connections/slack/history",
            params={"channel": "C123"},
            headers=headers,
        )
    assert resp.status_code == 409, resp.text


def test_slack_connect_endpoint_stores_credentials(_env, monkeypatch, tmp_path):
    """连接端点：Owner bearer + xoxb Token → 200，中心条目 connected；
    非 xoxb Token → 400。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    center = _inject_center(monkeypatch, tmp_path, "slconn200")
    with TestClient(get_app()) as client:
        created = client.post(
            "/v1/connect-apps/accounts",
            json={"service_id": "slack", "label": "slack"},
            headers=headers)
        assert created.status_code == 200, created.text
        aid = created.json()["account_id"]
        resp = client.post(
            f"/v1/connect-apps/accounts/{aid}/connect-slack",
            json={
                "bot_token": _FAKE_BOT_TOKEN,
                "signing_secret": _FAKE_SIGNING_SECRET,
            },
            headers=headers,
        )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "connected"
    stored = json.loads(center.vault.get(resp.json()["credential_ref"]))
    assert stored["access_token"] == _FAKE_BOT_TOKEN
    with TestClient(get_app()) as client:
        resp = client.post(
            f"/v1/connect-apps/accounts/{aid}/connect-slack",
            json={"bot_token": "not-a-bot-token", "signing_secret": "s"},
            headers=headers,
        )
    assert resp.status_code == 400, resp.text


def test_connections_list_includes_slack(_env, monkeypatch, tmp_path):
    """状态总览含 slack 平台位；单平台详情可查。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "sllist")
    with TestClient(get_app()) as client:
        resp = client.get("/v1/connections", headers=headers)
        assert resp.status_code == 200, resp.text
        platforms = [c["platform"] for c in resp.json()["connections"]]
        assert "slack" in platforms
        assert len(platforms) == 7
        detail = client.get("/v1/connections/slack", headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["platform"] == "slack"
    assert detail.json()["configured"] is False
