"""企业应用生产面测试（项目 Jira / CRM HubSpot / 客服 Zendesk）。

本地真 HTTP 服务器验线缆三类读写；不连 Hughes 未授权账号、不外发。
写恒审批 fail-closed；SSRF 守卫默认拒 loopback/http。
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from src.integrations import enterprise_apps as apps
from src.integrations.approval_gate import ApprovalRequiredError

SEEN = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, payload, code=200):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_GET(self):
        SEEN.append(("GET", self.path, self.headers.get("Authorization", "")))
        p = self.path.split("?")[0]
        if p == "/rest/api/3/myself":
            return self._send({"accountId": "u1", "displayName": "Hughes"})
        if p == "/rest/api/3/serverInfo":
            return self._send({"serverTitle": "Local Jira", "version": "1"})
        if p == "/rest/api/3/issue/PROJ-1":
            return self._send({"key": "PROJ-1", "fields": {
                "summary": "新议题", "issuetype": {"name": "Task"},
                "status": {"name": "To Do"},
                "project": {"key": "PROJ", "name": "项目"}}})
        if p == "/oauth/v1/access-tokens/info":
            return self._send({"hub_id": 42, "app_id": 7})
        if p == "/crm/v3/objects/contacts":
            return self._send({"results": [{
                "id": "101", "properties": {
                    "email": "a@example.com", "firstname": "Alice",
                    "lastname": "A"}}]})
        if p == "/api/v2/users/me":
            return self._send({"user": {"id": 9, "name": "Agent"}})
        if p == "/api/v2/tickets":
            return self._send({"tickets": [{
                "id": 5, "subject": "求助", "status": "new"}],
                "count": 1})
        return self._send({"error": "not found"}, 404)

    def do_POST(self):
        body = self._body()
        SEEN.append(("POST", self.path, body))
        p = self.path.split("?")[0]
        if p == "/rest/api/3/search":
            return self._send({"total": 1, "startAt": 0, "maxResults": 20,
                               "issues": [{"key": "PROJ-1", "fields": {
                                   "summary": "已有议题",
                                   "status": {"name": "To Do"},
                                   "project": {"key": "PROJ"}}}]})
        if p == "/rest/api/3/issue":
            assert body["fields"]["summary"] == "新议题"
            return self._send({"key": "PROJ-1"}, 201)
        if p == "/crm/v3/objects/contacts":
            assert body["properties"]["email"] == "bob@example.com"
            return self._send({"id": "102", "properties": {
                "email": "bob@example.com", "firstname": "Bob"}}, 201)
        if p == "/api/v2/tickets":
            assert body["ticket"]["subject"] == "新工单"
            return self._send({"ticket": {
                "id": 6, "subject": "新工单", "status": "new"}}, 201)
        return self._send({"error": "not found"}, 404)


@pytest.fixture(scope="module")
def base():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def _approved_id(tmp_path, monkeypatch, operation):
    """真审批单：绑 operation、已批、经消费面一单一次。

    旧夹具只 mock checker 查状态，默认门已改走 consumer
    （绑 operation+过期+一单一次），mock 不再放行；这里建
    真台账单走完整消费链，不绕审批门。
    """
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(str(tmp_path / "wf.db"))
    monkeypatch.setattr(
        "src.workflow.store.get_workflow_store", lambda: store)
    approval = store.create_approval(
        run_id="", step_id="", node_id="", def_id="team",
        title="t", operation=operation, reason="r",
        approvers=["owner"], submitted_by="owner",
        owner_account_id="owner", timeout_seconds=3600)
    aid = str(approval["approval_id"])
    store.decide_approval(aid, decision="approved", decided_by="owner")
    return aid


def test_status_honest_unconnected():
    out = apps.status()
    assert [s["connected"] for s in out["services"]] == [False] * 3
    assert out["credentials_stored"] is False


def test_ssrf_guard_blocks_loopback_and_http_by_default(base):
    with pytest.raises(apps.EnterpriseAppError) as ei:
        apps.test_connection("jira", base, "u@example.com", "tok")
    assert ei.value.kind == "ssrf_blocked"


def test_jira_project_local_real_server(base, monkeypatch, tmp_path):
    out = apps.test_connection("jira", base, "u@example.com", "tok",
                               allow_private=True)
    assert out["status"] == "connected"
    rows = apps.list_items("jira", base, "u@example.com", "tok",
                           allow_private=True)
    assert rows["total"] == 1
    assert rows["items"][0]["key"] == "PROJ-1"
    # 未批拒写
    with pytest.raises(ApprovalRequiredError):
        apps.create_item("jira", base, "u@example.com", "tok",
                         title="新议题", project_key="PROJ",
                         allow_private=True)
    aid = _approved_id(tmp_path, monkeypatch, "jira.create_issue")
    created = apps.create_item(
        "jira", base, "u@example.com", "tok", title="新议题",
        project_key="PROJ", approval_id=aid, allow_private=True)
    assert created["item"]["key"] == "PROJ-1"
    with pytest.raises(ApprovalRequiredError):  # 一单一次重放拒写
        apps.create_item(
            "jira", base, "u@example.com", "tok", title="新议题",
            project_key="PROJ", approval_id=aid,
            allow_private=True)


def test_hubspot_crm_local_real_server(base, monkeypatch, tmp_path):
    out = apps.test_connection("hubspot", base, "", "tok",
                               allow_private=True)
    assert out["status"] == "connected"
    rows = apps.list_items("hubspot", base, "", "tok",
                           allow_private=True)
    assert rows["items"][0]["email"] == "a@example.com"
    with pytest.raises(ApprovalRequiredError):
        apps.create_item("hubspot", base, "", "tok", title="Bob",
                         email="bob@example.com", allow_private=True)
    aid = _approved_id(tmp_path, monkeypatch, "hubspot.create_contact")
    created = apps.create_item(
        "hubspot", base, "", "tok", title="Bob",
        email="bob@example.com", approval_id=aid, allow_private=True)
    assert created["item"]["id"] == "102"
    with pytest.raises(ApprovalRequiredError):
        apps.create_item(
            "hubspot", base, "", "tok", title="Bob",
            email="bob@example.com", approval_id=aid,
            allow_private=True)


def test_zendesk_support_local_real_server(base, monkeypatch, tmp_path):
    url = base + "/api/v2/"
    out = apps.test_connection("zendesk", url, "agent@example.com",
                               "tok", allow_private=True)
    assert out["status"] == "connected"
    rows = apps.list_items("zendesk", url, "agent@example.com", "tok",
                           allow_private=True)
    assert rows["items"][0]["subject"] == "求助"
    with pytest.raises(ApprovalRequiredError):
        apps.create_item("zendesk", url, "agent@example.com", "tok",
                         title="新工单", body="内容", allow_private=True)
    aid = _approved_id(tmp_path, monkeypatch, "zendesk.create_ticket")
    created = apps.create_item(
        "zendesk", url, "agent@example.com", "tok", title="新工单",
        body="内容", approval_id=aid, allow_private=True)
    assert created["item"]["id"] == 6
    with pytest.raises(ApprovalRequiredError):
        apps.create_item(
            "zendesk", url, "agent@example.com", "tok",
            title="新工单", body="内容", approval_id=aid,
            allow_private=True)
