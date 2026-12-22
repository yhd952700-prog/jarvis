"""Plan steps validation: TS sole authority (dual155 A)."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from src.dual_engine import plan_steps as contract
from src.gateway.plans import _validate_steps


def _step(**extra):
    base = {
        "title": "  调研  ", "what": "查资料", "assignee": "captain",
        "risk": "low", "targets": ["a", "b"], "reversible": True,
    }
    base.update(extra)
    return base


def test_contract_methods_and_envelope():
    assert frozenset({"validate"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"


def test_valid_steps_through_core():
    steps = _validate_steps([
        _step(),
        _step(title="写稿", what="成文", assignee="coder",
              risk="high", targets=[], bot_id=" bot-1 ",
              tool=" editor ", expected_impact=" 交付 ",
              reversible=0, rollback_note=" 删文件 ",
              approval_required=1),
        {"title": "提醒", "what": "到点提醒",
         "assignee": "reminder"},
    ])
    assert steps[0] == {
        "title": "调研", "what": "查资料", "assignee": "captain",
        "bot_id": "", "tool": "", "risk": "low",
        "expected_impact": "", "targets": ["a", "b"],
        "reversible": True, "rollback_note": "",
        "approval_required": False,
    }
    assert steps[1]["bot_id"] == "bot-1"
    assert steps[1]["reversible"] is False
    assert steps[1]["approval_required"] is True
    assert steps[2]["risk"] == "low"
    assert steps[2]["targets"] == []
    assert steps[2]["reversible"] is True


def test_rejections_through_core():
    cases = [
        ([], "empty_steps"),
        ("nope", "empty_steps"),
        ([_step()] * 51, "too_many_steps"),
        (["nope"], "bad_step"),
        ([_step(title="  ")], "bad_step"),
        ([_step(what="")], "bad_step"),
        ([_step(assignee="nobody")], "bad_assignee"),
        ([_step(risk="extreme")], "bad_risk"),
        ([_step(targets="a")], "bad_targets"),
        ([_step(targets=["a", 1])], "bad_targets"),
    ]
    for raw, code in cases:
        with pytest.raises(HTTPException) as caught:
            _validate_steps(raw)
        assert caught.value.status_code == 422
        assert caught.value.detail["code"] == code


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.PlanStepsContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.PlanStepsContractError):
        _validate_steps([_step()])
