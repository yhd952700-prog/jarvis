"""fe14/buttons: routine share export / import-share Space ownership.

Backend share/import existed with zero frontend entry; this batch
wires it (work page routines) and lets import carry the current
Space, validated exactly like POST /v1/routines (member-only,
neutral 404, never silently global). Share export carries no
secrets/owner/space.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.tasks.routines as routines_module
from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.gateway.ai_management import GoalViewer
from src.gateway.routines import build_router as build_routines_router

ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=True)
BOB = GoalViewer(principal="bob", subtree=("bob",), is_root=True)
SHARE = {"kind": "jarvis.routine.share.v1", "name": "分享例程",
         "trigger_type": "schedule", "schedule": "0 8 * * *",
         "timezone": "America/Tijuana", "action_kind": "chat_message",
         "action_text": "汇报进度", "agent_bot": "", "e6": {}}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ROUTINES_DB", str(tmp_path / "routines.db"))
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    routines_module.reset_routine_store()
    store = CompanySpaceStore(db)
    comp_a = store.create_company("甲空间", "alice")
    comp_b = store.create_company("乙空间", "bob")
    yield {"a": comp_a, "b": comp_b}
    routines_module.reset_routine_store()
    _reset_company_space_store()


def _client(viewer):
    app = FastAPI()
    app.include_router(build_routines_router(lambda: viewer))
    return TestClient(app)


def test_import_share_into_own_space(env):
    alice = _client(ALICE)
    resp = alice.post("/v1/routines/import-share",
                      json={"share": SHARE, "space_id": env["a"]["space_id"]})
    assert resp.status_code == 201, resp.text
    assert resp.json()["routine"]["space_id"] == env["a"]["space_id"]


def test_import_share_cross_space_neutral_404_nothing_created(env):
    alice = _client(ALICE)
    resp = alice.post("/v1/routines/import-share",
                      json={"share": SHARE, "space_id": env["b"]["space_id"]})
    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "company_or_space_not_found"
    resp = alice.post("/v1/routines/import-share",
                      json={"share": SHARE, "space_id": "sp-nope"})
    assert resp.status_code == 404
    assert alice.get("/v1/routines").json()["routines"] == []


def test_share_export_no_secrets_and_other_owner_404(env):
    alice, bob = _client(ALICE), _client(BOB)
    created = alice.post("/v1/routines", json={
        "name": "甲例程", "trigger_type": "schedule",
        "schedule_text": "每天早上8点", "timezone": "America/Tijuana",
        "action_kind": "chat_message", "action_text": "汇报进度",
        "space_id": env["a"]["space_id"]})
    assert created.status_code == 201, created.text
    rid = created.json()["routine"]["routine_id"]
    resp = alice.get(f"/v1/routines/{rid}/share")
    assert resp.status_code == 200, resp.text
    share = resp.json()["share"]
    assert share["name"] == "甲例程"
    for leaked in ("owner_account_id", "space_id", "webhook_secret",
                   "routine_id"):
        assert leaked not in share
    assert bob.get(f"/v1/routines/{rid}/share").status_code == 404
