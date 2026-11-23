"""S3-A3 UI backend additions: chat-nav open_view + governance claims list.

Both are additive only: open_view is a new Owner-only router; the
claims endpoint is a new read-only GET on the governance router.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai.governance_control import GovernanceControl
from src.gateway.chat_nav import resolve_open_view


def _viewer(root: bool):
    from src.gateway.ai_management import GoalViewer

    return (
        GoalViewer(principal="root", subtree=("root",), is_root=True)
        if root
        else GoalViewer(principal="bob", subtree=("bob",))
    )


def _chat_client(root: bool):
    from src.gateway.chat_nav import build_router

    viewer = _viewer(root)
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    "text,page",
    [
        ("打开操作台", "ops"),
        ("帮我打开连接中心", "connections"),
        ("打开治理面", "governance"),
        ("open governance", "governance"),
    ],
)
def test_resolve_open_view(text, page):
    found = resolve_open_view(text)
    assert found is not None
    assert found["page_id"] == page
    assert found["hash"] == f"#/p/{page}"


def test_resolve_requires_open_intent():
    assert resolve_open_view("操作台今天怎么样") is None
    assert resolve_open_view("随便聊聊") is None
    assert resolve_open_view("") is None


def test_open_view_endpoint_owner_only():
    ok = _chat_client(True).post("/v1/chat-nav/open-view", json={"text": "打开操作台"})
    assert ok.status_code == 200
    assert ok.json()["page_id"] == "ops"
    denied = _chat_client(False).post("/v1/chat-nav/open-view", json={"text": "打开操作台"})
    assert denied.status_code == 403
    miss = _chat_client(True).post("/v1/chat-nav/open-view", json={"text": "今天天气如何"})
    assert miss.status_code == 404


def test_governance_claims_list(tmp_path):
    control = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    control.claim("item-1", "bot-a")
    from src.gateway.governance_control import build_router

    viewer = _viewer(True)
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer, control=control))
    client = TestClient(app, raise_server_exceptions=False)
    body = client.get("/v1/governance/claims").json()
    assert body["count"] == 1
    assert body["claims"][0] == {
        "item_id": "item-1", "bot_key": "bot-a", "at": body["claims"][0]["at"],
    }
    viewer2 = _viewer(False)
    app2 = FastAPI()
    app2.include_router(build_router(viewer_dependency=lambda: viewer2, control=control))
    assert TestClient(app2, raise_server_exceptions=False).get(
        "/v1/governance/claims").status_code == 403
