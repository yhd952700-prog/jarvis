"""Resilience-check-b guards (20261227).

docs/RESILIENCE-CHECK-B-20261227.md
"""
import functools

import pytest

from src.common import resilience_value as rv
from src.resilience.bulkhead import Bulkhead, BulkheadFullError
from src.resilience.circuit_breaker import (
    CircuitOpenError, register_state_listener)
from src.resilience.fallback import DegradationChain, FallbackHandler
from src.resilience.rate_limiter import RateLimitExceededError
from src.resilience.retry import MaxRetriesExceededError, Retry


async def _async_ok():
    return 42


async def _async_boom():
    raise ValueError("async fail")


class _AsyncCallable:
    async def __call__(self):
        return 42


def _fail():
    raise ValueError("boom")


def test_async_targets_rejected_not_fake_success():
    # Authority: async / partial-async / async-__call__ all refused.
    for target in (_async_ok, functools.partial(_async_ok),
                   _AsyncCallable()):
        with pytest.raises(TypeError):
            rv.callable_func(target, "target")
    with pytest.raises(TypeError):
        rv.callable_list([_async_ok], "fallbacks")
    with pytest.raises((TypeError, ValueError)):
        rv.callable_or_none(_async_ok, "condition")
    # Fallback: primary/fallback/decorator wiring errors, not counted.
    handler = FallbackHandler(fallbacks=[lambda: "fb"])
    with pytest.raises(TypeError):
        handler.call(_async_boom)
    assert handler.metrics.total_calls == 0
    with pytest.raises(TypeError):
        FallbackHandler(fallbacks=[_async_ok])
    with pytest.raises(TypeError):
        handler.add_fallback(_async_ok)
    with pytest.raises(TypeError):
        handler(42)
    with pytest.raises(TypeError):
        handler(_async_ok)
    # Degradation level handler.
    chain = DegradationChain()
    with pytest.raises(TypeError):
        chain.add_level("full", _async_boom)
    # Retry target + condition.
    retry = Retry(max_retries=2, base_delay=0.01)
    with pytest.raises(TypeError):
        retry.call(_async_boom)
    assert retry.stats.total_calls == 0
    with pytest.raises((TypeError, ValueError)):
        Retry(retry_condition=_async_ok)
    with pytest.raises(TypeError):
        retry(_async_ok)
    # Bulkhead target/decorator: no slot consumed, no fake completion.
    bulkhead = Bulkhead(max_concurrent=1)
    with pytest.raises(TypeError):
        bulkhead.call(_async_ok)
    with pytest.raises(TypeError):
        bulkhead(_async_ok)
    assert bulkhead.active_count == 0
    assert bulkhead.metrics.total_calls == 0
    # State listener.
    with pytest.raises((TypeError, ValueError)):
        register_state_listener(_async_ok)


def test_sync_returning_coroutine_not_fake_success():
    def returns_coro():
        return _async_boom()

    handler = FallbackHandler(fallbacks=[lambda: "fb"],
                              default_value="d")
    with pytest.raises(TypeError):
        handler.call(returns_coro)
    assert handler.metrics.primary_successes == 0
    # Async-shaped fallback result: closed, chain continues to default.
    handler2 = FallbackHandler(fallbacks=[returns_coro],
                               default_value="d")
    assert handler2.call(_fail).value == "d"
    chain = DegradationChain()
    chain.add_level("full", returns_coro)
    chain.add_level("low", lambda: "low")
    result = chain.execute()
    assert result.value == "low" and chain.current_level == "low"
    retry = Retry(max_retries=2, base_delay=0.01)
    with pytest.raises(TypeError):
        retry.call(returns_coro)
    assert retry.stats.total_successes == 0
    bulkhead = Bulkhead(max_concurrent=1)
    with pytest.raises(TypeError):
        bulkhead.call(returns_coro)
    assert bulkhead.active_count == 0
    assert bulkhead.metrics.completed_calls == 0
    # Retry condition returning a coroutine: closed, reads not-True.
    retry2 = Retry(max_retries=2, base_delay=0.01,
                   retry_condition=lambda exc: _async_ok())
    with pytest.raises(MaxRetriesExceededError):
        retry2.call(_fail)
    assert retry2.stats.total_retries == 0


def test_error_constructors_judged_no_repr_secret():
    for err in (
            BulkheadFullError(name=["SECRET"],
                              message={"k": "SECRET"}),
            CircuitOpenError(name=["SECRET"],
                             message={"k": "SECRET"}),
            RateLimitExceededError(name=["SECRET"],
                                   message={"k": "SECRET"})):
        assert "SECRET" not in str(err)
        assert isinstance(err.name, str) and err.name
    err = MaxRetriesExceededError(message=["SECRET"], attempts="x",
                                 last_exception="SECRET")
    assert "SECRET" not in str(err)
    assert err.attempts == 0 and err.last_exception is None
    # Legitimate shapes keep the established contract.
    assert BulkheadFullError(
        name="pool", message="pool full").name == "pool"
    assert "pool full" in str(BulkheadFullError(
        name="pool", message="pool full"))
    real = ValueError("boom")
    err = MaxRetriesExceededError(attempts=3, last_exception=real)
    assert err.attempts == 3 and err.last_exception is real
    assert "Max retries (3)" in str(err)
