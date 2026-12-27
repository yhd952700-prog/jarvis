"""Cap-sweep 2026-12-26: caps must never fail open.

A cap supplied as NaN/Inf/bool/negative/huge used to become
"unlimited" (comparisons with NaN are all False), poison the
spent total, or crash int(). Invalid caps land on the shipped
default, raise, or refuse -- never on unlimited.
"""
import math

import pytest

NAN = float("nan")
INF = float("inf")


def test_acp_charge_bad_amount_or_cap_never_poisons_or_opens():
    from src.ai.tools.acp_driver import builtin_registry

    r = builtin_registry()
    s = r.open_session("jcode", "s1", "sp1", env={"JARVIS_ACP_ENABLED": "1"})
    assert s is not None
    for bad_amount in (NAN, INF, -1.0, True):
        assert r.charge("s1", "sp1", bad_amount, cap_usd=1.0) is False
        assert s.spent_usd == 0.0
    # A bad cap is not an unlimited cap: refuse and stop the session.
    assert r.charge("s1", "sp1", 0.5, cap_usd=NAN) is False
    assert s.state == "closed"
    assert s.spent_usd == 0.0

    s2 = r.open_session("jcode", "s2", "sp1", env={"JARVIS_ACP_ENABLED": "1"})
    assert r.charge("s2", "sp1", 0.5, cap_usd=INF) is False
    assert s2.state == "closed"


def test_budget_policy_bad_cap_raises_and_tokens_nonnegative():
    from src.cost.cost_manager import (
        CostBudgetPolicy, CostManager, Provider, UsageRecord)

    for bad in (NAN, INF, -1.0, True):
        with pytest.raises(ValueError):
            CostBudgetPolicy("b", bad, Provider.OPENAI)
    for bad_tokens in (-100000, True, NAN):
        with pytest.raises(ValueError):
            UsageRecord(provider=Provider.OPENAI, model="gpt-4",
                        input_tokens=bad_tokens, output_tokens=0)
    mgr = CostManager()
    mgr.budget_policies["b"] = CostBudgetPolicy("b", 0.01, Provider.OPENAI)
    mgr.track(UsageRecord(provider=Provider.OPENAI, model="gpt-4",
                          input_tokens=1000, output_tokens=0))
    assert mgr.budget_status("b")["status"] == "exceeded"
    assert math.isfinite(mgr.budget_status("b")["remaining"])


def test_provider_max_tokens_bad_value_falls_through_not_crash():
    from src.ai.providers import OpenAIProvider

    param = OpenAIProvider._max_tokens_param
    dummy = object()
    for bad in (INF, NAN, True, -5, 0, 10 ** 18, "junk"):
        assert param(dummy, {"max_tokens": bad}) is None
    assert param(dummy, {"max_tokens": 500}) == 500


def test_reasoning_loop_caps_clamped_to_defaults():
    from src.ai.reasoning.react import ReActAgent
    from src.ai.reasoning.reflection import ReflectionEngine

    assert ReActAgent(max_steps=INF).max_steps == 10
    assert ReActAgent(max_steps=NAN).max_steps == 10
    assert ReActAgent(max_steps=True).max_steps == 10
    assert ReActAgent(max_steps=10 ** 9).max_steps <= 1000
    assert ReActAgent(max_no_progress_steps=INF).max_no_progress_steps == 3
    assert ReflectionEngine(max_iterations=INF).max_iterations == 5
    assert ReflectionEngine(max_iterations=NAN).max_iterations == 5
    assert ReflectionEngine(max_iterations=10 ** 9).max_iterations <= 1000
    assert ReActAgent(max_steps=5).max_steps == 5
    assert ReflectionEngine(max_iterations=3).max_iterations == 3


def test_router_request_bad_caps_raise():
    from src.model_gateway.router import RoutingRequest

    for kwargs in ({"max_cost": NAN}, {"max_cost": INF},
                   {"max_cost": -1.0}, {"max_cost": True},
                   {"max_latency_ms": NAN}, {"max_latency_ms": INF},
                   {"max_latency_ms": -1.0},
                   {"min_quality_score": NAN},
                   {"min_quality_score": INF}):
        with pytest.raises(ValueError):
            RoutingRequest(**kwargs)
    ok = RoutingRequest(max_cost=1.0, max_latency_ms=500,
                        min_quality_score=0.5)
    assert ok.max_cost == 1.0
