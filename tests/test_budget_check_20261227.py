"""Budget check 2026-12-27 residual: identity shapes.

Probes before the fix: container agent_id/space_id were
str()-ified (repr with secret) into views and the stored
key, delete removed by that repr key; record_goal_usage
stored a container name as repr; set_task_budget stored a
container employee raw and echoed it; spend_gate_summary
crashed whole-table on stored duplicate names / container
agent_id and echoed the secret in the error; backfill
planned two records onto the same target agent_id and the
second overwrote the first (updated=2, one record left);
rollback raised bare TypeError on a container path;
capacity assess crashed AttributeError on non-dict
budgets/usage, echoed a tuple key repr, and crashed
sorting mixed-type breach keys; stored usage
last_source/updated_at containers repr-ified.
"""
from __future__ import annotations

import json
import sys
import types
from dataclasses import dataclass
from enum import Enum

import pytest

from src.ai import budget
from src.common.capacity_budget import assess_capacity

SECRET = {"api_key": "SECRET"}


def _stub_engine(monkeypatch):
    mod = types.ModuleType("src.integrations.paperclip.budget_policy")

    class E(str, Enum):
        AGENT = "agent"
        ATTEMPTED_RUNS = "attempted_runs"
        TOKENS = "tokens"
        LIFETIME = "lifetime"
    mod.BudgetScopeType = mod.BudgetMetric = mod.BudgetWindowKind = E

    @dataclass
    class Policy:
        scope_type: object = None
        scope_id: str = ""
        space_id: str = ""
        amount: int = 0
        metric: object = None
        window_kind: object = None
        hard_stop_enabled: bool = True
        is_active: bool = True
    mod.BudgetPolicy = Policy

    @dataclass
    class Result:
        remaining_amount: float
    mod.evaluate_budget = lambda policy, used: Result(policy.amount - used)
    mod.evaluate_usd_budget = lambda limit_usd, observed_usd, **kw: Result(
        round((limit_usd - observed_usd) * 1_000_000))
    mod.evaluation_view = lambda r: {"remaining_amount": r.remaining_amount}
    monkeypatch.setitem(sys.modules, mod.__name__, mod)


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    _stub_engine(monkeypatch)


def test_container_identity_rejected_not_repr_stored():
    for call in (
        lambda: budget.get_employee_budget("Eve", agent_id=SECRET),
        lambda: budget.get_employee_budget(SECRET),
        lambda: budget.set_employee_budget("Eve", {}, space_id=SECRET),
        lambda: budget.set_employee_budget(
            "Eve", {"space_id": SECRET}),
        lambda: budget.delete_employee_budget("Eve", agent_id=SECRET),
        lambda: budget.require_employee_budget("Eve", space_id=SECRET),
        lambda: budget.grant_employee_budget_release(
            "Eve", extra_cost=1, agent_id=SECRET),
        lambda: budget.set_task_budget("t1", {}, employee=SECRET),
        lambda: budget.set_task_budget("t1", {}, agent_id=SECRET),
        lambda: budget.set_task_budget("t1", {}, space_id=SECRET),
    ):
        with pytest.raises(budget.BudgetError):
            call()
    assert budget.forget_employee_budget(SECRET) is False
    assert budget.record_goal_usage(SECRET, {"calls": 1}) is None
    assert budget.record_goal_usage(
        "Eve", {"calls": 1}, agent_id=SECRET) is None
    # Nothing repr-shaped persisted.
    view = budget.set_employee_budget("Eve", {"cost_limit": 5})
    assert view["agent_id"] == "" and view["space_id"] == ""
    doc = json.load(open(budget.default_path(), encoding="utf-8"))
    assert "SECRET" not in json.dumps(doc)


def test_stored_garbage_identity_neutral_and_summary_survives():
    budget.set_employee_budget("Eve", {"cost_limit": 5})
    path = budget.default_path()
    doc = json.load(open(path, encoding="utf-8"))
    window = budget._window_key("day")
    doc["employees"]["bad"] = {
        "employee_name": SECRET, "agent_id": SECRET,
        "policy": {"cost_limit": 5},
        "usage": {"cost": 100, "last_source": SECRET,
                  "updated_at": SECRET},
        "releases": "garbage", "space_id": SECRET,
        "window": window}
    for key in ("dup1", "dup2"):
        doc["employees"][key] = {
            "employee_name": "Dup", "policy": {"cost_limit": 5},
            "usage": {"cost": 100}, "window": window}
    json.dump(doc, open(path, "w", encoding="utf-8"))
    view = budget.get_employee_budget("bad")
    assert view["agent_id"] == "" and view["space_id"] == ""
    assert view["usage"]["last_source"] == ""
    assert "SECRET" not in json.dumps(view, default=str)
    summary = budget.spend_gate_summary()
    assert "SECRET" not in json.dumps(summary, default=str)


def test_backfill_duplicate_target_never_overwrites(tmp_path):
    path = str(tmp_path / "budgets.json")
    doc = {"version": 1, "employees": {
        "a": {"employee_name": "A", "agent_id": "same-id",
              "policy": {}},
        "b": {"employee_name": "B", "agent_id": "same-id",
              "policy": {}}}}
    json.dump(doc, open(path, "w", encoding="utf-8"))
    result = budget.backfill_budget_agent_ids(path=path)
    after = json.load(open(path, encoding="utf-8"))["employees"]
    assert len(after) == 2
    assert result["updated"] == 1
    assert result["skipped_collision"] == 1
    with pytest.raises(budget.BudgetError):
        budget.backfill_budget_agent_ids(bots="abc", path=path)
    with pytest.raises(budget.BudgetError):
        budget.rollback_budget_agent_backfill(SECRET, path=path)


def test_capacity_shape_garbage_neutral():
    with pytest.raises(ValueError):
        assess_capacity(usage={}, budgets=[])
    with pytest.raises(ValueError):
        assess_capacity(usage=[], budgets={"disk": 10})
    with pytest.raises(ValueError) as exc:
        assess_capacity(usage={}, budgets={(1, 2): -1})
    assert "1, 2" not in str(exc.value)
    with pytest.raises(ValueError):
        assess_capacity(usage={1: 99}, budgets={1: 10})
    ok = assess_capacity(usage={"disk": 99}, budgets={"disk": 10})
    assert ok["decision"] == "block" and ok["breaches"] == ["disk"]


def test_task_stored_garbage_identity_neutral():
    budget.set_task_budget("t1", {})
    path = budget.default_path()
    doc = json.load(open(path, encoding="utf-8"))
    doc["tasks"]["t1"].update(
        {"employee": SECRET, "agent_id": SECRET,
         "space_id": SECRET})
    json.dump(doc, open(path, "w", encoding="utf-8"))
    view = budget.get_task_budget("t1")
    assert view["employee"] == ""
    assert view["agent_id"] == "" and view["space_id"] == ""
    assert "SECRET" not in json.dumps(view, default=str)
