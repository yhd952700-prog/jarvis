"""花费硬闸：单员工/单任务封顶、80% 提醒、到线暂停、放行、总览对账。"""
import sys
import types
from dataclasses import dataclass
from enum import Enum

import pytest

from src.ai import budget


def _stub_engine(monkeypatch):
    """判定引擎（TS sidecar）已有独立测试；本文件只验花费硬闸逻辑，
    用等价 remaining 语义的桩隔离 sidecar 启动时序。"""
    mod = types.ModuleType("src.integrations.paperclip.budget_policy")

    class E(str, Enum):
        AGENT = "agent"; ATTEMPTED_RUNS = "attempted_runs"; TOKENS = "tokens"; LIFETIME = "lifetime"
    mod.BudgetScopeType = mod.BudgetMetric = mod.BudgetWindowKind = E

    @dataclass
    class Policy:
        scope_type: object = None; scope_id: str = ""; space_id: str = ""
        amount: int = 0; metric: object = None; window_kind: object = None
        hard_stop_enabled: bool = True; is_active: bool = True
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


def _usage(calls=1, tokens=100):
    return {"calls": calls, "total_tokens": tokens, "model": "unknown-x"}


def test_employee_warn_pause_release():
    budget.set_employee_budget("阿明", {"calls_limit": 10, "warn_ratio": 0.8})
    for _ in range(8):
        view = budget.record_goal_usage("阿明", _usage())
    assert view["state"] == "warning" and view["warnings"][0]["ratio"] == 0.8
    for _ in range(2):
        view = budget.record_goal_usage("阿明", _usage())
    assert view["paused"] is True and view["usage"]["calls"] == 10
    with pytest.raises(budget.BudgetExceeded):
        budget.require_employee_budget("阿明")
    view = budget.grant_employee_budget_release("阿明", extra_calls=5, reason="Hughes 放行")
    assert view["paused"] is False and view["releases"][0]["reason"] == "Hughes 放行"
    assert budget.require_employee_budget("阿明")["remaining"]["calls"] == 5


def test_task_cap_inherits_employee_and_reconciles():
    budget.set_employee_budget("阿明", {"task_calls_limit": 3, "task_tokens_limit": 1000})
    view = budget.set_task_budget("task-1", {}, employee="阿明")
    assert view["policy"]["calls_limit"] == 3
    for _ in range(3):
        view = budget.record_task_usage("task-1", _usage(tokens=100))
    assert view["paused"] is True
    assert view["usage"]["calls"] == 3 and view["usage"]["tokens"] == 300
    with pytest.raises(budget.BudgetExceeded):
        budget.require_task_budget("task-1")
    view = budget.grant_task_budget_release("task-1", extra_calls=2)
    assert view["paused"] is False
    summary = budget.spend_gate_summary()
    assert summary["suggested_limits"]["applied_automatically"] is False


def test_summary_lists_paused():
    budget.set_employee_budget("小红", {"calls_limit": 1})
    budget.record_goal_usage("小红", _usage())
    summary = budget.spend_gate_summary()
    assert [e["employee"] for e in summary["employees"]] == ["小红"]
    assert summary["employees"][0]["state"] == "paused"
