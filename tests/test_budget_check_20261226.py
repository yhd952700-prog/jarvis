"""Budget check 2026-12-26: spend gate must not crash or fail open.

Probes before the fix: a stored task policy of "garbage"
crashed get/require_task_budget with TypeError (employee
side already had _safe_policy, task side did not); a
release grant of extra_cost=1e308 was written to disk and
then crashed every evaluation (amount out of range), and
a stored release with extra_calls=10**30 / expiry in ten
years crashed spend_gate_summary; grant accepted bool
True as $1, truncated extra_calls=1.9 to 1, str()-ified a
list reason, and raised bare ValueError on "abc";
_optional_cost(10**400) and warn_ratio=10**400 raised
OverflowError instead of BudgetError; enabled="maybe"
silently enabled; _cost_for_usage crashed on non-dict
usage and string tokens in the non-bucket branch.
"""
from __future__ import annotations

import json
import sys
import types
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

import pytest

from src.ai import budget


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
    # workspace_store_path 优先级 JARVIS_WORKSPACE_ROOT > JARVIS_DATA_DIR：
    # 前序用例残留的 workspace root 会让预算文件落到共享目录、串扰本文件。
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT", raising=False)
    _stub_engine(monkeypatch)


def test_policy_shape_garbage_is_budget_error():
    with pytest.raises(budget.BudgetError):
        budget.set_employee_budget("Eve", {"cost_limit": 10 ** 400})
    with pytest.raises(budget.BudgetError):
        budget.set_employee_budget("Eve", {"warn_ratio": 10 ** 400})
    with pytest.raises(budget.BudgetError):
        budget.set_employee_budget("Eve", {"warn_ratio": True})
    with pytest.raises(budget.BudgetError):
        budget.set_employee_budget("Eve", {"enabled": "maybe"})
    view = budget.set_employee_budget("Eve", {"enabled": False})
    assert view["policy"]["enabled"] is False


def test_release_grant_shape_judged():
    for kwargs in ({"extra_cost": "abc"}, {"extra_cost": True},
                   {"extra_cost": 1e308}, {"extra_calls": 1.9},
                   {"extra_calls": "5"}, {"extra_cost": 1, "reason": ["x"]},
                   {"extra_cost": 1, "hours": "24"},
                   {"extra_cost": 1, "hours": 0}):
        with pytest.raises(budget.BudgetError):
            budget.grant_employee_budget_release("Eve", **kwargs)
    # Nothing poisoned was persisted: gate still evaluates.
    assert budget.get_employee_budget("Eve")["exceeded"] is False
    view = budget.grant_employee_budget_release(
        "Eve", extra_cost=2, reason="Hughes 放行")
    assert view["releases"][0]["extra_cost"] == 2.0


def test_stored_task_garbage_policy_fails_closed_not_crash(tmp_path):
    budget.set_task_budget("task-1", {})
    path = budget.default_path()
    doc = json.load(open(path, encoding="utf-8"))
    doc["tasks"]["bad"] = {"task_id": "bad", "policy": "garbage",
                           "usage": {"cost": 50.0}, "releases": []}
    doc["tasks"]["bad2"] = {"task_id": "bad2",
                            "policy": {"cost_limit": "nan"},
                            "usage": {"cost": 50.0}, "releases": []}
    json.dump(doc, open(path, "w", encoding="utf-8"))
    # Default task cap $1 applies, $50 used: exceeded, no crash.
    assert budget.get_task_budget("bad")["exceeded"] is True
    assert budget.get_task_budget("bad2")["exceeded"] is True
    with pytest.raises(budget.BudgetExceeded):
        budget.require_task_budget("bad")
    with pytest.raises(budget.BudgetError):
        budget.set_task_budget("task-2", ["enabled"])
    with pytest.raises(budget.BudgetError):
        budget.set_task_budget(["x"], {})
    with pytest.raises(budget.BudgetError):
        budget.require_task_budget("")


def test_stored_release_garbage_capped_not_crash():
    budget.set_employee_budget("Eve", {"cost_limit": 5.0})
    budget.record_goal_usage("Eve", {"calls": 1, "total_tokens": 10,
                                     "model": "unknown-x"})
    path = budget.default_path()
    doc = json.load(open(path, encoding="utf-8"))
    # 按名定位 Eve 的记录：共享/残留 store 里第一条未必是 Eve，
    # 改错记录会让 Eve 的用量没被抬高、exceeded 误判 False。
    rec = doc["employees"].get("Eve") or next(
        r for r in doc["employees"].values()
        if isinstance(r, dict) and r.get("employee_name") == "Eve")
    rec["usage"]["cost"] = 100.0
    rec["releases"] = [
        {"extra_cost": 1e308, "extra_calls": 10 ** 30,
         "expires_at": (datetime.now() + timedelta(days=3650)).isoformat()},
        {"extra_cost": float("inf"),
         "expires_at": (datetime.now() + timedelta(days=1)).isoformat()},
    ]
    json.dump(doc, open(path, "w", encoding="utf-8"))
    # Forever/huge stored releases do not lift the gate or crash it.
    assert budget.get_employee_budget("Eve")["exceeded"] is True
    summary = budget.spend_gate_summary()
    assert summary["employees"]


def test_cost_for_usage_garbage_snapshot():
    assert budget._cost_for_usage(["x"]) == (0.0, True, 0)
    cost, complete, unknown = budget._cost_for_usage(
        {"calls": 1, "tokens_in": "x", "tokens_out": None,
         "model": "unknown-x"})
    assert cost == 0.0 and complete is False and unknown == 1
