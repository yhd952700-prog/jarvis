"""Budget check f residual: concurrency / release cap / rollback.

Probes before the fix: 200 parallel goal settlements recorded
23 calls (read-modify-write outside the write lock), 200 task
settlements recorded 68; granting a release on top of 1000
active rows reported success while the new grant was truncated
away; stored task/employee extra keys (api_key) rode through
record/grant writes verbatim; spend_gate_summary reloaded the
store once per employee row; rollback copied any file
(/etc/passwd) over the budget store.
"""
from __future__ import annotations

import json
import sys
import threading
import types
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

import pytest

from src.ai import budget

SECRET = {"api_key": "sk-secret-value"}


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
    monkeypatch.setattr(budget, "_cost_for_usage",
                        lambda usage: (0.0, True, 0))


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    _stub_engine(monkeypatch)


def _parallel(fn, threads=10, each=20):
    def run():
        for _ in range(each):
            fn()
    ts = [threading.Thread(target=run) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()


def test_parallel_settlements_do_not_lose_counts():
    budget.set_employee_budget(
        "alice", {"cost_limit": None, "calls_limit": None})
    _parallel(lambda: budget.record_goal_usage(
        "alice", {"calls": 1, "total_tokens": 10}))
    view = budget.get_employee_budget("alice")
    assert view["usage"]["calls"] == 200
    assert view["usage"]["tokens"] == 2000
    budget.set_task_budget(
        "t1", {"cost_limit": None, "calls_limit": None})
    _parallel(lambda: budget.record_task_usage(
        "t1", {"calls": 1, "total_tokens": 10}))
    assert budget.get_task_budget("t1")["usage"]["calls"] == 200


def test_release_cap_is_honest_not_fake_success():
    budget.set_employee_budget("alice", {"cost_limit": 5.0})
    path = budget.default_path()
    doc = json.load(open(path, encoding="utf-8"))
    now = datetime.now()
    row = {"extra_cost": 0.0, "extra_calls": 1, "extra_tokens": 0,
           "reason": "seed",
           "granted_at": now.isoformat(timespec="seconds"),
           "expires_at": (now + timedelta(hours=1)).isoformat(
               timespec="seconds")}
    doc["employees"]["alice"]["releases"] = [
        dict(row) for _ in range(budget.MAX_RELEASE_ROWS)]
    json.dump(doc, open(path, "w", encoding="utf-8"))
    with pytest.raises(budget.BudgetError):
        budget.grant_employee_budget_release(
            "alice", extra_cost=999.0, reason="big")
    # Task side same honesty.
    budget.set_task_budget("t1", {"cost_limit": 1.0})
    doc = json.load(open(path, encoding="utf-8"))
    doc["tasks"]["t1"]["releases"] = [
        dict(row) for _ in range(budget.MAX_RELEASE_ROWS)]
    json.dump(doc, open(path, "w", encoding="utf-8"))
    with pytest.raises(budget.BudgetError):
        budget.grant_task_budget_release("t1", extra_cost=999.0)


def test_stored_extra_keys_do_not_ride_writes():
    budget.set_employee_budget("alice", {"cost_limit": 5.0})
    budget.set_task_budget("t1", {"cost_limit": 1.0})
    path = budget.default_path()
    doc = json.load(open(path, encoding="utf-8"))
    doc["employees"]["alice"]["api_key"] = "sk-secret-value"
    doc["employees"]["alice"]["policy"]["api_key"] = "sk-secret-value"
    doc["tasks"]["t1"]["api_key"] = "sk-secret-value"
    doc["tasks"]["t1"]["usage"]["api_key"] = "sk-secret-value"
    json.dump(doc, open(path, "w", encoding="utf-8"))
    budget.grant_employee_budget_release("alice", extra_calls=1)
    budget.record_task_usage("t1", {"calls": 1})
    assert "sk-secret-value" not in open(path, encoding="utf-8").read()


def test_summary_loads_store_once():
    for i in range(30):
        budget.set_employee_budget(f"e{i}", {"cost_limit": 1.0})
    path = budget.default_path()
    doc = json.load(open(path, encoding="utf-8"))
    for rec in doc["employees"].values():
        rec["usage"]["cost"] = 0.9
    json.dump(doc, open(path, "w", encoding="utf-8"))
    loads = []
    orig = budget._Store._load

    def counting(self):
        loads.append(1)
        return orig(self)
    budget._Store._load = counting
    try:
        summary = budget.spend_gate_summary()
    finally:
        budget._Store._load = orig
    assert len(summary["employees"]) == 30
    assert len(loads) <= 2


def test_rollback_only_accepts_own_backup(tmp_path):
    budget.set_employee_budget("alice", {"cost_limit": 5.0})
    path = budget.default_path()
    before = open(path, encoding="utf-8").read()
    for bad in ("/etc/passwd", str(tmp_path / "other.json")):
        with pytest.raises(budget.BudgetError):
            budget.rollback_budget_agent_backfill(bad)
    assert open(path, encoding="utf-8").read() == before
    # A real sibling backup still rolls back.
    backup = path + ".bak-identity-backfill-123"
    with open(backup, "w", encoding="utf-8") as fh:
        json.dump({"version": 1, "employees": {}}, fh)
    budget.rollback_budget_agent_backfill(backup)
    assert json.load(open(path, encoding="utf-8"))["employees"] == {}
    # Symlinked backup is refused.
    link = path + ".bak-identity-backfill-124"
    try:
        import os
        os.symlink("/etc/passwd", link)
    except OSError:
        pytest.skip("no symlink")
    with pytest.raises(budget.BudgetError):
        budget.rollback_budget_agent_backfill(link)
