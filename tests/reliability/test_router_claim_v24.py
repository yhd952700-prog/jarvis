"""Route I/J v24: model_gateway router qualification check-then-act.

Probed 2026-12-31 before writing; real gap found and fixed:

SmartRouter._filter_eligible_models only *checked*
``can_send_request()`` and route() then acted on that stale check
without claiming anything. BreakerCore.admit/complete (v23) caps
half-open probes at success_threshold, but the router never called
it: with m1 half-open (cap 3) and m2 closed, 50/50 concurrent
route() calls selected m1 and none fell back to m2; a lone
half-open model also admitted 50/50. The recovering model got the
full thundering herd the breaker exists to prevent.

Fix: qualification is claimed atomically at selection time
(ModelCircuitBreaker.claim -> BreakerCore.admit). A failed claim
(half-open full / just opened) excludes that model and re-selects
the next candidate; pinned rules fall through the same way.
The ticket rides on RoutingDecision.claim and is settled by
record_success/record_failure (decision-specific, or oldest probe
for the legacy model_id-only call) or release_claim on abandon.
Closed breakers stay unlimited. LLM tool-choice/garak remain
NOT_VERIFIED (no real model connected).
"""
from __future__ import annotations

import threading
from collections import Counter

import pytest

from src.model_gateway.model_registry_extended import (
    Capability,
    GatewayModelStatus,
    GatewayModelTier,
    ModelPerformance,
    RegisteredModelExtended,
    TaskType,
)
from src.model_gateway.router import (
    ModelCircuitBreakerState,
    RoutingRequest,
    RoutingStrategy,
    SmartRouter,
    SmartRoutingRule,
)


def _model(model_id: str, bench: float = 0.8) -> RegisteredModelExtended:
    return RegisteredModelExtended(
        model_id=model_id,
        model_name=model_id.upper(),
        provider="testco",
        tier=GatewayModelTier.STANDARD,
        status=GatewayModelStatus.ACTIVE,
        capabilities={Capability.TEXT_GENERATION},
        context_window=8192,
        cost_per_1k_input=0.001,
        cost_per_1k_output=0.002,
        performance=ModelPerformance(avg_latency_ms=500.0),
        benchmarks={TaskType.TEXT_GENERATION.value: bench},
    )


def _request() -> RoutingRequest:
    return RoutingRequest(
        task_type=TaskType.TEXT_GENERATION,
        estimated_input_tokens=1000,
        estimated_output_tokens=500,
    )


def _half_open(router: SmartRouter, model_id: str) -> None:
    router._circuit_breakers[model_id]._core.force_half_open()
    assert router._circuit_breakers[model_id].state \
        is ModelCircuitBreakerState.HALF_OPEN


def _concurrent_routes(router: SmartRouter, n: int = 50) -> Counter:
    results: list = []
    lock = threading.Lock()

    def go() -> None:
        try:
            outcome = router.route(_request()).model.model_id
        except Exception as exc:  # noqa: BLE001 counted, not hidden
            outcome = type(exc).__name__
        with lock:
            results.append(outcome)

    threads = [threading.Thread(target=go) for _ in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert len(results) == n
    return Counter(results)


def test_half_open_probes_capped_excess_falls_back():
    router = SmartRouter([_model("m1"), _model("m2", bench=0.5)])
    _half_open(router, "m1")
    cap = router._circuit_breakers["m1"].success_threshold
    counts = _concurrent_routes(router)
    assert counts["m1"] == cap
    assert counts["m2"] == 50 - cap


def test_lone_half_open_model_rejects_excess():
    router = SmartRouter([_model("only")])
    _half_open(router, "only")
    cap = router._circuit_breakers["only"].success_threshold
    counts = _concurrent_routes(router)
    assert counts["only"] == cap
    assert counts["ValueError"] == 50 - cap


def test_closed_breaker_unlimited_claims():
    router = SmartRouter([_model("c")])
    counts = _concurrent_routes(router)
    assert counts == Counter({"c": 50})


def test_record_success_settles_oldest_probe_and_frees_slot():
    router = SmartRouter([_model("m1"), _model("m2", bench=0.5)])
    _half_open(router, "m1")
    cap = router._circuit_breakers["m1"].success_threshold
    decisions = [router.route(_request()) for _ in range(cap)]
    assert all(d.model.model_id == "m1" for d in decisions)
    assert router.route(_request()).model.model_id == "m2"
    # Legacy model_id-only record settles the oldest probe claim.
    router.record_success("m1")
    assert router.route(_request()).model.model_id == "m1"


def test_probe_successes_close_breaker_via_claims():
    router = SmartRouter([_model("m1")])
    _half_open(router, "m1")
    cap = router._circuit_breakers["m1"].success_threshold
    decisions = [router.route(_request()) for _ in range(cap)]
    for d in decisions:
        router.record_success("m1", decision=d)
    assert router._circuit_breakers["m1"].state \
        is ModelCircuitBreakerState.CLOSED
    counts = _concurrent_routes(router, n=20)
    assert counts == Counter({"m1": 20})


def test_probe_failure_reopens_and_routes_away():
    router = SmartRouter([_model("m1"), _model("m2", bench=0.5)])
    _half_open(router, "m1")
    decision = router.route(_request())
    assert decision.model.model_id == "m1"
    router.record_failure("m1", decision=decision)
    assert router._circuit_breakers["m1"].state \
        is ModelCircuitBreakerState.OPEN
    assert router.route(_request()).model.model_id == "m2"


def test_release_claim_frees_slot_without_counting():
    router = SmartRouter([_model("m1"), _model("m2", bench=0.5)])
    _half_open(router, "m1")
    cap = router._circuit_breakers["m1"].success_threshold
    decisions = [router.route(_request()) for _ in range(cap)]
    assert router.route(_request()).model.model_id == "m2"
    router.release_claim(decisions[0])
    router.release_claim(decisions[0])  # idempotent, no extra slot
    assert router.route(_request()).model.model_id == "m1"
    assert router.route(_request()).model.model_id == "m2"
    cb = router._circuit_breakers["m1"]
    assert cb.success_count == 0
    assert cb.state is ModelCircuitBreakerState.HALF_OPEN


def test_decision_specific_settle_not_oldest():
    router = SmartRouter([_model("m1")])
    _half_open(router, "m1")
    cap = router._circuit_breakers["m1"].success_threshold
    decisions = [router.route(_request()) for _ in range(cap)]
    # Settle the newest first; oldest remains claimable only once.
    router.record_success("m1", decision=decisions[-1])
    router.record_success("m1", decision=decisions[-1])  # no double
    assert router._circuit_breakers["m1"].success_count == 1
    extra = router.route(_request())
    assert extra.model.model_id == "m1"
    with pytest.raises(ValueError, match="No eligible"):
        router.route(_request())


def test_pinned_half_open_full_falls_through():
    router = SmartRouter([_model("m1"), _model("m2", bench=0.5)])
    router.add_rule(SmartRoutingRule(
        name="pin-m1", condition=lambda req: True,
        action={"pinned_model": "m1", "rule_name": "pin-m1"}))
    _half_open(router, "m1")
    cap = router._circuit_breakers["m1"].success_threshold
    picked = [router.route(_request()).model.model_id
              for _ in range(cap + 2)]
    assert picked[:cap] == ["m1"] * cap
    assert picked[cap:] == ["m2", "m2"]


def test_get_fallback_claims_half_open_fallback():
    router = SmartRouter([
        _model("primary"), _model("fb", bench=0.5),
        _model("third", bench=0.1)])
    _half_open(router, "fb")
    cap = router._circuit_breakers["fb"].success_threshold
    picked = []
    for _ in range(cap + 2):
        decision = router.get_fallback("primary", _request())
        assert decision is not None
        picked.append(decision.model.model_id)
    assert picked[:cap] == ["fb"] * cap
    assert picked[cap:] == ["third", "third"]


def test_least_loaded_claim_failure_rolls_back_load():
    router = SmartRouter(
        [_model("m1"), _model("m2", bench=0.5)],
        default_strategy=RoutingStrategy.LEAST_LOADED)
    _half_open(router, "m1")
    cap = router._circuit_breakers["m1"].success_threshold
    for _ in range(30):
        router.route(_request())
    # m1 was selected only for its capped probes; failed claims
    # must not inflate its load counter beyond the claims held.
    assert router._load_counters["m1"] == cap
