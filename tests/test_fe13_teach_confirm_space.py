"""fe13/teach-retry: Teach draft confirm Space ownership.

The /v1/teach draft chain already existed backend-side with no UI;
this batch wires the review UI and lets confirm carry the current
Space, validated exactly like POST /v1/routines (member-only,
neutral 404, never silently global). Recording capture itself is
the desktop EXEC hook (real-machine input hook not landed) and is
not faked in the UI.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.gateway.ai_management import GoalViewer
from src.gateway.teach import build_router as build_teach_router
from src.tasks.routines import RoutineStore
from src.tasks.teach import ReplayEventSource, TeachService, TeachStore

ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=True)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    store = CompanySpaceStore(db)
    comp_a = store.create_company("甲空间", "alice")
    comp_b = store.create_company("乙空间", "bob")
    routine_store = RoutineStore(db_path=str(tmp_path / "routines.db"))
    svc = TeachService(
        store=TeachStore(db_path=str(tmp_path / "teach.db")),
        routine_store=routine_store,
    )
    app = FastAPI()
    app.include_router(build_teach_router(
        viewer_dependency=lambda: ALICE, service=svc))
    yield {"a": comp_a, "b": comp_b, "svc": svc,
           "routines": routine_store, "client": TestClient(app)}
    svc.store.close()
    routine_store.close()
    _reset_company_space_store()


def _draft(env, name="导出订单"):
    session = env["svc"].start_recording(
        owner_account_id="alice", name=name,
        source=ReplayEventSource([
            {"kind": "browser_navigate",
             "params": {"url": "https://example.com/orders"}, "ts": 1.0},
            {"kind": "mouse_click",
             "params": {"x": 10, "y": 20, "label": "导出"}, "ts": 2.0},
        ]))
    return env["svc"].stop_recording(session["session_id"])["draft"]


def test_confirm_with_own_space_sets_routine_space(env):
    draft = _draft(env)
    resp = env["client"].post(
        f"/v1/teach/drafts/{draft['draft_id']}/confirm",
        json={"space_id": env["a"]["space_id"]})
    assert resp.status_code == 200, resp.text
    routine = resp.json()["routine"]
    assert routine["space_id"] == env["a"]["space_id"]
    assert routine["first_run_pending"] is True
    assert routine["source"] == "teach"


def test_confirm_cross_space_neutral_404_draft_kept(env):
    draft = _draft(env)
    resp = env["client"].post(
        f"/v1/teach/drafts/{draft['draft_id']}/confirm",
        json={"space_id": env["b"]["space_id"]})
    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "company_or_space_not_found"
    # Draft untouched, no routine created, never silently global.
    assert env["svc"].get_draft(draft["draft_id"])["status"] == "draft"
    assert env["routines"].list_routines() == []


def test_confirm_bogus_space_404_and_no_space_stays_global(env):
    draft = _draft(env)
    resp = env["client"].post(
        f"/v1/teach/drafts/{draft['draft_id']}/confirm",
        json={"space_id": "sp-nope"})
    assert resp.status_code == 404
    resp = env["client"].post(
        f"/v1/teach/drafts/{draft['draft_id']}/confirm", json={})
    assert resp.status_code == 200, resp.text
    assert resp.json()["routine"]["space_id"] is None
