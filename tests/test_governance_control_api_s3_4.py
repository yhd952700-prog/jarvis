"""S3-4 GOV 机主面测试:/v1/governance 端点(暂停/急停/工具白名单)。

Owner-only 在端点内校验(_is_root),非 Owner 一律 403;恢复与解除
急停在服务层同样 Owner-only(HTTP 层已拦,双保险)。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai.governance_control import GovernanceControl


@pytest.fixture()
def control(tmp_path):
    return GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)


def _client(control, root: bool):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.governance_control import build_router

    viewer = (
        GoalViewer(principal="root", subtree=("root",), is_root=True)
        if root
        else GoalViewer(principal="bob", subtree=("bob",))
    )
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer, control=control))
    return TestClient(app, raise_server_exceptions=False)


def test_status_pause_resume_flow(control):
    client = _client(control, root=True)
    assert client.get("/v1/governance/control/status").json()["paused_all"] is False
    paused = client.post("/v1/governance/control/pause", json={"reason": "外出"})
    assert paused.status_code == 200
    assert paused.json()["paused_all"] is True
    resumed = client.post("/v1/governance/control/resume", json={})
    assert resumed.status_code == 200
    assert resumed.json()["paused_all"] is False


def test_emergency_stop_and_clear_flow(control):
    client = _client(control, root=True)
    stopped = client.post("/v1/governance/control/emergency-stop", json={"reason": "异常"})
    assert stopped.status_code == 200
    body = stopped.json()
    assert body["emergency_stopped"] is True
    assert body["estop"]["stop_kind"] == "human_sovereign"
    assert client.get("/v1/governance/control/status").json()["emergency_stopped"] is True
    cleared = client.post("/v1/governance/control/emergency-stop/clear")
    assert cleared.status_code == 200
    assert cleared.json()["emergency_stopped"] is False


def test_non_owner_forbidden_everywhere(control):
    client = _client(control, root=False)
    assert client.get("/v1/governance/control/status").status_code == 403
    assert client.post("/v1/governance/control/pause", json={}).status_code == 403
    assert client.post("/v1/governance/control/resume", json={}).status_code == 403
    assert client.post("/v1/governance/control/emergency-stop", json={}).status_code == 403
    assert client.post("/v1/governance/control/emergency-stop/clear").status_code == 403
    assert client.get("/v1/governance/tool-whitelist/bot-a").status_code == 403
    assert client.post(
        "/v1/governance/tool-whitelist/grant",
        json={"bot_key": "bot-a", "tool_name": "send_email"}).status_code == 403


def test_tool_whitelist_endpoints(control):
    client = _client(control, root=True)
    check = client.get("/v1/governance/tool-whitelist/check",
                       params={"bot_key": "bot-a", "tool_name": "send_email"})
    assert check.json()["allowed"] is False
    granted = client.post("/v1/governance/tool-whitelist/grant",
                          json={"bot_key": "bot-a", "tool_name": "send_email"})
    assert granted.status_code == 200
    assert "send_email" in granted.json()["tools"]
    check2 = client.get("/v1/governance/tool-whitelist/check",
                        params={"bot_key": "bot-a", "tool_name": "send_email"})
    assert check2.json()["allowed"] is True
    listing = client.get("/v1/governance/tool-whitelist/bot-a")
    assert listing.json()["explicit"] is True
    revoked = client.post("/v1/governance/tool-whitelist/revoke",
                          json={"bot_key": "bot-a", "tool_name": "send_email"})
    assert revoked.status_code == 200
    assert "send_email" not in revoked.json()["tools"]
