"""Fallback-check-b guards (20261227). docs/FALLBACK-CHECK-B-20261227.md

Residual surface: tampered/stored load & round-robin counters,
model/request shapes after construction, stats ride-along.
"""
import pytest

from src.model_gateway.model_registry_extended import (
    Capability, RegisteredModelExtended)
from src.model_gateway.router import (
    RoutingRequest, RoutingStrategy, SmartRouter, SmartRoutingRule)


def _model(mid, vision=False):
    model = RegisteredModelExtended(
        model_id=mid, model_name=mid, provider="p")
    if vision:
        model.capabilities = {Capability.VISION}
    return model


def _router(strategy=RoutingStrategy.LEAST_LOADED, vision=False):
    return SmartRouter(
        models=[_model("a", vision), _model("b", vision)],
        default_strategy=strategy)


def test_tampered_load_counters_never_crash_or_steal_selection():
    for bad in ("secret-x", float("nan"), {"k": "secret"}, -5, True,
                10 ** 30, None, [1]):
        router = _router()
        router._load_counters["a"] = bad
        router._load_counters["b"] = 1
        decision = router.route(RoutingRequest())
        # garbage counter reads busiest: honest b wins, load is int
        assert decision.model.model_id == "b"
        assert decision.metadata["load"] == 2
        assert "secret" not in decision.reason
        router.record_success("a")
        assert router._load_counters["a"] == 0
    router = _router()
    router._load_counters = "secret"
    assert router.route(RoutingRequest()).model.model_id == "a"


def test_tampered_round_robin_counter_resets():
    for bad in ("x", float("nan"), -1, True, 10 ** 30, None):
        router = _router(RoutingStrategy.ROUND_ROBIN)
        router._round_robin_counters["text_generation"] = bad
        decision = router.route(RoutingRequest())
        assert decision.model.model_id == "a"
        assert decision.metadata["round_robin_index"] == 0
    router = _router(RoutingStrategy.ROUND_ROBIN)
    router._round_robin_counters = "secret"
    assert router.route(RoutingRequest()).model.model_id == "a"


def test_stats_judge_stored_garbage():
    router = _router()
    router._load_counters = {
        "a": {"api_key": "SECRET"}, ("x",): 5, "b": "y"}
    stats = router.get_stats()
    assert stats["load_counters"] == {"a": 0, "b": 0}
    assert "SECRET" not in repr(stats)
    router._models = "secret"
    router._circuit_breakers = "secret"
    router._default_strategy = "secret"
    stats = router.get_stats()
    assert stats["total_models"] == 0
    assert stats["default_strategy"] == "balanced"
    assert "secret" not in repr(router)


def test_tampered_model_shapes_fail_closed_not_crash():
    request = RoutingRequest(
        required_capabilities={Capability.VISION}, context_size=100)
    for mutate in (
            lambda m: setattr(m, "capabilities", "vision"),
            lambda m: setattr(m, "context_window", "secret"),
            lambda m: setattr(m, "status", "active"),
            lambda m: setattr(m, "model_id", ["secret"])):
        router = _router(RoutingStrategy.BALANCED, vision=True)
        mutate(router._models["a"])
        decision = router.route(request)
        assert decision.model.model_id == "b"
        assert "a" not in decision.fallback_models
    for mutate in (
            lambda m: setattr(m, "benchmarks", "secret"),
            lambda m: setattr(
                m, "benchmarks", {"text_generation": "secret"}),
            lambda m: setattr(
                m, "benchmarks", {"text_generation": float("nan")}),
            lambda m: setattr(m, "tier", ["secret"])):
        router = _router(RoutingStrategy.BALANCED, vision=True)
        mutate(router._models["a"])
        decision = router.route(request)  # judged default, no crash
        assert decision.model.model_id in ("a", "b")
    router = _router(RoutingStrategy.BALANCED, vision=True)
    router._models["x"] = {"api_key": "SECRET"}
    router._circuit_breakers["a"] = object()
    decision = router.route(request)
    assert decision.model.model_id == "b"
    router.record_success("a")  # garbage breaker: no crash
    router._models["b"].benchmarks = "secret"
    fallback = router.get_fallback("a", RoutingRequest())
    assert fallback is not None and fallback.model.model_id == "b"


def test_tampered_request_rejudged_at_route():
    for mutate in (
            lambda q: setattr(q, "task_type", "secret"),
            lambda q: setattr(q, "required_capabilities", ["secret"]),
            lambda q: setattr(q, "context_size", "secret"),
            lambda q: setattr(q, "max_cost", float("nan")),
            lambda q: setattr(q, "max_cost", "secret"),
            lambda q: setattr(q, "min_quality_score", "secret")):
        router = _router(RoutingStrategy.BALANCED)
        request = RoutingRequest()
        mutate(request)
        with pytest.raises(ValueError) as excinfo:
            router.route(request)
        assert "secret" not in str(excinfo.value)
    with pytest.raises(ValueError):
        _router().route("secret")
    with pytest.raises(ValueError):
        _router().get_fallback("a", "secret")


def test_pinned_rule_name_container_never_rides():
    router = _router(RoutingStrategy.BALANCED)
    router.add_rule(SmartRoutingRule(
        name="x", condition=lambda req: True,
        action={"pinned_model": "a",
                "rule_name": {"api_key": "SECRET"}}))
    decision = router.route(RoutingRequest())
    assert decision.model.model_id == "a"
    assert "SECRET" not in decision.reason
    assert decision.metadata["pinned_by"] == "unknown"
