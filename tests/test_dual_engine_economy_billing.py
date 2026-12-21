"""Dual-engine 104A: economy billing TS sole authority."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_budget_lifecycle_through_ts_core():
    from src.ai.economy import BudgetEngine

    budget = BudgetEngine(total=10.0)
    rid = budget.reserve(4.0)
    assert rid is not None
    assert budget.remaining() == 10.0
    assert budget.reserved_total() == 4.0
    assert budget.reserve(7.0) is None
    assert budget.consume(rid) is True
    assert budget.remaining() == 6.0
    budget.block()
    assert budget.reserve(1.0) is None
    budget.unblock()
    rid2 = budget.reserve(1.0)
    assert budget.release(rid2) is True
    assert budget.usage_report()["consumed"] == 4.0
    with pytest.raises(ValueError, match="budget total"):
        BudgetEngine(total=-1.0)


def test_billing_pricing_through_ts_core():
    from src.ai.economy import BillingEngine

    billing = BillingEngine({
        "claude-x": {"input": 3.0, "output": 15.0},
        "flat": 2.0,
    })
    assert billing.estimate_cost("flat", 1000, 1000) == 4.0
    assert billing.estimate_cost("nope", 1000, 1000) is None
    record = billing.record_usage("claude-x", 1000, 1000,
                                  cache_read=500, cache_write=100)
    assert record["pricing_status"] == "priced"
    billing.record_usage("nope", 10, 10)
    report = billing.usage_report()
    assert report["total_cost_complete"] is False
    assert report["unknown_models"] == ["nope"]
    assert report["models"]["nope"]["cost"] is None


def test_batch_estimate_matches_single():
    from src.ai.economy import BillingEngine

    billing = BillingEngine({"flat": 2.0, "claude-x": {"input": 3.0, "output": 15.0}})
    rows = [("flat", 1000, 500, 0, 0), ("nope", 10, 10),
            ("claude-x", 1000, 100, 800, 100)]
    assert billing.estimate_costs(rows) == [
        billing.estimate_cost(r[0], r[1], r[2],
                              cache_read=r[3] if len(r) > 3 else 0,
                              cache_write=r[4] if len(r) > 4 else 0)
        for r in rows]


def test_cache_ratio_prefix_mirror_pinned():
    from src.ai.economy import BillingEngine

    ts = (ROOT / "sidecar/src/economy-billing.ts").read_text(
        encoding="utf-8")
    block = re.search(
        r"CACHE_PRICE_RATIOS[^=]*=\s*\[(.*?)\]\s*as const",
        ts, re.S).group(1)
    prefixes = re.findall(r'\["([a-z0-9.-]+)"', block)
    assert prefixes == list(BillingEngine._CACHE_PREFIXES)
    assert BillingEngine.cache_ratios("deepseek-v4-pro-x") == (1 / 30, 1.0)
    assert BillingEngine.cache_ratios("unknown") == (0.1, 1.25)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.economy_billing as contract
    from src.ai.economy import BillingEngine, BudgetEngine

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        BudgetEngine(total=10.0)
    with pytest.raises(RuntimeError):
        BillingEngine({"flat": 2.0}).estimate_cost("flat", 1, 1)
