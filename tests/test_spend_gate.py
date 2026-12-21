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
    assert summary["suggested_limits"]["applied_automatically"] is True
    assert summary["default_limits"]["employee_cost_limit_per_day"] == 5.0
    assert summary["default_limits"]["task_cost_limit"] == 1.0


def test_summary_lists_paused():
    budget.set_employee_budget("小红", {"calls_limit": 1})
    budget.record_goal_usage("小红", _usage())
    summary = budget.spend_gate_summary()
    assert [e["employee"] for e in summary["employees"]] == ["小红"]
    assert summary["employees"][0]["state"] == "paused"


def _priced(monkeypatch, per_1k=10.0):
    monkeypatch.setattr(budget, "_price_table",
                        lambda models: {m: per_1k for m in models})


def _cost_usage(tokens):
    return {"calls": 1, "total_tokens": tokens, "tokens_in": tokens,
            "tokens_out": 0, "model": "priced-x"}


def test_defaults_applied_without_configuration(monkeypatch):
    """Hughes 批准：未配置员工每天 5 美元、单任务 1 美元自动生效。"""
    _priced(monkeypatch)
    view = budget.get_employee_budget("新人")
    assert view["configured"] is False and view["enforced"] is True
    assert view["policy"]["cost_limit"] == 5.0
    assert view["policy"]["task_cost_limit"] == 1.0
    assert view["policy"]["period"] == "day"
    assert view["default_limits"]["applied_automatically"] is True
    # 未配置也记账：一次 6 美元即到线暂停，下次派活被拦。
    view = budget.record_goal_usage("新人", _cost_usage(600))
    assert view is not None and view["paused"] is True
    assert view["usage"]["cost"] == 6.0
    with pytest.raises(budget.BudgetExceeded):
        budget.require_employee_budget("新人")
    # 放行后继续（默认账同样可放行）。
    view = budget.grant_employee_budget_release("新人", extra_cost=5.0)
    assert view["paused"] is False


def test_task_default_cap_and_release(monkeypatch):
    _priced(monkeypatch)
    view = budget.get_task_budget("task-new")
    assert view["configured"] is False and view["enforced"] is True
    assert view["policy"]["cost_limit"] == 1.0
    view = budget.record_task_usage("task-new", _cost_usage(150))
    assert view["paused"] is True and view["usage"]["cost"] == 1.5
    with pytest.raises(budget.BudgetExceeded):
        budget.require_task_budget("task-new")
    view = budget.grant_task_budget_release("task-new", extra_cost=1.0)
    assert view["paused"] is False


def test_explicit_unlimited_and_partial_config_respected(monkeypatch):
    _priced(monkeypatch)
    # 只设次数：费用默认 5/1 补齐。
    view = budget.set_employee_budget("阿明", {"calls_limit": 10})
    assert view["policy"]["cost_limit"] == 5.0
    assert view["policy"]["task_cost_limit"] == 1.0
    # 显式 null 不限：默认不覆盖用户已定值。
    view = budget.set_employee_budget(
        "阿明", {"cost_limit": None, "task_cost_limit": None})
    assert view["policy"]["cost_limit"] is None
    assert view["policy"]["task_cost_limit"] is None
    view = budget.record_goal_usage("阿明", _cost_usage(600))
    assert view["paused"] is False
    # 员工显式不限单任务时，任务继承不限而非默认 1 美元。
    task = budget.set_task_budget("task-free", {}, employee="阿明")
    assert task["policy"]["cost_limit"] is None
    # 删除显式预算回到默认，不是不限。
    budget.delete_employee_budget("阿明")
    view = budget.get_employee_budget("阿明")
    assert view["configured"] is False
    assert view["policy"]["cost_limit"] == 5.0
