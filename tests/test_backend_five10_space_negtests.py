"""后端融合第十批分片 B：Space 负测扩面（新面）。

三面：统一收件箱 /v1/inbox（viewer 未用 + sync/gmail 旁路）/
meetings/google（无 space 门旁路）/ 任务台账（owner 命中绕 Space
成员门）。跨 Space、非成员、自报 space_id 一律拒绝且零副作用；
同 Space / owner / root 正对照照常。真实 CompanySpaceStore / 真实
账号树 / 真实 HTTP / 真实连接中心与台账，外部 API 以 httpx
MockTransport 计数（不碰真网），无业务 Mock。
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

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "carol", "dave"):
        manager.register_self_service_account(name)

    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_A3S_STATE_FILE", str(tmp_path / "a3s.json"))
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a.json"))
    monkeypatch.setenv("JARVIS_INBOX_EXTERNAL_FILE",
                       str(tmp_path / "inbox_external.json"))
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(tmp_path / "ledger.db"))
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

    calls = []

    def handler(request):
        calls.append((request.method, str(request.url)))
        path = request.url.path
        if path.endswith("/messages") and request.method == "GET":
            return httpx.Response(
                200, json={"messages": [{"id": "m-a1"}]})
        if "/messages/m-a1" in path:
            return httpx.Response(200, json={
                "id": "m-a1", "snippet": "甲公司机密邮件",
                "payload": {"headers": [
                    {"name": "From", "value": "x@example.com"},
                    {"name": "Subject", "value": "甲机密主题"},
                    {"name": "Date",
                     "value": "Sat, 19 Dec 2026 10:00:00 +0000"}]}})
        if "/calendars/" in path:
            return httpx.Response(200, json={"items": [{
                "id": "ev-a", "summary": "甲公司会议",
                "start": {"dateTime": "2026-12-20T10:00:00Z"},
                "end": {"dateTime": "2026-12-20T11:00:00Z"}}]})
        return httpx.Response(200, json={})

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


def _connect_google_bound_a(env):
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


def _seed_inbox(env):
    from src.gateway import a2a
    a2a.save_state({
        "notifications": [
            {"id": "notice-a", "kind": "done", "title": "甲通知",
             "body": "甲公司结果", "owner": "alice", "bot_id": "bot-a",
             "created_at": "2026-12-19T10:00:00+00:00", "acked": False},
            {"id": "notice-b", "kind": "done", "title": "乙通知",
             "body": "乙公司结果", "owner": "bob", "bot_id": "bot-b",
             "created_at": "2026-12-19T10:01:00+00:00", "acked": False},
        ],
        "pending_confirmations": [
            {"id": "confirm-a", "source_account_id": "alice",
             "bot_name": "员工甲", "kind": "confirm", "title": "甲待确认",
             "detail": "甲公司待确认详情", "status": "pending",
             "created_at": "2026-12-19T10:02:00+00:00"},
        ],
        "inbox_read": [],
    })


# ------------------------------------------------------------------ inbox
def test_inbox_list_summary_read_scoped_to_viewer(env):
    _seed_inbox(env)
    c = env["client"]
    # bob 只见乙通知；甲通知/甲待确认不进列表与计数。
    r = c.get("/v1/inbox/messages", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    ids = {m["id"] for m in r.json()["messages"]}
    assert "notice-b" in ids and "notice-a" not in ids, ids
    assert "confirm-a" not in ids, ids
    assert "甲公司" not in r.text
    r = c.get("/v1/inbox/summary", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    assert r.json()["total"] == 1, r.text
    # 自报甲 Space：bob 非成员中性 404。
    r = c.get(f"/v1/inbox/messages?space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 404, r.text
    # bob 标甲通知/待确认已读：中性 404 且零副作用。
    for mid in ("notice-a", "confirm-a"):
        r = c.post(f"/v1/inbox/messages/{mid}/read", headers=_auth("bob"))
        assert r.status_code == 404, (mid, r.text)
    from src.gateway import a2a
    state = a2a.load_state()
    notice = next(n for n in state["notifications"] if n["id"] == "notice-a")
    assert notice["acked"] is False
    assert state.get("inbox_read") in ([], None), state.get("inbox_read")
    # 正对照：alice 见甲两条并可标已读；root 见全部。
    r = c.get("/v1/inbox/messages", headers=_auth("alice"))
    ids = {m["id"] for m in r.json()["messages"]}
    assert {"notice-a", "confirm-a"} <= ids and "notice-b" not in ids, ids
    r = c.post("/v1/inbox/messages/notice-a/read", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    r = c.get("/v1/inbox/messages", headers=_auth("boss"))
    ids = {m["id"] for m in r.json()["messages"]}
    assert {"notice-a", "notice-b", "confirm-a"} <= ids, ids


def test_inbox_gmail_sync_space_gate_and_stamped_visibility(env):
    _connect_google_bound_a(env)
    c = env["client"]
    # bob 省略 / 自报乙 / 自报甲同步：不得借绑甲条目拉信，零外部调用。
    for suffix in ("", f"?space_id={env['b']}", f"?space_id={env['a']}"):
        r = c.post(f"/v1/inbox/sync/gmail{suffix}", headers=_auth("bob"))
        assert r.status_code in (200, 404), (suffix, r.text)
        if r.status_code == 200:
            assert r.json().get("synced", 0) == 0, r.text
    # alice 省略 space_id：绑定条目不可见（须带 Space 上下文）。
    r = c.post("/v1/inbox/sync/gmail", headers=_auth("alice"))
    assert r.status_code == 200 and r.json().get("synced", 0) == 0, r.text
    assert env["calls"] == [], env["calls"]
    # 正对照：alice 带甲 Space 同步成功；邮件只对 alice/root 可见。
    r = c.post(f"/v1/inbox/sync/gmail?space_id={env['a']}",
               headers=_auth("alice"))
    assert r.status_code == 200 and r.json().get("synced") == 1, r.text
    assert env["calls"], "正对照应真调用 Gmail"
    r = c.get("/v1/inbox/messages", headers=_auth("bob"))
    assert "甲机密" not in r.text, r.text
    r = c.get("/v1/inbox/messages", headers=_auth("alice"))
    assert "甲机密主题" in r.text, r.text
    # bob 标该邮件已读 404 零副作用；alice 可标。
    r = c.post("/v1/inbox/messages/gmail:m-a1/read", headers=_auth("bob"))
    assert r.status_code == 404, r.text
    r = c.post("/v1/inbox/messages/gmail:m-a1/read", headers=_auth("alice"))
    assert r.status_code == 200, r.text


# --------------------------------------------------------------- meetings
def test_meetings_google_space_gate(env):
    # 日历只认 env owner 后备（中心无 calendar 条目）：成员经
    # meetings 面借 env 以 owner 身份读日历即旁路（五九已修
    # connections 日历面，本面未修）。
    env["monkeypatch"].setenv("JARVIS_GOOGLE_ACCESS_TOKEN", "env-token")
    c = env["client"]
    # bob 省略/自报乙/自报甲读 Google 会议：拒绝且零调用、不泄漏标题。
    for suffix in ("", f"?space_id={env['b']}", f"?space_id={env['a']}"):
        r = c.get(f"/v1/meetings/google{suffix}", headers=_auth("bob"))
        assert r.status_code in (404, 409), (suffix, r.text)
        assert "甲公司会议" not in r.text
    # alice 省略：绑定条目不可见 409。
    r = c.get("/v1/meetings/google", headers=_auth("alice"))
    assert r.status_code == 409, r.text
    assert env["calls"] == [], env["calls"]
    # alice 带甲 Space：env 后备不进 Space，仍 409 零调用（与
    # connections 日历面同口径）；正对照 root 省略不限域照常。
    r = c.get(f"/v1/meetings/google?space_id={env['a']}",
              headers=_auth("alice"))
    assert r.status_code == 409, r.text
    assert env["calls"] == [], env["calls"]
    r = c.get("/v1/meetings/google", headers=_auth("boss"))
    assert r.status_code == 200 and "甲公司会议" in r.text, r.text


# ------------------------------------------------------------------ tasks
def test_task_space_membership_gate_beyond_owner(env):
    from src.gateway.task_ledger import get_task_ledger
    ledger = get_task_ledger()
    ledger.sync_goal({
        "goal_id": "task-a1", "natural_language": "甲公司任务",
        "state": "pending", "owner_account_id": "dave",
        "space_id": env["a"], "tasks": [],
    })
    task = ledger.get_task("task-a1")
    assert task and task.get("space_id") == env["a"], task
    c = env["client"]
    # dave 是 owner 但非甲 Space 成员：单查/步骤/列表/批量全拒零副作用。
    for path in ("/v1/tasks/task-a1", "/v1/tasks/task-a1/steps",
                 "/v1/tasks/task-a1/runs"):
        r = c.get(path, headers=_auth("dave"))
        assert r.status_code == 404, (path, r.text)
        assert "甲公司任务" not in r.text
    r = c.get("/v1/tasks", headers=_auth("dave"))
    assert r.status_code == 200 and "task-a1" not in r.text, r.text
    r = c.post("/v1/tasks/batch", json={
        "action": "set_deferred", "task_ids": ["task-a1"],
        "deferred": True}, headers=_auth("dave"))
    assert r.status_code == 200, r.text
    assert r.json()["results"][0]["status"] == "not_found", r.text
    assert not ledger.get_task("task-a1").get("deferred")
    # 正对照：dave 入甲 Space 后可读；root 不限域可读。
    env["store"].add_member(env["a"], "dave", "member", actor="alice")
    r = c.get("/v1/tasks/task-a1", headers=_auth("dave"))
    assert r.status_code == 200 and "甲公司任务" in r.text, r.text
    r = c.get("/v1/tasks", headers=_auth("dave"))
    assert "task-a1" in r.text, r.text
    r = c.get("/v1/tasks/task-a1", headers=_auth("boss"))
    assert r.status_code == 200, r.text
