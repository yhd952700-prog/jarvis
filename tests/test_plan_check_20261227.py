"""Plan-check guards (2026-12-27).

Registration: docs/PLAN-CHECK-20261227.md
Scope: gateway plans residual faces (request text, dispatch
stamp, blocked emit, stored-row view/amend/complete, linked
approval error, audit trail). Planner-check step/contract
faces are not redone.
"""
import json
import sqlite3

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

import src.workflow.engine as engine_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.plans import (
    PlanCreateRequest, PlanDecisionRequest, StepStatusRequest,
    _emit_step_blocked, _stamp_dispatch_bot, build_router)
from src.workflow.engine import WorkflowRuntime

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)
SECRET = "SECRET123"


@pytest.fixture()
def env(monkeypatch, tmp_path):
    db = tmp_path / "workflow_plan.db"
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(db))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    store = store_module.get_workflow_store()
    engine_module._runtime = WorkflowRuntime(store=store, bridge=None)
    app = FastAPI()
    app.include_router(build_router(lambda: ROOT))
    client = TestClient(app, raise_server_exceptions=False)
    created = client.post("/v1/plans", json={
        "title": "t", "goal": "g",
        "steps": [{"title": "s", "what": "w",
                   "assignee": "captain", "risk": "low"}]})
    assert created.status_code == 201, created.text
    yield client, str(db), created.json()["plan"]["plan_id"]
    engine_module.reset_workflow_runtime()
    store_module.reset_workflow_stores()


def _sql(db, query, args=()):
    con = sqlite3.connect(db)
    con.execute(query, args)
    con.commit()
    con.close()


def test_request_text_judged():
    step = [{"title": "s"}]
    with pytest.raises(ValidationError):
        PlanCreateRequest(title="a\nb", goal="g", steps=step)
    with pytest.raises(ValidationError):
        PlanCreateRequest(title="t", goal="g", steps=step,
                          bot_id="a\nb")
    with pytest.raises(ValidationError):
        PlanDecisionRequest(comment="x\x00y")
    with pytest.raises(ValidationError):
        StepStatusRequest(status="done\nx")
    # Goal / comment bodies may span lines.
    req = PlanCreateRequest(title=" t ", goal="g1\ng2", steps=step)
    assert (req.title, req.goal) == ("t", "g1\ng2")
    assert PlanDecisionRequest(comment="a\nb").comment == "a\nb"


def test_stamp_never_echoes_garbage_bot_ref():
    for bad in ({"api_key": SECRET}, ["x"], "x" * 5000,
                "a\n" + SECRET, 123, True):
        with pytest.raises(HTTPException) as caught:
            _stamp_dispatch_bot([], bad, "root")
        assert caught.value.status_code == 422
        assert SECRET not in str(caught.value.detail)
        assert len(str(caught.value.detail)) < 300
    # Blank still means unassigned; unknown judged name 422s.
    assert _stamp_dispatch_bot([], "  ", "root") == []
    with pytest.raises(HTTPException) as caught:
        _stamp_dispatch_bot([], "no-such-bot", "root")
    assert caught.value.detail["code"] == "unknown_bot"


def test_emit_garbage_never_rides_or_crashes(monkeypatch):
    import src.avatar_state_adapters as adapters
    seen = []
    monkeypatch.setattr(
        adapters, "notify_dependency_blocked",
        lambda bot_id, **kw: seen.append((bot_id, kw)))
    _emit_step_blocked(
        {"title": {"api_key": SECRET}, "plan_id": "p1"},
        {"bot_id": {"api_key": SECRET}, "note": [SECRET],
         "n": "x", "title": ["t"]})
    _emit_step_blocked(
        {"title": "T\n" + SECRET, "plan_id": ["p"]},
        {"bot_id": "bot-1", "note": "n\n" + SECRET,
         "n": {"x": 1}, "title": "s"})
    assert seen == []
    _emit_step_blocked(
        {"title": {"api_key": SECRET}, "plan_id": "p1"},
        {"bot_id": "bot-1", "note": {"api_key": SECRET},
         "n": 1, "title": ["t"]})
    assert SECRET not in str(seen)
    seen.clear()
    _emit_step_blocked(
        {"title": "Plan", "plan_id": "p1"},
        {"bot_id": "bot-1", "note": "waiting", "n": 2,
         "title": "Step"})
    assert seen and seen[0][0] == "bot-1"
    assert SECRET not in str(seen)


def test_tampered_row_view_and_amend(env):
    client, db, pid = env
    _sql(db, "UPDATE workflow_plans SET version='x" + SECRET + "',"
             " title=?, status='approved' WHERE plan_id=?",
         ("T\n" + SECRET, pid))
    got = client.get(f"/v1/plans/{pid}")
    assert got.status_code == 200, got.text
    plan = got.json()["plan"]
    assert SECRET not in got.text
    assert plan["version"] == 1
    amended = client.post(f"/v1/plans/{pid}/amend",
                          json={"title": "new"})
    assert amended.status_code == 200, amended.text
    assert amended.json()["plan"]["version"] == 2


def test_tampered_approval_expires_view(env):
    client, db, pid = env
    submitted = client.post(f"/v1/plans/{pid}/submit")
    assert submitted.status_code == 200, submitted.text
    aid = submitted.json()["plan"]["approval_id"]
    _sql(db, "UPDATE workflow_approvals SET expires_at='x" + SECRET
         + "', comment=? WHERE approval_id=?",
         ("c\x00" + SECRET, aid))
    got = client.get(f"/v1/plans/{pid}")
    assert got.status_code == 200, got.text
    assert SECRET not in got.text
    approval = got.json()["plan"]["approval"]
    assert approval["remaining_seconds"] is None


def test_complete_empty_steps_not_fake_success(env):
    client, db, pid = env
    _sql(db, "UPDATE workflow_plans SET status='running',"
             " steps_json='[]' WHERE plan_id=?", (pid,))
    done = client.post(f"/v1/plans/{pid}/complete")
    assert done.status_code == 409, done.text
    _sql(db, "UPDATE workflow_plans SET steps_json=? WHERE plan_id=?",
         (json.dumps([{"n": 1, "title": "s", "status": "done",
                       "reversible": "false"}]), pid))
    cancelled = client.post(f"/v1/plans/{pid}/cancel",
                            json={"reason": "stop"})
    assert cancelled.status_code == 200, cancelled.text
    report = cancelled.json()["stop_report"]
    assert report["rollbackable"] == []
    assert len(report["not_rollbackable"]) == 1
