"""Circuit-check guards (20261226). docs/CIRCUIT-CHECK-20261226.md"""
import pytest

from src.common.circuit_breaking import BreakerCore, breaker_snapshot
from src.model_gateway.router import ModelCircuitBreaker as RouterBreaker
from src.model_gateway.router import ModelCircuitBreakerState as RouterState
from src.resilience.circuit_breaker import (
    CircuitBreaker, CircuitBreakerConfig, CircuitBreakerMetrics,
    register_state_listener,
)


def test_core_config_bounds_and_identity():
    for kw in ({"name": ["x"]}, {"name": "a\nb"}, {"name": "x" * 600},
               {"name": "  "}, {"fail_max": 1001},
               {"success_threshold": 1001}, {"reset_timeout": 86401},
               {"reset_timeout": float("inf")},
               {"on_state_change": "x"},
               {"expected_exceptions": (KeyboardInterrupt,)},
               {"expected_exceptions": (SystemExit,)},
               {"expected_exceptions": [ValueError]}):
        with pytest.raises(ValueError):
            BreakerCore(**kw)
    assert BreakerCore(name=" svc ").name == "svc"


def test_noncallable_does_not_count_as_failure():
    core = BreakerCore(fail_max=1, name="nc-core")
    with pytest.raises(TypeError):
        core.call("nope")
    assert core.fail_counter == 0 and core.state == "closed"
    cb = CircuitBreaker(failure_threshold=1, name="nc-shell")
    with pytest.raises(TypeError):
        cb.call(None)
    assert cb.metrics.total_calls == 0 and cb.metrics.failure_calls == 0


def test_resilience_config_copy_and_listener_registry():
    with pytest.raises(ValueError):
        CircuitBreaker(name=["a"])
    with pytest.raises(ValueError):
        CircuitBreaker(expected_exceptions=())
    with pytest.raises(ValueError):
        CircuitBreakerConfig(failure_threshold=1001)
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=30, name="cfg")
    cfg = cb.config
    cfg.failure_threshold = 999
    cfg.recovery_timeout = "x"
    assert cb.config.failure_threshold == 2
    assert "Retry after: 30.0s" in str(cb._open_error())
    with pytest.raises((TypeError, ValueError)):
        register_state_listener("x")
    seen = []
    fn = lambda event: seen.append(event)  # noqa: E731
    register_state_listener(fn)
    register_state_listener(fn)
    cb2 = CircuitBreaker(failure_threshold=1, name="listener-once")
    with pytest.raises(ValueError):
        cb2.call(lambda: (_ for _ in ()).throw(ValueError()))
    assert [e for e in seen if e["name"] == "listener-once"].__len__() == 1


def test_metrics_shape_cleaned():
    m = CircuitBreakerMetrics(total_calls="x", success_calls=-1,
                              failure_calls=True, last_failure_time=float("inf"))
    assert (m.total_calls, m.success_calls, m.failure_calls) == (0, 0, 0)
    assert m.last_failure_time is None
    cb = CircuitBreaker(name="metrics-clean")
    cb._metrics.total_calls = "x"
    assert cb.metrics.total_calls == 0


def test_router_restore_shape_and_partial_count():
    for kw in ({"model_id": ["m"]}, {"model_id": "m", "state": "OPEN"},
               {"model_id": "m", "failure_count": "x"},
               {"model_id": "m", "failure_count": -1},
               {"model_id": "m", "success_count": True},
               {"model_id": "m", "last_failure_time": "x"},
               {"model_id": "m", "last_success_time": float("nan")}):
        with pytest.raises(ValueError):
            RouterBreaker(**kw)
    partial = RouterBreaker(model_id="m", failure_count=3, failure_threshold=5)
    assert partial.failure_count == 3
    assert partial.state == RouterState.CLOSED
    half = RouterBreaker(model_id="m", state=RouterState.HALF_OPEN,
                         success_threshold=3, success_count=1)
    assert half.state == RouterState.HALF_OPEN
    assert half.success_count == 1


def test_shell_setters_and_snapshot_sanitize():
    r = RouterBreaker(model_id="m", failure_threshold=2)
    r.record_failure()
    for assign in (lambda: setattr(r, "state", "OPEN"),
                   lambda: setattr(r, "failure_count", False),
                   lambda: setattr(r, "failure_count", "x"),
                   lambda: setattr(r, "success_count", "x")):
        with pytest.raises(ValueError):
            assign()
    assert r.failure_count == 1  # False did not reset
    r.failure_count = 5  # legacy valid-int no-op contract retained
    assert r.failure_count == 1
    r.state = RouterState.HALF_OPEN
    assert r.state == RouterState.HALF_OPEN
    core = BreakerCore(fail_max=1, name="snap-clean")
    core.record_failure()
    core.name = ["bad"]
    snap = breaker_snapshot()
    assert all(isinstance(n, str) and "\n" not in n for n in snap["open_names"])
    assert "['bad']" not in snap["open_names"]
