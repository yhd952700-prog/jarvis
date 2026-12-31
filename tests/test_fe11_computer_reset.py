"""Eleventh batch B: computer reset = composition of existing
close/restart contracts (no new backend route).

The workbench reset button runs, in order: terminal close (when a
terminal session is active), browser close, desktop session close,
then reopen a fresh desktop session in the SAME Space. This test
proves that sequence at the gateway face with fake backends, and
the Space gate negatives: reopening into a Space whose desktop
switch is off (or with no Space at all) is refused fail-closed,
so a reset can never smuggle a session across Spaces.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai.desktop_control.service import DesktopSessionService
from src.computer.backends.fake import FakeComputerBackend
from src.gateway.desktop_control import build_router as build_dc_router
from src.workflow.store import WorkflowStore

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}}}


@pytest.fixture()
def client(tmp_path):
    from src.computer.lease import ComputerLeaseRegistry

    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled("space-test", True,
                                       company_id="co-test")
    svc = DesktopSessionService(
        whitelist_check=lambda bot, tool: bot == "brief-bot",
        workflow_store=WorkflowStore(str(tmp_path / "wf.db")),
        backend_factory=lambda: (FakeComputerBackend(),
                                 FakeComputerBackend(pages=PAGES)),
        lock_root=tmp_path,
        computer_registry=registry,
    )
    from src.gateway.ai_management import GoalViewer
    owner = GoalViewer(principal="root", subtree=("root",), is_root=True)
    app = FastAPI()
    app.include_router(build_dc_router(
        viewer_dependency=lambda: owner, service=svc))
    return TestClient(app)


def _open(c, space_id="space-test"):
    return c.post("/v1/desktop-control/sessions",
                  json={"bot_key": "brief-bot", "space_id": space_id,
                        "company_id": "co-test"})


def test_reset_sequence_close_then_reopen_same_space(client):
    c = client
    r = _open(c)
    assert r.status_code == 201, r.text
    sid_old = r.json()["session"]["session_id"]
    # Browser close is idempotent when no browser session exists.
    rb = c.post("/v1/desktop-control/bots/brief-bot/browser/close")
    assert rb.status_code == 200 and rb.json()["closed"] is False
    # Desktop close releases lease + locks.
    rc = c.post(f"/v1/desktop-control/sessions/{sid_old}/close")
    assert rc.status_code == 200
    assert rc.json()["session"]["status"] == "closed"
    # Reopen in the same Space: fresh session, different id.
    r2 = _open(c)
    assert r2.status_code == 201, r2.text
    sid_new = r2.json()["session"]["session_id"]
    assert sid_new != sid_old
    assert r2.json()["session"]["space_id"] == "space-test"
    assert r2.json()["session"]["status"] == "active"


def test_reset_reopen_cross_space_or_no_space_refused(client):
    c = client
    sid = _open(c).json()["session"]["session_id"]
    assert c.post(
        f"/v1/desktop-control/sessions/{sid}/close").status_code == 200
    # Space whose desktop switch was never opened: fail-closed 403.
    r_other = _open(c, space_id="space-other")
    assert r_other.status_code == 403, r_other.text
    # No Space at all (the pre-fe11 adapter shape): also refused.
    r_none = c.post("/v1/desktop-control/sessions",
                    json={"bot_key": "brief-bot"})
    assert r_none.status_code == 403, r_none.text
    # Same Space still reopens after the refused attempts.
    assert _open(c).status_code == 201
