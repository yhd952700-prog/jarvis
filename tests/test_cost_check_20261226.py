"""Cost check 2026-12-26: twin CostManagers must not fail open.

Probes before the fix: src/cost apply_budget_policy on an
unknown (typo) policy returned True while the sre twin
returned False; bool/float/string token counts were summed,
truncated or crashed; a list model crashed usage_by_model;
an unknown provider read cost_usd 0.0 (free) in the by-model
breakdown; huge tokens OverflowError; a record mutated to
negative tokens after construction subtracted from the sre
bill; garbage policy fields (list name/space, string
provider, yearly period, string max_tokens) were accepted
and crashed budget_status; a garbage policy object in the
dict crashed apply; NaN total_cost crashed budget_status;
unhashable policy names crashed both twins; unknown-policy
status reported current_cost 0.0 whatever had been spent.
"""
from __future__ import annotations

import pytest


def _legacy():
    from src.cost.cost_manager import (
        CostBudgetPolicy, CostManager, Provider, UsageRecord)
    return CostBudgetPolicy, CostManager, Provider, UsageRecord


def _sre():
    from src.cost.cost_manager import (
        CostBudgetPolicy, CostManager, Provider, UsageRecord)
    return CostBudgetPolicy, CostManager, Provider, UsageRecord


def test_unknown_policy_never_within_budget_and_status_honest():
    BP, CM, P, UR = _legacy()
    mgr = CM()
    mgr.track(UR(P.OPENAI, "gpt", 1000, 0))
    assert mgr.apply_budget_policy("typo") is False
    status = mgr.budget_status("typo")
    assert status["status"] == "unknown"
    assert status["current_cost"] == pytest.approx(mgr.total_cost)
    assert mgr.apply_budget_policy(["x"]) is False
    assert mgr.budget_status(["x"])["status"] == "unknown"

    BP2, CM2, P2, UR2 = _sre()
    mgr2 = CM2()
    mgr2.track(UR2(P2.OPENAI, "gpt-4", 1000, 0))
    assert mgr2.apply_budget_policy("typo") is False
    status2 = mgr2.budget_status("typo")
    assert status2["status"] == "unknown"
    assert status2["current_cost"] == pytest.approx(mgr2.total_cost)
    assert mgr2.apply_budget_policy(["x"]) is False
    assert mgr2.budget_status(["x"])["status"] == "unknown"


def test_record_shape_strict_both_twins():
    for BP, CM, P, UR in (_legacy(), _sre()):
        for bad in (True, 1.9, "100", -1, 10 ** 400, None,
                    float("nan")):
            with pytest.raises(ValueError):
                UR(P.OPENAI, "gpt-4", bad, 0)
        for bad_model in (["x"], "", "  ", "x\n" * 300, None, 7):
            with pytest.raises(ValueError):
                UR(P.OPENAI, bad_model, 1, 0)
        # Plain provider string normalises to the enum.
        rec = UR(" OpenAI ", "gpt-4", 1000, 0)
        assert rec.provider is P.OPENAI
        # Mutation after construction cannot subtract / crash.
        mgr = CM()
        rec.input_tokens = -100000
        with pytest.raises(ValueError):
            mgr.track(rec)
        assert mgr.total_cost == 0.0


def test_unknown_provider_unknown_price_not_free():
    BP, CM, P, UR = _legacy()
    mgr = CM()
    mgr.track(UR("acme", "m", 1000, 0))
    assert mgr.total_cost == 0.0
    entry = mgr.usage_by_model()["acme/m"]
    assert entry["cost_usd"] is None
    assert entry["cost_complete"] is False

    BP2, CM2, P2, UR2 = _sre()
    mgr2 = CM2()
    assert mgr2.track(UR2("acme", "m", 1000, 0)) is None
    entry2 = mgr2.usage_by_model()["acme/m"]
    assert entry2["cost_usd"] is None
    assert entry2["cost_complete"] is False


def test_policy_shape_strict_and_normalised():
    BP, CM, P, UR = _legacy()
    for kw in (dict(name=["x"]), dict(name=""), dict(period="yearly"),
               dict(max_tokens="lots"), dict(max_tokens=True),
               dict(space_id=["s"]), dict(provider=["openai"])):
        base = dict(name="p")
        base.update(kw)
        with pytest.raises(ValueError):
            BP(**base)
    pol = BP(name=" p ", max_cost="10", provider="openai",
             period=" Monthly ", space_id=" space-a ")
    assert pol.name == "p" and pol.max_cost == 10.0
    assert pol.provider is P.OPENAI and pol.period == "monthly"
    assert pol.space_id == "space-a"
    mgr = CM(budget_policies={"p": pol})
    assert mgr.budget_status("p")["provider"] == "openai"
    # Garbage cost verdicts fail closed, never crash / pass.
    assert pol.check_budget(float("nan")) is False
    assert pol.check_budget("5") is False
    assert pol.check_budget(-1) is False

    BP2, CM2, P2, UR2 = _sre()
    for kw in (dict(name=["x"]), dict(name=""), dict(period="yearly"),
               dict(provider=["openai"])):
        base = dict(name="p", max_cost=10, provider=P2.OPENAI)
        base.update(kw)
        with pytest.raises(ValueError):
            BP2(**base)
    pol2 = BP2(name=" p ", max_cost="10", provider="openai",
               period=" Monthly ")
    assert pol2.name == "p" and pol2.max_cost == 10.0
    assert pol2.provider is P2.OPENAI and pol2.period == "monthly"


def test_garbage_manager_state_fails_closed_not_crash():
    BP, CM, P, UR = _legacy()
    mgr = CM(budget_policies={"p": "junk"})
    assert mgr.apply_budget_policy("p") is False
    assert mgr.budget_status("p")["status"] == "invalid_policy"
    mgr2 = CM(budget_policies={"p": BP(name="p")})
    mgr2.total_cost = float("nan")  # mutated after construction
    assert mgr2.apply_budget_policy("p") is False
    assert mgr2.budget_status("p")["status"] == "invalid_policy"
    with pytest.raises(ValueError):
        CM(total_cost=-5)
    with pytest.raises(ValueError):
        CM().track("junk")

    BP2, CM2, P2, UR2 = _sre()
    mgr3 = CM2()
    mgr3.budget_policies["p"] = "junk"
    assert mgr3.apply_budget_policy("p") is False
    assert mgr3.budget_status("p")["status"] == "invalid_policy"
    mgr3.total_cost = float("inf")
    assert mgr3.cost_summary()["total_cost_complete"] is False
    assert mgr3.cost_summary()["total_cost"] is None
    with pytest.raises(ValueError):
        CM2().track("junk")


def test_timestamp_shape_legacy_record():
    BP, CM, P, UR = _legacy()
    for bad in ("yesterday", float("nan"), float("inf"), -1, True,
                10 ** 400):
        with pytest.raises(ValueError):
            UR(P.OPENAI, "gpt", 0, 0, timestamp=bad)
    assert UR(P.OPENAI, "gpt", 0, 0,
              timestamp=1700000000).timestamp == 1700000000.0
