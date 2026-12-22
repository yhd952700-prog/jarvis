"""Routine config validation: TS sole authority (dual136 A)."""
from __future__ import annotations

import pytest

from src.dual_engine import routine_config as contract
from src.tasks.routines import (
    RoutineError,
    validate_cost_limit,
    validate_cost_period,
    validate_e6,
    validate_plan_steps,
    validate_trigger_config,
    validate_window,
)


def test_contract_methods_and_envelope():
    assert frozenset({
        "window", "cost_limit", "cost_period",
        "trigger", "plan_steps", "e6",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_window():
    assert validate_window("8:05") == "08:05"
    assert validate_window(" 23:59 ") == "23:59"
    for bad in ("8", "24:00", "8:60", "x:y", "", None):
        with pytest.raises(RoutineError) as caught:
            validate_window(bad)
        assert caught.value.code == "bad_window"


def test_cost_limit_and_period():
    assert validate_cost_limit(None) is None
    assert validate_cost_limit("") is None
    assert validate_cost_limit("1.23456789") == 1.234568
    assert validate_cost_limit(0) == 0.0
    for bad in (True, "x", -1, 1e9 + 1):
        with pytest.raises(RoutineError) as caught:
            validate_cost_limit(bad)
        assert caught.value.code == "bad_cost_limit"
    assert validate_cost_period(None) == "day"
    assert validate_cost_period(" Week ") == "week"
    with pytest.raises(RoutineError) as caught:
        validate_cost_period("year")
    assert caught.value.code == "bad_cost_period"


def test_trigger_config():
    assert validate_trigger_config(
        "email", {"subject_contains": " 账单 "}) == {
        "sender_contains": "", "subject_contains": "账单",
        "body_contains": ""}
    with pytest.raises(RoutineError) as caught:
        validate_trigger_config("email", {})
    assert caught.value.code == "empty_trigger_config"
    assert validate_trigger_config("calendar", {}) == {
        "mode": "before_start", "minutes_before": 15}
    assert validate_trigger_config(
        "calendar", {"mode": "on_create"}) == {"mode": "on_create"}
    with pytest.raises(RoutineError):
        validate_trigger_config(
            "calendar", {"minutes_before": True})
    assert validate_trigger_config("schedule", {"x": 1}) == {}


def test_plan_steps():
    steps = validate_plan_steps([{
        "title": "查账", "what": "核对", "assignee": "captain",
        "targets": ["a"], "reversible": False}])
    assert steps[0]["title"] == "查账"
    assert steps[0]["risk"] == "low"
    assert steps[0]["reversible"] is False
    assert steps[0]["approval_required"] is False
    for bad, code in (([], "empty_steps"),
                      ([{}] * 51, "too_many_steps"),
                      ([{"title": "t"}], "bad_step")):
        with pytest.raises(RoutineError) as caught:
            validate_plan_steps(bad)
        assert caught.value.code == code


def test_e6():
    assert validate_e6(None) == {}
    assert validate_e6({"condition": " Weekday ", "notify": 1,
                        "chain_to": " next "}) == {
        "condition": "weekday", "chain_to": "next", "notify": True}
    with pytest.raises(RoutineError) as caught:
        validate_e6({"condition": "monthly"})
    assert caught.value.code == "bad_condition"
    with pytest.raises(RoutineError) as caught:
        validate_e6("x")
    assert caught.value.code == "bad_e6"
