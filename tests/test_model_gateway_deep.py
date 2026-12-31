"""Deep tests for src.model_gateway.

Covers:
- ModelRegistryExtended: register/query/compare/best-for-task
- SmartRouter: routing strategies, rules, circuit breaker, fallback
"""

import time

import pytest

from src.model_gateway.router import (
    ModelCircuitBreaker,
    ModelCircuitBreakerState,
    SmartRoutingRule,
    RoutingStrategy,
    RoutingRequest,
    SmartRouter,
)
from src.model_gateway.model_registry_extended import (
    Capability,
    ModelPerformance,
    ModelRegistryExtended,
    GatewayModelStatus,
    GatewayModelTier,
    RegisteredModelExtended,
    TaskType,
)


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------


def make_model(
    model_id: str,
    *,
    tier: GatewayModelTier = GatewayModelTier.STANDARD,
    status: GatewayModelStatus = GatewayModelStatus.ACTIVE,
    capabilities=None,
    cost_in: float = 0.001,
    cost_out: float = 0.002,
    latency: float = 500.0,
    context_window: int = 8192,
    benchmarks=None,
    provider: str = "testco",
) -> RegisteredModelExtended:
    perf = ModelPerformance(avg_latency_ms=latency)
    return RegisteredModelExtended(
        model_id=model_id,
        model_name=model_id.upper(),
        provider=provider,
        tier=tier,
        status=status,
        capabilities=capabilities if capabilities is not None else {Capability.TEXT_GENERATION},
        context_window=context_window,
        cost_per_1k_input=cost_in,
        cost_per_1k_output=cost_out,
        performance=perf,
        benchmarks=benchmarks or {TaskType.TEXT_GENERATION.value: 0.8},
    )


def make_request(**kwargs) -> RoutingRequest:
    defaults = dict(
        task_type=TaskType.TEXT_GENERATION,
        estimated_input_tokens=1000,
        estimated_output_tokens=500,
    )
    defaults.update(kwargs)
    return RoutingRequest(**defaults)


# ----------------------------------------------------------------------
# Model registry
# ----------------------------------------------------------------------


class TestModelRegistryExtended:
    def test_register_and_get(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("m1"))
        assert reg.get("m1").model_name == "M1"
        assert "m1" in reg
        assert len(reg) == 1

    def test_unregister(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("m1"))
        reg.unregister("m1")
        assert reg.get("m1") is None
        assert len(reg) == 0

    def test_update_replaces_model(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("m1", provider="old"))
        reg.update(make_model("m1", provider="new"))
        assert reg.get("m1").provider == "new"
        assert len(reg) == 1

    def test_list_all(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("a"))
        reg.register(make_model("b"))
        assert {m.model_id for m in reg.list_all()} == {"a", "b"}

    def test_filter_by_capability(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("text", capabilities={Capability.TEXT_GENERATION}))
        reg.register(make_model("vision", capabilities={Capability.VISION}))
        result = reg.filter_by_capability(Capability.VISION)
        assert [m.model_id for m in result] == ["vision"]

    def test_filter_by_tier_and_status(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("eco", tier=GatewayModelTier.ECONOMY))
        reg.register(make_model("prem", tier=GatewayModelTier.PREMIUM))
        reg.register(make_model("dep", status=GatewayModelStatus.DEPRECATED))
        assert [m.model_id for m in reg.filter_by_tier(GatewayModelTier.PREMIUM)] == ["prem"]
        assert [m.model_id for m in reg.filter_by_status(GatewayModelStatus.DEPRECATED)] == ["dep"]

    def test_filter_by_provider(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("o1", provider="openai"))
        reg.register(make_model("a1", provider="anthropic"))
        assert [m.model_id for m in reg.filter_by_provider("openai")] == ["o1"]

    def test_query_multiple_criteria(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("m1", tier=GatewayModelTier.ECONOMY, cost_in=0.0001, cost_out=0.0002))
        reg.register(make_model("m2", tier=GatewayModelTier.PREMIUM, cost_in=0.01, cost_out=0.02))
        result = reg.query(tier=GatewayModelTier.ECONOMY)
        assert [m.model_id for m in result] == ["m1"]

    def test_compare_models(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("m1", cost_in=0.001))
        reg.register(make_model("m2", cost_in=0.005))
        comparison = reg.compare(["m1", "m2"])
        assert set(comparison.keys()) == {"m1", "m2"}
        assert comparison["m1"]["cost_per_1k_input"] == 0.001

    def test_get_best_for_task(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("weak", benchmarks={TaskType.TEXT_GENERATION.value: 0.5}))
        reg.register(make_model("strong", benchmarks={TaskType.TEXT_GENERATION.value: 0.95}))
        best = reg.get_best_for_task(TaskType.TEXT_GENERATION)
        assert best is not None and best.model_id == "strong"

    def test_get_stats(self):
        reg = ModelRegistryExtended()
        reg.register(make_model("m1", tier=GatewayModelTier.ECONOMY))
        reg.register(make_model("m2", tier=GatewayModelTier.PREMIUM))
        stats = reg.get_stats()
        assert stats["total_models"] == 2

    def test_model_to_dict_from_dict_roundtrip(self):
        model = make_model("m1", capabilities={Capability.TEXT_GENERATION, Capability.VISION})
        data = model.to_dict()
        restored = RegisteredModelExtended.from_dict(data)
        assert restored.model_id == "m1"
        assert Capability.VISION in restored.capabilities
        assert restored.tier == model.tier

    def test_model_estimate_cost(self):
        model = make_model("m1", cost_in=0.002, cost_out=0.004)
        cost = model.estimate_cost(2000, 1000)
        assert cost == pytest.approx(0.004 + 0.004)


# ----------------------------------------------------------------------
# Smart router
# ----------------------------------------------------------------------


class TestSmartRouter:
    def test_cost_optimized_picks_cheapest(self):
        router = SmartRouter(default_strategy=RoutingStrategy.COST_OPTIMIZED)
        router.add_model(make_model("cheap", cost_in=0.0001, cost_out=0.0002, tier=GatewayModelTier.ECONOMY))
        router.add_model(make_model("expensive", cost_in=0.05, cost_out=0.1, tier=GatewayModelTier.PREMIUM))
        decision = router.route(make_request())
        assert decision.model.model_id == "cheap"
        assert decision.strategy == RoutingStrategy.COST_OPTIMIZED
        assert decision.estimated_cost > 0

    def test_latency_optimized_picks_fastest(self):
        router = SmartRouter(default_strategy=RoutingStrategy.LATENCY_OPTIMIZED)
        router.add_model(make_model("slow", latency=3000.0))
        router.add_model(make_model("fast", latency=100.0))
        decision = router.route(make_request())
        assert decision.model.model_id == "fast"
        assert decision.estimated_latency_ms > 0

    def test_quality_optimized_picks_best_benchmark(self):
        router = SmartRouter(default_strategy=RoutingStrategy.QUALITY_OPTIMIZED)
        router.add_model(make_model("lowq", benchmarks={TaskType.TEXT_GENERATION.value: 0.4}))
        router.add_model(make_model("highq", benchmarks={TaskType.TEXT_GENERATION.value: 0.99}))
        decision = router.route(make_request())
        assert decision.model.model_id == "highq"

    def test_balanced_returns_decision_with_fallbacks(self):
        router = SmartRouter(default_strategy=RoutingStrategy.BALANCED)
        for i in range(3):
            router.add_model(make_model(f"m{i}", cost_in=0.001 * (i + 1)))
        decision = router.route(make_request())
        assert decision.model is not None
        assert len(decision.fallback_models) >= 1
        assert decision.reason

    def test_round_robin_cycles_models(self):
        router = SmartRouter(default_strategy=RoutingStrategy.ROUND_ROBIN)
        router.add_model(make_model("m1"))
        router.add_model(make_model("m2"))
        first = router.route(make_request()).model.model_id
        second = router.route(make_request()).model.model_id
        third = router.route(make_request()).model.model_id
        assert first != second
        assert third == first

    def test_least_loaded_balances_load(self):
        router = SmartRouter(default_strategy=RoutingStrategy.LEAST_LOADED)
        router.add_model(make_model("m1"))
        router.add_model(make_model("m2"))
        picks = {router.route(make_request()).model.model_id for _ in range(2)}
        assert picks == {"m1", "m2"}

    def test_no_eligible_models_raises(self):
        router = SmartRouter()
        router.add_model(make_model("m1", capabilities={Capability.VISION}))
        with pytest.raises(ValueError):
            router.route(make_request(required_capabilities={Capability.CODE_GENERATION}))

    def test_max_cost_filters_expensive(self):
        router = SmartRouter(default_strategy=RoutingStrategy.COST_OPTIMIZED)
        router.add_model(make_model("expensive", cost_in=1.0, cost_out=1.0))
        router.add_model(make_model("cheap", cost_in=0.0001, cost_out=0.0001))
        decision = router.route(make_request(max_cost=0.001))
        assert decision.model.model_id == "cheap"

    def test_min_quality_filters_low_benchmark(self):
        router = SmartRouter()
        router.add_model(make_model("lowq", benchmarks={TaskType.TEXT_GENERATION.value: 0.3}))
        router.add_model(make_model("highq", benchmarks={TaskType.TEXT_GENERATION.value: 0.9}))
        decision = router.route(make_request(min_quality_score=0.8))
        assert decision.model.model_id == "highq"

    def test_context_window_filter(self):
        router = SmartRouter()
        router.add_model(make_model("smallctx", context_window=1024))
        router.add_model(make_model("bigctx", context_window=128000))
        decision = router.route(make_request(context_size=60000))
        assert decision.model.model_id == "bigctx"

    def test_inactive_model_excluded(self):
        router = SmartRouter()
        router.add_model(make_model("dep", status=GatewayModelStatus.DEPRECATED))
        router.add_model(make_model("act", status=GatewayModelStatus.ACTIVE))
        decision = router.route(make_request())
        assert decision.model.model_id == "act"

    def test_rule_pins_model(self):
        router = SmartRouter()
        router.add_model(make_model("m1"))
        router.add_model(make_model("pinned"))
        router.add_rule(SmartRoutingRule(
            name="pin-vip",
            condition=lambda req: req.user_id == "vip",
            action={"pinned_model": "pinned"},
            priority=10,
        ))
        decision = router.route(make_request(user_id="vip"))
        assert decision.model.model_id == "pinned"
        assert decision.confidence == 1.0

    def test_rule_overrides_strategy(self):
        router = SmartRouter(default_strategy=RoutingStrategy.BALANCED)
        router.add_model(make_model("cheap", cost_in=0.0001, cost_out=0.0001))
        router.add_model(make_model("expensive", cost_in=0.05, cost_out=0.05))
        router.add_rule(SmartRoutingRule(
            name="cheap-for-bulk",
            condition=lambda req: True,
            action={"strategy": RoutingStrategy.COST_OPTIMIZED.value},
        ))
        decision = router.route(make_request())
        assert decision.model.model_id == "cheap"

    def test_remove_rule(self):
        router = SmartRouter()
        router.add_model(make_model("m1"))
        router.add_rule(SmartRoutingRule(name="r1", condition=lambda r: True, action={}))
        router.remove_rule("r1")
        assert all(r.name != "r1" for r in router._rules)

    def test_circuit_breaker_opens_after_failures(self):
        router = SmartRouter()
        router.add_model(make_model("flaky"))
        for _ in range(5):
            router.record_failure("flaky")
        with pytest.raises(ValueError):
            router.route(make_request())

    def test_circuit_breaker_recovers(self):
        cb = ModelCircuitBreaker(model_id="m", failure_threshold=2, success_threshold=1, reset_timeout=0.01)
        cb.record_failure()
        cb.record_failure()
        assert cb.state == ModelCircuitBreakerState.OPEN
        assert not cb.can_send_request()
        time.sleep(0.02)
        assert cb.can_send_request()  # half-open
        cb.record_success()
        assert cb.state == ModelCircuitBreakerState.CLOSED

    def test_record_success_resets(self):
        router = SmartRouter()
        router.add_model(make_model("m1"))
        router.record_failure("m1")
        router.record_success("m1")
        decision = router.route(make_request())
        assert decision.model.model_id == "m1"

    def test_get_fallback(self):
        router = SmartRouter()
        router.add_model(make_model("primary"))
        router.add_model(make_model("backup"))
        fallback = router.get_fallback("primary", make_request())
        assert fallback is not None
        assert fallback.model.model_id == "backup"

    def test_add_remove_model(self):
        router = SmartRouter()
        router.add_model(make_model("m1"))
        assert router.get_model("m1") is not None
        router.remove_model("m1")
        assert router.get_model("m1") is None
        assert router.list_models() == []

    def test_get_stats(self):
        router = SmartRouter()
        router.add_model(make_model("m1"))
        router.route(make_request())
        stats = router.get_stats()
        assert stats["total_models"] == 1
        assert stats["active_models"] == 1




