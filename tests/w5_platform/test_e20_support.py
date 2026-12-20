"""E20 支持骨架：反馈→工单→查询→关闭 + 非法状态 409。"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.support import tickets as store


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv(store.TICKETS_ENV, str(tmp_path / "tickets.json"))
    from src.gateway.account_context import (
        AccountContext,
        _standalone_node,
        require_account_principal,
        require_write_account_principal,
    )
    from src.gateway.support_api import router

    app = FastAPI()
    app.include_router(router)
    # backend-five22：工单面带账号上下文（reporter 归属门）；
    # 本测以零账号 standalone root 视角跑既有生命周期口径。
    ctx = AccountContext(principal="jarvis",
                         node=_standalone_node("jarvis"),
                         subtree=("jarvis",), standalone=True)
    app.dependency_overrides[require_account_principal] = lambda: ctx
    app.dependency_overrides[require_write_account_principal] = lambda: ctx
    return TestClient(app)


def test_feedback_to_closed_lifecycle(client):
    created = client.post(
        "/v1/support/feedback", json={"subject": "按钮点不动", "body": "详情"}
    )
    assert created.status_code == 201
    ticket = created.json()["ticket"]
    assert ticket["status"] == "open"
    listed = client.get("/v1/support/tickets").json()
    assert listed["count"] == 1
    assert client.get(f"/v1/support/tickets/{ticket['id']}").json()["ticket"]["id"] == ticket["id"]
    moved = client.patch(
        f"/v1/support/tickets/{ticket['id']}/status", json={"status": "in_progress"}
    )
    assert moved.json()["ticket"]["status"] == "in_progress"
    closed = client.post(f"/v1/support/tickets/{ticket['id']}/close")
    assert closed.json()["ticket"]["status"] == "closed"
    assert closed.json()["ticket"]["closed_at"]
    assert client.get("/v1/support/tickets", params={"status": "closed"}).json()["count"] == 1


def test_illegal_transitions_and_missing(client):
    ticket = client.post("/v1/support/tickets", json={"subject": "x"}).json()["ticket"]
    client.post(f"/v1/support/tickets/{ticket['id']}/close")
    # 关闭后重开 / 再关 / 未知状态：一律 409
    for status in ("open", "in_progress", "closed", "bogus"):
        resp = client.patch(
            f"/v1/support/tickets/{ticket['id']}/status", json={"status": status}
        )
        assert resp.status_code == 409, status
    assert client.get("/v1/support/tickets/nope").status_code == 404
    assert client.post("/v1/support/tickets/nope/close").status_code == 404
    assert client.get("/v1/support/tickets", params={"status": "bogus"}).status_code == 422
    assert client.post("/v1/support/feedback", json={"subject": ""}).status_code == 422


def test_store_persists_across_reload(tmp_path, monkeypatch):
    monkeypatch.setenv(store.TICKETS_ENV, str(tmp_path / "tickets.json"))
    ticket = store.create_ticket(subject="持久化", body="b")
    assert store.get_ticket(ticket["id"])["subject"] == "持久化"
    with pytest.raises(store.InvalidTicketTransition):
        store.transition_ticket(ticket["id"], "open")
