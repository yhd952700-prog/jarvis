"""Task-check guards (2026-12-27): tasks_api residual shapes fail closed."""
from __future__ import annotations

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from src.gateway import tasks_api
from src.gateway.ai_management import GoalViewer
from src.gateway.tasks_api import (
    BatchTasksRequest,
    CreateSubtaskRequest,
    TaskMigrationRollbackRequest,
    UpdateSubtaskRequest,
    _emit_task_lifecycle,
    _http_from_goal,
    _owners_for,
    _require_visible,
    _settle_retry_claim,
)

SECRET = "SECRET-VALUE"


def test_emit_container_shapes_do_not_ride(monkeypatch):
    seen = []
    import src.gateway.a2b as a2b
    monkeypatch.setattr(a2b, "emit_task_event",
                        lambda *a, **k: seen.append((a, k)))
    _emit_task_lifecycle({"api_key": SECRET}, {"x": 1},
                         title={"t": SECRET},
                         assignee={"type": "employee",
                                   "id": {"api_key": SECRET}})
    assert seen == [] or SECRET not in repr(seen)
    # real shapes still emit
    _emit_task_lifecycle("task-1", "running", title="hello")
    assert seen and seen[-1][0][0] == "task-1"
    assert seen[-1][1]["title"] == "hello"


def test_http_from_goal_garbage_fails_closed():
    class Bad(Exception):
        status_code = {"api_key": SECRET}
        code = {"api_key": SECRET}
        detail = {"api_key": SECRET}
    exc = _http_from_goal(Bad())
    assert exc.status_code == 500
    assert SECRET not in repr(exc.detail)

    class Wild(Exception):
        status_code = 99999
        code = "x"
        detail = "y"
    assert _http_from_goal(Wild()).status_code == 500

    class Good(Exception):
        status_code = 409
        code = "conflict_x"
        detail = "already running"
    good = _http_from_goal(Good())
    assert good.status_code == 409
    assert good.detail == {"code": "conflict_x",
                           "message": "already running"}


def test_settle_retry_claim_garbage_no_crash():
    _settle_retry_claim("notdict", "run-1", "ok", "")  # type: ignore[arg-type]
    _settle_retry_claim(None, {"api_key": SECRET}, {"x": 1}, {"y": 2})  # type: ignore[arg-type]
    _settle_retry_claim({"space_id": {"api_key": SECRET}}, "", "ok", "")


def test_owners_bare_string_and_containers():
    viewer = GoalViewer(principal="me", subtree="abc")  # type: ignore[arg-type]
    assert _owners_for(viewer) == ["abc", "me"]
    viewer2 = GoalViewer(principal={"api_key": SECRET},  # type: ignore[arg-type]
                         subtree=[{"x": 1}, "bob", "bob"])
    owners = _owners_for(viewer2)
    assert owners == ["bob"]
    assert SECRET not in repr(owners)


def test_require_visible_container_id_no_echo():
    class Ledger:
        def get_task(self, task_id):
            return None
    with pytest.raises(HTTPException) as caught:
        _require_visible(Ledger(), None, {"api_key": SECRET})  # type: ignore[arg-type]
    assert caught.value.status_code == 404
    assert SECRET not in repr(caught.value.detail)


def test_request_field_bounds():
    with pytest.raises(ValidationError):
        BatchTasksRequest(task_ids=["a"], action="assign",
                          assignee_id="x" * 129)
    with pytest.raises(ValidationError):
        BatchTasksRequest(task_ids=["a"], action="assign",
                          assignee_name="x" * 129)
    with pytest.raises(ValidationError):
        TaskMigrationRollbackRequest(migration_id="x" * 257)
    with pytest.raises(ValidationError):
        CreateSubtaskRequest(name="n", status="x" * 65)
    with pytest.raises(ValidationError):
        UpdateSubtaskRequest(status="x" * 65)
    # in-bounds still accepted
    assert BatchTasksRequest(task_ids=["a"], action="assign",
                             assignee_id="u1").assignee_id == "u1"
    assert tasks_api.CreateSubtaskRequest(name="n").status == "pending"
