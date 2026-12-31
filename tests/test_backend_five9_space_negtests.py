"""后端融合第九批分片 D：Space 最终隔离负测扩面（新面）。

三面：connector（gmail/calendar/whatsapp）/ cost usage 读 / voice
pending。跨 Space、非成员、自报 space_id 一律拒绝且零副作用；
同 Space / owner / root 正对照照常。真实 CompanySpaceStore / 真实
账号树 / 真实 HTTP / 真实连接中心，外部 API 以 httpx MockTransport
计数（不碰真网），无业务 Mock。
"""
from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token


def _auth(subject: str) -> dict:
    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.kernels.identity import get_identity_manager
    from src.workbench.store import _reset_workbench_store, get_workbench_store

    # 身份完整性键必须在 manager 构造/注册之前就位：否则行未签名落盘，
    # 网关启动重载全被拒、账号树为空、人人变 standalone root（负测失效）。
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", "five9-space-negtests-test-key")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    import src.kernels.identity as _identity_module
    monkeypatch.setattr(_identity_module, "_global_manager", None)
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "carol"):
        manager.register_self_service_account(name)

    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    # 身份库 fail-closed：无完整性键时存盘行重载全被拒，账号树消失
    # （同 test_cross_account_isolation 残留修复口径）。
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", "five9-space-negtests-test-key")
    monkeypatch.setenv("JARVIS_A3S_STATE_FILE", str(tmp_path / "a3s.json"))
    monkeypatch.setenv("JARVIS_CONNECTION_CENTER_DB",
                       str(tmp_path / "connection_center.db"))
    monkeypatch.delenv("JARVIS_GOOGLE_ACCESS_TOKEN", raising=False)
    _reset_company_space_store()
    _reset_workbench_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    store.add_member(a["space_id"], "carol", "viewer", actor="alice")
    store.bind_bot("bot-a", a["company_id"])
    store.bind_bot("bot-b", b["company_id"])
    wb = get_workbench_store()
    wb.create_bot("alice", {"id": "bot-a", "name": "员工甲",
                            "company_id": a["company_id"],
                            "space_id": a["space_id"]})
    wb.create_bot("bob", {"id": "bot-b", "name": "员工乙",
                          "company_id": b["company_id"],
                          "space_id": b["space_id"]})

    # 外部 Google API 计数 transport：任何真实调用都记一笔。
    calls = []

    def handler(request):
        calls.append((request.method, str(request.url)))
        if request.url.path.endswith("/messages/send"):
            return httpx.Response(200, json={"id": "sent-1"})
        if "/calendars/" in request.url.path:
            return httpx.Response(200, json={"items": [], "id": "ev-1"})
        return httpx.Response(200, json={"messages": []})

    # 连接中心默认 vault 在测试环境无密钥后端：注入共享内存 vault
    # （与既有 connection_center 测试同法），中心条目/归属仍走真实 DB。
    import src.integrations.connection_center as cc_module
    vault = cc_module.InMemoryCredentialVault()
    monkeypatch.setattr(cc_module, "default_vault", lambda: vault)

    import src.integrations.google_workspace as gw
    monkeypatch.setattr(
        gw, "_client",
        lambda transport=None: httpx.Client(
            transport=httpx.MockTransport(handler), timeout=5.0))

    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "store": store, "tmp": tmp_path, "calls": calls,
               "monkeypatch": monkeypatch}
    _reset_company_space_store()
    _reset_workbench_store()


def _connect_gmail_bound_a(env):
    """连接中心 gmail 条目绑定甲 Space（真实 OAuth 回调 + 改绑归属）。"""
    from src.integrations.connection_center import ConnectionCenter
    mp = env["monkeypatch"]
    mp.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
    mp.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_SECRET", "stub-secret")
    center = ConnectionCenter()
    start = center.begin_oauth("gmail", redirect_uri="http://127.0.0.1/cb")
    center.handle_oauth_callback(
        "gmail", code="stub-code", state=start["state"],
        token_exchange=lambda p: {
            "access_token": "gmail-access-a",
            "refresh_token": "gmail-refresh-a", "expires_in": 3600,
            "scope": "https://www.googleapis.com/auth/gmail.send"})
    center.set_ownership("gmail", space_id=env["a"], owners=["alice"])



def _approved_send_id(principal):
    """CAP-02 对外发送恒审批：正对照须带一张已批准的审批单。"""
    from src.gateway.decision_approval import create_decision_approval
    from src.workflow.store import get_workflow_store

    created = create_decision_approval(
        title="发送邮件", operation="connections.gmail.send",
        reason="five9 正对照", submitted_by=principal,
        owner_account_id=principal, approvers=[principal])
    get_workflow_store().decide_approval(
        created["approval_id"], decision="approved",
        decided_by=principal)
    return created["approval_id"]

# ------------------------------------------------------------- connector
def test_gmail_bound_space_cross_member_zero_calls(env):
    _connect_gmail_bound_a(env)
    c = env["client"]
    body = {"to": "x@example.com", "subject": "s", "body": "hi"}
    # bob 非甲成员：省略 / 自报乙 / 自报甲，全部拒绝且零外部调用。
    for payload in (dict(body), dict(body, space_id=env["b"]),
                    dict(body, space_id=env["a"])):
        r = c.post("/v1/connections/gmail/send", json=payload,
                   headers=_auth("bob"))
        assert r.status_code in (404, 409), (payload, r.text)
    # alice 甲 owner 省略 space_id：绑定条目不可见（须带 Space 上下文）。
    r = c.post("/v1/connections/gmail/send", json=body,
               headers=_auth("alice"))
    assert r.status_code == 409, r.text
    # gmail sync 同门。
    r = c.post("/v1/connections/gmail/sync",
               json={"max_results": 5, "space_id": env["a"]},
               headers=_auth("bob"))
    assert r.status_code == 404, r.text
    assert env["calls"] == [], env["calls"]
    # 正对照：alice 带甲 Space + 已批审批单发送成功，只调用一次；
    # root 省略不限域（同样须带审批单，CAP-02 对外发送恒审批）。
    r = c.post("/v1/connections/gmail/send",
               json=dict(body, space_id=env["a"],
                         approval_id=_approved_send_id("alice")),
               headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert len(env["calls"]) == 1
    r = c.post("/v1/connections/gmail/send",
               json=dict(body, approval_id=_approved_send_id("boss")),
               headers=_auth("boss"))
    assert r.status_code == 200, r.text
    assert len(env["calls"]) == 2


def test_gmail_env_fallback_not_for_space_members(env):
    # env 全局 token 是 owner 后备：成员（省略/自报本 Space）不得借用
    # 以 owner 身份发信；root 不限域照常。
    env["monkeypatch"].setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    c = env["client"]
    body = {"to": "x@example.com", "subject": "s", "body": "hi"}
    for subject, payload in (("alice", dict(body)),
                             ("alice", dict(body, space_id=env["a"])),
                             ("bob", dict(body, space_id=env["b"]))):
        r = c.post("/v1/connections/gmail/send", json=payload,
                   headers=_auth(subject))
        assert r.status_code == 409, (subject, payload, r.text)
    assert env["calls"] == [], env["calls"]
    r = c.post("/v1/connections/gmail/send",
               json=dict(body, approval_id=_approved_send_id("boss")),
               headers=_auth("boss"))
    assert r.status_code == 200, r.text
    assert len(env["calls"]) == 1


def test_calendar_and_whatsapp_member_zero_calls(env):
    env["monkeypatch"].setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    c = env["client"]
    # 日历 env 全局凭证：成员读/建/删一律拒绝零调用，自报他人 Space 404。
    r = c.get("/v1/connections/calendar/google/events",
              headers=_auth("alice"))
    assert r.status_code == 409, r.text
    r = c.get(f"/v1/connections/calendar/google/events"
              f"?space_id={env['a']}", headers=_auth("bob"))
    assert r.status_code == 404, r.text
    r = c.post("/v1/connections/calendar/google/events",
               json={"title": "会", "start": "2026-12-20T10:00:00Z",
                     "space_id": env["a"]},
               headers=_auth("alice"))
    assert r.status_code == 409, r.text
    r = c.delete("/v1/connections/calendar/google/events/ev-1",
                 headers=_auth("bob"))
    assert r.status_code == 409, r.text
    # WhatsApp env 通道无 Space 绑定面：成员发送 403 零副作用。
    r = c.post("/v1/connections/whatsapp/send",
               json={"to": "+10000000000", "text": "hi"},
               headers=_auth("alice"))
    assert r.status_code == 403, r.text
    assert env["calls"] == [], env["calls"]
    # 正对照：root 读日历照常（env 后备不限域）。
    r = c.get("/v1/connections/calendar/google/events",
              headers=_auth("boss"))
    assert r.status_code == 200, r.text
    assert len(env["calls"]) == 1


# ------------------------------------------------------------------ usage
def test_bot_usage_routes_removed_all_404(env):
    """a2a usage 三条已随遗留清理批5 删除（Hughes 批准）：owner、
    跨 owner、root 一律 404，不泄漏用量/cap。"""
    c = env["client"]
    for subject in ("alice", "bob", "carol", "boss"):
        r = c.post("/v1/a2a/usage/caps",
                   json={"bot_id": "bot-a", "cap_usd": 12.5},
                   headers=_auth(subject))
        assert r.status_code == 404, (subject, r.text)
        for path in ("/v1/a2a/usage/bot/bot-a", "/v1/a2a/usage/caps/bot-a"):
            r = c.get(path, headers=_auth(subject))
            assert r.status_code == 404, (subject, path, r.text)
            assert "12.5" not in r.text


# ------------------------------------------------------------------ voice
def test_voice_pending_cross_principal_invisible_undecidable(env):
    from src.gateway import a3s
    item = a3s.submit_voice_command("把旧报告删掉", owner="alice")
    assert item["action"] == "needs_confirmation", item
    cid = item["confirmation_id"]
    # bob 列表看不见、确认/取消均中性不可见，条目状态不变。
    assert a3s.list_voice_pending("bob") == []
    for fn in (a3s.confirm_voice_command, a3s.cancel_voice_command):
        with pytest.raises(LookupError):
            fn("bob", cid)
    pending = a3s.list_voice_pending("alice")
    assert len(pending) == 1, pending
    assert pending[0]["status"] == "pending"
    # 正对照：alice 本人确认成功。
    assert a3s.confirm_voice_command("alice", cid)["status"] == "confirmed"

