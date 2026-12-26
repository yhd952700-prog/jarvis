"""Archive sweep: inbox triage archive is terminal for send.

Archiving must not resurrect/erase terminal state: a sent reply stays
sent (409), and archiving an awaiting-approval reply voids its send
approval so the archived item can never be sent afterwards.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_INBOX_EXTERNAL_FILE",
                       str(tmp_path / "inbox_external.json"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_CALENDAR_DB", str(tmp_path / "calendar.db"))
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    from src.company_space import _reset_company_space_store
    _reset_company_space_store()
    yield tmp_path
    _reset_company_space_store()


def _client(monkeypatch):
    from src.gateway import inbox_store
    import src.gateway.inbox_triage as triage_api
    from src.gateway.ai_management import GoalViewer

    assert inbox_store.persist_external_message({
        "id": "gmail:1", "channel": "email", "source": "gmail",
        "kind": "email", "title": "RFQ: quotation request 500 pcs",
        "sender": "Buyer <buyer@acme.com>",
        "text": "Please send best price and MOQ for 500 pcs.",
        "created_at": "2026-12-21T01:00:00+00:00",
        "owner_account_id": "alice"})
    sent = []

    class FakeGmail:
        def __init__(self, space_id=None):
            self.space_id = space_id

        def send_message(self, to, subject, body):
            sent.append((to, subject, body))
            return {"id": "sent-1"}

    monkeypatch.setattr(triage_api, "_gmail_client",
                        lambda space_id=None: FakeGmail(space_id))
    viewer = GoalViewer(principal="alice", subtree=("alice",))
    app = FastAPI()
    app.include_router(triage_api.build_router(lambda: viewer))
    return TestClient(app, raise_server_exceptions=False), sent


def _approved(client):
    from src.workflow.store import get_workflow_store

    client.post("/v1/inbox/triage/run", json={})
    req = client.post("/v1/inbox/triage/gmail:1/request-send", json={})
    assert req.status_code == 200, req.text
    approval_id = req.json()["approval_id"]
    get_workflow_store().decide_approval(
        approval_id, decision="approved", decided_by="alice")
    return approval_id


def test_archive_voids_send_approval(env, monkeypatch):
    client, sent = _client(monkeypatch)
    approval_id = _approved(client)
    archived = client.post("/v1/inbox/triage/gmail:1/archive", json={})
    assert archived.status_code == 200, archived.text
    assert archived.json()["item"]["status"] == "archived"
    resp = client.post("/v1/inbox/triage/gmail:1/send",
                       json={"approval_id": approval_id})
    assert resp.status_code in (403, 409), resp.text
    assert sent == []


def test_archive_sent_is_closed(env, monkeypatch):
    client, sent = _client(monkeypatch)
    approval_id = _approved(client)
    resp = client.post("/v1/inbox/triage/gmail:1/send",
                       json={"approval_id": approval_id})
    assert resp.status_code == 200, resp.text
    assert len(sent) == 1
    archived = client.post("/v1/inbox/triage/gmail:1/archive", json={})
    assert archived.status_code == 409, archived.text
    listed = client.get("/v1/inbox/triage?status=sent").json()
    assert [i["id"] for i in listed["items"]] == ["gmail:1"]
