"""Fallback-check guards (20261226). docs/FALLBACK-CHECK-20261226.md"""
import pytest

from src.ai.connectivity import ConnectivityMonitor, probe_connectivity
from src.ai.local_model import LocalModelError, LocalModelHarness
from src.model_gateway.model_router import ModelRouter, RouteResult
from src.model_gateway.model_router import RoutingRule as GwRule
from src.model_gateway.router import (
    RoutingDecision, SmartRoutingRule, RoutingStrategy, SmartRouter,
)
from tests.test_model_gateway_deep import make_model, make_request


class _Sel:
    model_id = "m1"
    model_name = "M1"


def test_route_result_fallback_judgement():
    r = RouteResult(selected_model=_Sel(), reason="ok",
                    fallback_models="backup")
    assert r.fallback_models == ["backup"]  # bare string is one, not chars
    r = RouteResult(selected_model=_Sel(), reason="ok",
                    fallback_models=["a", "a", " b "])
    assert r.fallback_models == ["a", "b"]
    for kw in ({"fallback_models": [42]}, {"fallback_models": ["a\nb"]},
               {"fallback_models": list("x" * 40)},
               {"reason": 42}, {"reason": "x" * 3000},
               {"metadata": "abc"}, {"metadata": {1: "x"}},
               {"estimated_cost": float("nan")},
               {"estimated_cost": -1}, {"estimated_latency": "x"},
               {"estimated_latency": -5}):
        with pytest.raises((TypeError, ValueError)):
            RouteResult(selected_model=_Sel(), reason=kw.pop("reason", "ok"),
                        **kw)
    meta = {"k": 1}
    r = RouteResult(selected_model=_Sel(), reason="ok", metadata=meta)
    meta["k"] = 2
    assert r.metadata == {"k": 1}  # copy, external mutation does not widen
    assert "M1" in repr(r)


def test_routing_decision_judgement():
    d = RoutingDecision(model=make_model("m1"),
                        strategy=RoutingStrategy.BALANCED, reason="ok",
                        fallback_models="backup", confidence=0.5)
    assert d.fallback_models == ["backup"]
    for kw in ({"fallback_models": [42]}, {"confidence": float("nan")},
               {"confidence": 5}, {"confidence": True},
               {"estimated_cost": -1}, {"estimated_latency_ms": "x"},
               {"metadata": "x"}, {"reason": ["a"]}):
        with pytest.raises((TypeError, ValueError)):
            RoutingDecision(model=make_model("m1"),
                            strategy=RoutingStrategy.BALANCED,
                            reason=kw.pop("reason", "ok"), **kw)


def test_smart_router_rule_judgement_and_false_flags():
    for kw in ({"name": ["x"]}, {"condition": "nope"},
               {"action": "abc"}, {"priority": "high"},
               {"priority": float("nan")}, {"enabled": "false"},
               {"action": {"strategy": "bogus"}},
               {"action": {"pinned_model": ["x"]}},
               {"action": {"stop_processing": "false"}}):
        base = dict(name="r", condition=lambda req: True, action={})
        base.update(kw)
        with pytest.raises((TypeError, ValueError)):
            SmartRoutingRule(**base)
    # legacy mutated rule: enabled/condition "false" never opens the gate
    router = SmartRouter()
    router.add_model(make_model("m1"))
    router.add_model(make_model("pinned"))
    rule = SmartRoutingRule(name="x", condition=lambda req: "false",
                       action={"pinned_model": "pinned"})
    router.add_rule(rule)
    assert router.route(make_request()).model.model_id == "m1"
    rule.condition = lambda req: True
    rule.enabled = "false"
    assert router.route(make_request()).model.model_id == "m1"
    with pytest.raises((TypeError, ValueError)):
        router.add_rule("notarule")
    with pytest.raises((TypeError, ValueError)):
        router.remove_rule(["x"])
    with pytest.raises((TypeError, ValueError)):
        router.get_fallback(["x"], make_request())
    with pytest.raises((TypeError, ValueError)):
        router.add_model("nope")
    with pytest.raises((TypeError, ValueError)):
        router.remove_model(["m1"])
    with pytest.raises((TypeError, ValueError)):
        SmartRouter(default_strategy="bogus")
    balanced = SmartRouter(default_strategy="balanced")
    balanced.add_model(make_model("m1"))
    assert balanced.route(make_request()).model.model_id == "m1"


def test_least_loaded_fallback_excludes_selected():
    router = SmartRouter(default_strategy=RoutingStrategy.LEAST_LOADED)
    for i in range(5):
        router.add_model(make_model(f"m{i}"))
    router._load_counters = {"m0": 5, "m1": 0, "m2": 0, "m3": 0, "m4": 0}
    decision = router.route(make_request())
    assert decision.model.model_id not in decision.fallback_models
    assert len(decision.fallback_models) == len(set(decision.fallback_models))


def test_gateway_router_rule_and_history_judgement():
    for kw in ({"name": ["x"]}, {"priority": "high"},
               {"fallback_to": ["y"]}, {"min_context": "x"},
               {"min_context": -1}, {"max_latency_ms": float("nan")}):
        base = dict(name="r")
        base.update(kw)
        with pytest.raises((TypeError, ValueError)):
            GwRule(**base)

    class _Reg:
        def list_active(self):
            return []
    router = ModelRouter(_Reg())
    with pytest.raises((TypeError, ValueError)):
        router.add_rule("nope")
    with pytest.raises((TypeError, ValueError)):
        router.remove_rule(["x"])
    router._routing_history = [1, 2, 3]
    assert router.get_routing_history() == [1, 2, 3]
    assert router.get_routing_history() is not router._routing_history
    assert router.get_routing_history(2) == [2, 3]
    for limit in (-1, "2", 1.5, True):
        with pytest.raises((TypeError, ValueError)):
            router.get_routing_history(limit)
    for kw in ({"required_capabilities": [42]},
               {"exclude_models": [42]}, {"prefer_recent": "false"},
               {"min_context": "x"}, {"max_latency_ms": -1}):
        with pytest.raises((TypeError, ValueError)):
            router.route(**kw)


def test_connectivity_and_local_model_judgement():
    for kw in ({"max_age_seconds": "x"}, {"max_age_seconds": float("nan")},
               {"max_age_seconds": -1}, {"timeout": "x"},
               {"timeout": float("inf")}, {"timeout": 0},
               {"probe": "notcall"}):
        with pytest.raises((TypeError, ValueError)):
            ConnectivityMonitor(**kw)
    with pytest.raises((TypeError, ValueError)):
        probe_connectivity(probe="notcall")
    monitor = ConnectivityMonitor(probe=lambda: True)
    with pytest.raises((TypeError, ValueError)):
        monitor.status(force="false")
    for kw in ({"model_path": ["/tmp/x"]}, {"ollama_model": ["m"]},
               {"ollama_base_url": 42}, {"ollama_model": "a\nb"}):
        with pytest.raises((TypeError, ValueError)):
            LocalModelHarness(**kw)
    harness = LocalModelHarness()
    with pytest.raises((TypeError, ValueError)):
        harness.generate(42, backend="stub")
    for tokens in ("x", -5, 0, True, 10 ** 9):
        with pytest.raises((TypeError, ValueError)):
            harness.generate("hi", backend="stub", max_tokens=tokens)
    assert harness.generate("hi", backend="stub")["stub"] is True
    with pytest.raises(LocalModelError):
        harness.generate(None, backend="stub")
