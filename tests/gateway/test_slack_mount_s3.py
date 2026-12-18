"""Slack 挂载回归（Step 1 Slack 小建造，2026-12-02）。

钉住本轮接通的三处挂载与门控：

* 入站接收端（``/v1/slack/events``、``/v1/slack/interactive``）不挂
  全局人类鉴权：Slack 推送不带 bearer，鉴权靠 X-Slack-Signature +
  时间戳在端点内验（channels webhook / connection-center 回调同款
  做法）。有效签名 + 无 bearer → 200；错签名 → 401；重放时间戳 →
  401；未连接（无 Signing Secret）→ 409。
* ``url_verification`` 回 challenge；消息事件解析后只回解析结果，
  不代发任何消息；交互回调解析后只回动作列表。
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

import hashlib
import hmac
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_account_backup_endpoint_stream_r1 import PASSWORD
from test_account_backup_exportfix_r1 import _seed_full

_FAKE_BOT_TOKEN = "xoxb-fake-bot-token"
_FAKE_SIGNING_SECRET = "fake-signing-secret"


def _slack_signature(secret: str, timestamp: str, body: bytes) -> str:
    """按 Slack 官方文档算法独立算 v0 签名（不调生产函数）。"""
    base = f"v0:{timestamp}:{body.decode('utf-8')}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), base, hashlib.sha256).hexdigest()
    return f"v0={digest}"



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
    import src.gateway.connection_center as cc_module

    cc_module.set_center(None)
    yield
    cc_module.set_center(None)


def _inject_center(monkeypatch, tmp_path, prefix="cc"):
    """注入 stub 中心（内存 vault），返回中心实例。"""
    import src.gateway.connection_center as cc_module
    from src.integrations.connection_center import (
        ConnectionCenter,
        InMemoryCredentialVault,
    )

    center = ConnectionCenter(
        path=str(tmp_path / f"{prefix}.db"), vault=InMemoryCredentialVault()
    )
    cc_module.set_center(center)
    return center


def _connect_slack(center):
    return center.connect_slack(
        bot_token=_FAKE_BOT_TOKEN,
        signing_secret=_FAKE_SIGNING_SECRET,
        visible_bots=[],
        validator=lambda token: True,  # 假上游 auth.test 通过
    )


def _owner_headers(_env):
    """Owner bearer（沿用备份轮种子 + 登录模式）。"""
    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app

    _seed_full(_env)
    assert rotate_credential("root1", PASSWORD) is True
    with TestClient(get_app()) as client:
        login = client.post(
            "/v1/auth/login", json={"principal": "root1", "secret": PASSWORD}
        )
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


def _signed_headers(body: bytes, secret: str = _FAKE_SIGNING_SECRET, timestamp: str | None = None):
    ts = timestamp if timestamp is not None else str(int(time.time()))
    return {
        "X-Slack-Signature": _slack_signature(secret, ts, body),
        "X-Slack-Request-Timestamp": ts,
    }


# ---------------------------------------------------------------- 入站


def test_slack_events_url_verification_valid_signature_no_bearer_returns_200(_env, monkeypatch, tmp_path):
    """断路回归：有效签名 + 无 bearer + url_verification 必须 200 回 challenge。"""
    from src.gateway.main import get_app

    _env("sl200")
    _connect_slack(_inject_center(monkeypatch, tmp_path, "sl200"))
    body = json.dumps({"type": "url_verification", "challenge": "test-challenge-123"}).encode()
    with TestClient(get_app()) as client:
        resp = client.post("/v1/slack/events", content=body, headers=_signed_headers(body))
    assert resp.status_code == 200, resp.text
    assert resp.json().get("challenge") == "test-challenge-123"


def test_slack_events_bad_signature_returns_401(_env, monkeypatch, tmp_path):
    """错签名 → 401，端点内签名校验在跑。"""
    from src.gateway.main import get_app

    _env("sl401")
    _connect_slack(_inject_center(monkeypatch, tmp_path, "sl401"))
    body = json.dumps({"type": "url_verification", "challenge": "x"}).encode()
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/slack/events",
            content=body,
            headers=_signed_headers(body, secret="wrong-secret"),
        )
    assert resp.status_code == 401, resp.text
    assert "bad_slack_signature" in resp.text


def test_slack_events_stale_timestamp_returns_401(_env, monkeypatch, tmp_path):
    """重放时间戳（10 分钟前）→ 401：5 分钟防重放在跑。"""
    from src.gateway.main import get_app

    _env("slreplay")
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slreplay"))
    body = json.dumps({"type": "url_verification", "challenge": "x"}).encode()
    stale = str(int(time.time()) - 600)
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/slack/events", content=body, headers=_signed_headers(body, timestamp=stale)
        )
    assert resp.status_code == 401, resp.text


def test_slack_events_not_connected_returns_409_not_401(_env, monkeypatch, tmp_path):
    """未连接（无 Signing Secret）→ 409（不是 401）：端点自己的检查在跑。"""
    from src.gateway.main import get_app

    _env("sl409")
    _inject_center(monkeypatch, tmp_path, "sl409")
    body = json.dumps({"type": "url_verification", "challenge": "x"}).encode()
    with TestClient(get_app()) as client:
        resp = client.post("/v1/slack/events", content=body, headers=_signed_headers(body))
    assert resp.status_code == 409, resp.text
    assert "not_configured" in resp.text


def test_slack_events_message_parsed_no_send(_env, monkeypatch, tmp_path):
    """消息事件解析后只回解析结果：handled 为真，文本在位，不触发外发。"""
    from src.gateway.main import get_app

    _env("slmsg")
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slmsg"))
    body = json.dumps(
        {
            "type": "event_callback",
            "event": {
                "type": "message",
                "channel": "C123",
                "user": "U123",
                "text": "hello",
                "ts": "123.456",
            },
        }
    ).encode()
    with TestClient(get_app()) as client:
        resp = client.post("/v1/slack/events", content=body, headers=_signed_headers(body))
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data.get("ok") is True
    assert data.get("handled") is True
    assert data["message"]["text"] == "hello"
    assert data["message"]["channel"] == "C123"


def test_slack_interactive_valid_signature_returns_actions(_env, monkeypatch, tmp_path):
    """交互回调：有效签名 + payload → 200，动作解析在位。"""
    from src.gateway.main import get_app

    _env("slint")
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slint"))
    payload = {
        "type": "block_actions",
        "user": {"id": "U1", "username": "alice"},
        "channel": {"id": "C1", "name": "general"},
        "actions": [{"action_id": "approve", "value": "ok-1", "block_id": "b1"}],
    }
    body = urlencode({"payload": json.dumps(payload)}).encode()
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/slack/interactive",
            content=body,
            headers={
                **_signed_headers(body),
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
    assert resp.status_code == 200, resp.text
    actions = resp.json().get("actions")
    assert isinstance(actions, list) and len(actions) == 1
    assert actions[0]["action_id"] == "approve"
    assert actions[0]["value"] == "ok-1"


def test_slack_interactive_bad_signature_returns_401(_env, monkeypatch, tmp_path):
    """交互回调错签名 → 401。"""
    from src.gateway.main import get_app

    _env("slint401")
    _connect_slack(_inject_center(monkeypatch, tmp_path, "slint401"))
    payload = {"type": "block_actions", "actions": []}
    body = urlencode({"payload": json.dumps(payload)}).encode()
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/slack/interactive",
            content=body,
            headers={
                **_signed_headers(body, secret="wrong-secret"),
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
    assert resp.status_code == 401, resp.text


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
        resp = client.post(
            "/v1/connection-center/slack/connect",
            json={
                "bot_token": _FAKE_BOT_TOKEN,
                "signing_secret": _FAKE_SIGNING_SECRET,
                "visible_bots": [],
            },
            headers=headers,
        )
    assert resp.status_code == 200, resp.text
    assert center.get("slack")["status"] == "connected"
    stored = json.loads(center.vault.get("connctr/slack"))
    assert stored["access_token"] == _FAKE_BOT_TOKEN
    with TestClient(get_app()) as client:
        resp = client.post(
            "/v1/connection-center/slack/connect",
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
