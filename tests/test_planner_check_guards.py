"""Planner-check guards (2026-12-26).

Registration: docs/PLANNER-CHECK-20261226.md
Scope: gateway plan steps + planner contract adapter
(validator-check structured-output not redone).
"""
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from src.ai.planner_contract import (
    ExecutableAwareDecomposer, PlannerContractError)
from src.gateway.plans import (
    PlanAmendRequest, PlanCreateRequest, _validate_steps)


def _step(**extra):
    base = {"title": "调研", "what": "查资料",
            "assignee": "captain", "risk": "low"}
    base.update(extra)
    return base


def test_step_text_never_repr_containers():
    for over in ({"title": ["evil"]}, {"what": {"x": 1}},
                 {"assignee": ["captain"]}, {"risk": ["low"]},
                 {"bot_id": 123}, {"tool": True},
                 {"expected_impact": 9}, {"rollback_note": ["r"]},
                 {"title": "a\nb"}, {"title": "x" * 5000},
                 {"what": "x" * 20000}):
        with pytest.raises(HTTPException) as caught:
            _validate_steps([_step(**over)])
        assert caught.value.status_code == 422


def test_step_flags_and_targets_judged():
    for over in ({"reversible": "false"},
                 {"approval_required": "false"},
                 {"reversible": 2}, {"approval_required": []},
                 {"targets": ["a"] * 200},
                 {"targets": ["x" * 5000]}):
        with pytest.raises(HTTPException) as caught:
            _validate_steps([_step(**over)])
        assert caught.value.status_code == 422
    steps = _validate_steps([_step(
        reversible=0, approval_required=1,
        approval_id="evil", space_id="other")])
    assert steps[0]["reversible"] is False
    assert steps[0]["approval_required"] is True
    assert "approval_id" not in steps[0]
    assert "space_id" not in steps[0]


def test_plan_title_goal_nonblank():
    with pytest.raises(ValidationError):
        PlanCreateRequest(title="   ", goal="g", steps=[_step()])
    with pytest.raises(ValidationError):
        PlanCreateRequest(title="t", goal="  ", steps=[_step()])
    with pytest.raises(ValidationError):
        PlanAmendRequest(title="")
    with pytest.raises(ValidationError):
        PlanAmendRequest(goal="   ")
    req = PlanCreateRequest(title=" t ", goal=" g ", steps=[_step()])
    assert (req.title, req.goal) == ("t", "g")


class _Task:
    def __init__(self, capability_id="file_write", inputs=None):
        self.capability_id = capability_id
        self.inputs = {"path": 0} if inputs is None else inputs
        self.name = "write"


class _Inner:
    def __init__(self, tasks):
        self._tasks = tasks

    def decompose(self, goal):
        return self._tasks


def test_contract_bare_string_is_one_entry():
    dec = ExecutableAwareDecomposer(
        _Inner([_Task()]), available_capabilities="file_write",
        input_requirements={"file_write": "path"})
    assert dec.available_capabilities == {"file_write"}
    # Falsy-but-present required input (0) counts as supplied.
    assert dec.decompose(object())[0].capability_id == "file_write"


def test_contract_garbage_shapes_refused():
    with pytest.raises(PlannerContractError):
        ExecutableAwareDecomposer(
            _Inner([]), available_capabilities=[["x"]])
    with pytest.raises(PlannerContractError):
        ExecutableAwareDecomposer(
            _Inner([]), input_requirements={"file_write": [1]})
    dec = ExecutableAwareDecomposer(
        _Inner([_Task(inputs="nope")]),
        available_capabilities={"file_write"})
    with pytest.raises(PlannerContractError):
        dec.decompose(object())
    dec = ExecutableAwareDecomposer(
        _Inner("nope"), available_capabilities={"file_write"})
    with pytest.raises(PlannerContractError):
        dec.decompose(object())
