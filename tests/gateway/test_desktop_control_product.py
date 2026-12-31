"""S3-4 EXEC: desktop-control gateway face + chat-tool registration.

Gateway tests run the real router over a DesktopSessionService backed
by fake backends + a real WorkflowStore in tmp; approvals are decided
through the existing /v1/approvals router (WorkflowRuntime), proving
the pending item lands in the existing approval face with no new UI.
Chat-tool tests prove the C-grade/default-off registration.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.computer.backends.fake import FakeComputerBackend
from src.ai.desktop_control.service import DesktopSessionService
from src.gateway.desktop_control import build_router as build_dc_router
from src.gateway.approvals import build_router as build_approvals_router
from src.workflow.store import WorkflowStore, reset_workflow_stores
from src.workflow.engine import reset_workflow_runtime

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}}}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    store = WorkflowStore(str(tmp_path / "wf.db"))
    # Point the canonical singletons (used by the approvals router) at
    # this test store/runtime so both faces share one approval ledger.
    from src.workflow.engine import WorkflowRuntime
    runtime = WorkflowRuntime(store=store)
    import src.gateway.approvals as approvals_module
    monkeypatch.setattr(approvals_module, 'get_workflow_store', lambda *a, **k: store)
    monkeypatch.setattr(approvals_module, 'get_workflow_runtime', lambda *a, **k: runtime)
    from src.computer.lease import ComputerLeaseRegistry

    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled("space-test", True,
                                       company_id="co-test")
    svc = DesktopSessionService(
        whitelist_check=lambda bot, tool: bot == "brief-bot",
        workflow_store=store,
        backend_factory=lambda: (FakeComputerBackend(), FakeComputerBackend(pages=PAGES)),
        lock_root=tmp_path,
        computer_registry=registry,
    )
    from src.gateway.ai_management import GoalViewer
    owner_viewer = GoalViewer(principal='root', subtree=('root',), is_root=True)
    app = FastAPI()
    app.include_router(build_dc_router(viewer_dependency=lambda: owner_viewer, service=svc))
    app.include_router(build_approvals_router(viewer_dependency=lambda: owner_viewer))
    yield TestClient(app), svc
    reset_workflow_runtime()
    reset_workflow_stores()


def test_gateway_session_flow_and_lock_conflict(client):
    c, _svc = client
    r = c.post("/v1/desktop-control/sessions", json={"bot_key": "brief-bot", "space_id": "space-test",
                       "company_id": "co-test"})
    assert r.status_code == 201, r.text
    sid = r.json()["session"]["session_id"]
    # whitelist: ungranted bot -> 403
    r2 = c.post("/v1/desktop-control/sessions", json={"bot_key": "stranger"})
    assert r2.status_code == 403
    # serial: second session while first holds the lease -> 403
    # bot_already_leased (one Bot, one live computer lease)
    r3 = c.post("/v1/desktop-control/sessions", json={"bot_key": "brief-bot", "space_id": "space-test",
                       "company_id": "co-test"})
    assert r3.status_code == 403
    assert r3.json()["detail"]["code"] == "bot_already_leased"
    # plain action executes
    ra = c.post(f"/v1/desktop-control/sessions/{sid}/actions",
                json={"kind": "mouse_move", "params": {"x": 7, "y": 8}})
    assert ra.status_code == 200 and ra.json()["status"] == "executed"
    # pause -> 409 on action; explicit resume restores
    assert c.post(f"/v1/desktop-control/sessions/{sid}/pause", json={}).status_code == 200
    rp = c.post(f"/v1/desktop-control/sessions/{sid}/actions",
                json={"kind": "mouse_move", "params": {"x": 1, "y": 1}})
    assert rp.status_code == 409
    assert c.post(f"/v1/desktop-control/sessions/{sid}/resume").status_code == 200
    # audit queryable
    audit = c.get(f"/v1/desktop-control/sessions/{sid}/audit").json()["audit"]
    assert any(a["kind"] == "mouse_move" and a["ok"] for a in audit)
    # close releases: new session can start
    assert c.post(f"/v1/desktop-control/sessions/{sid}/close").status_code == 200
    assert c.post("/v1/desktop-control/sessions",
                  json={"bot_key": "brief-bot", "space_id": "space-test",
                       "company_id": "co-test"}).status_code == 201


def test_gateway_approval_lands_in_existing_approvals_face(client):
    c, _svc = client
    sid = c.post("/v1/desktop-control/sessions",
                 json={"bot_key": "brief-bot", "space_id": "space-test",
                       "company_id": "co-test"}).json()["session"]["session_id"]
    shot = c.post(f"/v1/desktop-control/sessions/{sid}/actions",
                  json={"kind": "screenshot", "params": {}})
    detail = shot.json()["result"]["detail"]
    click = {"x": 2, "y": 3, "expected_observation": {
        "epoch": detail["observation_epoch"], "sha256": detail["sha256"]}}
    out = c.post(f"/v1/desktop-control/sessions/{sid}/actions",
                 json={"kind": "mouse_click", "params": click})
    assert out.status_code == 200 and out.json()["status"] == "pending_approval"
    approval_id = out.json()["approval_id"]
    # The pending item is visible in the EXISTING approvals face.
    listing = c.get("/v1/approvals", params={"status": "pending"}).json()
    assert any(a["approval_id"] == approval_id for a in listing["approvals"])
    # Decide there (canonical WorkflowRuntime.apply_approval_decision path).
    decided = c.post(f"/v1/approvals/{approval_id}/approve", json={})
    assert decided.status_code == 200, decided.text
    # Now the action executes exactly once via the desktop face.
    done = c.post(f"/v1/desktop-control/sessions/{sid}/actions",
                  json={"kind": "mouse_click", "params": click,
                        "approval_id": approval_id})
    assert done.status_code == 200 and done.json()["status"] == "executed"
    again = c.post(f"/v1/desktop-control/sessions/{sid}/actions",
                   json={"kind": "mouse_click", "params": click,
                         "approval_id": approval_id})
    assert again.status_code == 403  # consumed: fail-closed


def test_gateway_unknown_session_404(client):
    c, _svc = client
    assert c.get("/v1/desktop-control/sessions/nope").status_code == 404


def test_chat_tools_registered_c_grade_default_off():
    from src.gateway.chat_tool_settings import grade_for, is_chat_tool_enabled

    for tid in ("jarvis.desktop_control.status", "jarvis.desktop_control.control"):
        grade = grade_for(tid)
        assert grade["grade"] == "C" and grade["default_enabled"] is False
        assert grade["confirm"] == "formal"
        assert is_chat_tool_enabled(tid) is False

    from src.ai.tools.kernel_tools import make_tools

    all_tools = make_tools("owner", include_disabled=True)
    names = {t.name for t in all_tools}
    assert {"desktop_control_status", "control_desktop"} <= names
    # Registration gate: default-off tools do not reach the live chat set.
    live = make_tools("owner")
    assert "control_desktop" not in {t.name for t in live}
