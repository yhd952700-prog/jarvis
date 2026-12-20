"""pybreaker 熔断 + limits 限流计数唯一权威差分/等价负测（trigger 分片A）。

保留契约：阈值跳闸、冷却后半开、半开成功阈值关闭、半开失败重开、
expected_exceptions 才计数、原异常透传、监听事件、限流 burst/窗口/
remaining/reset、fail-closed 非法参数。
语义迁移（登记）：token bucket 连续补充 -> limits moving window
（burst=capacity、窗口=capacity/rate，令牌在窗口到期时返回而非逐秒
滴入）；熔断 closed 成功清零连续失败（router/LB 旧递减改为清零）。
"""

import time

import pytest

from src.common.circuit_breaking import BreakerCore, BreakerUnavailable
from src.common.rate_counting import RateCounter, RateCountingError


def _fail(exc):
    raise exc


class TestBreakerCore:
    def test_trips_after_threshold_and_rejects(self):
        cb = BreakerCore(fail_max=2, reset_timeout=30, name="t1")
        for _ in range(2):
            with pytest.raises(ValueError):
                cb.call(_fail, ValueError("x"))
        assert cb.state == "open"
        with pytest.raises(BreakerUnavailable):
            cb.call(lambda: 1)

    def test_success_resets_consecutive_failures(self):
        cb = BreakerCore(fail_max=2, reset_timeout=30, name="t2")
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("x"))
        assert cb.call(lambda: 7) == 7
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("y"))
        assert cb.state == "closed"
        assert cb.fail_counter == 1

    def test_half_open_success_threshold(self):
        cb = BreakerCore(fail_max=1, reset_timeout=0.05, success_threshold=2, name="t3")
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("x"))
        time.sleep(0.06)
        assert cb.state == "half_open"
        assert cb.call(lambda: 1) == 1
        assert cb.state == "half_open"
        assert cb.call(lambda: 2) == 2
        assert cb.state == "closed"

    def test_half_open_failure_reopens(self):
        cb = BreakerCore(fail_max=1, reset_timeout=0.05, name="t4")
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("x"))
        time.sleep(0.06)
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("y"))
        assert cb.state == "open"

    def test_expected_exceptions_only(self):
        cb = BreakerCore(fail_max=1, reset_timeout=30,
                         expected_exceptions=(ValueError,), name="t5")
        with pytest.raises(TypeError):
            cb.call(_fail, TypeError("no"))
        assert cb.state == "closed" and cb.fail_counter == 0
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("yes"))
        assert cb.state == "open"

    def test_original_exception_propagates_on_trip(self):
        cb = BreakerCore(fail_max=1, reset_timeout=30, name="t6")
        with pytest.raises(KeyError):
            cb.call(_fail, KeyError("orig"))

    @pytest.mark.parametrize("kw", [
        {"fail_max": 0}, {"fail_max": True}, {"fail_max": 1.5},
        {"reset_timeout": 0}, {"reset_timeout": -1},
        {"success_threshold": 0}, {"expected_exceptions": ()},
        {"expected_exceptions": (int,)},
    ])
    def test_invalid_config_fail_closed(self, kw):
        with pytest.raises(ValueError):
            BreakerCore(**kw)

    def test_record_success_failure_shell(self):
        cb = BreakerCore(fail_max=2, reset_timeout=0.05, success_threshold=1, name="t7")
        assert cb.can_execute() is True
        cb.record_failure()
        assert cb.state == "closed"
        cb.record_failure()
        assert cb.state == "open" and cb.can_execute() is False
        time.sleep(0.06)
        assert cb.can_execute() is True
        cb.record_success()
        assert cb.state == "closed"

    def test_state_change_listener(self):
        events = []
        cb = BreakerCore(fail_max=1, reset_timeout=30, name="t8",
                         on_state_change=lambda old, new: events.append((old, new)))
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("x"))
        assert ("closed", "open") in events

    def test_reset_closes(self):
        cb = BreakerCore(fail_max=1, reset_timeout=30, name="t9")
        with pytest.raises(ValueError):
            cb.call(_fail, ValueError("x"))
        cb.reset()
        assert cb.state == "closed" and cb.call(lambda: 3) == 3


class TestResilienceShell:
    def test_contract_preserved(self):
        from src.resilience.circuit_breaker import (
            CircuitBreaker, CircuitOpenError, CircuitState,
        )
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=30, name="svc")
        assert cb.state == CircuitState.CLOSED
        for _ in range(2):
            with pytest.raises(ValueError):
                cb.call(_fail, ValueError("x"))
        assert cb.state == CircuitState.OPEN
        with pytest.raises(CircuitOpenError):
            cb.call(lambda: 1)
        m = cb.metrics
        assert m.failure_calls == 2 and m.rejected_calls == 1
        assert m.state_changes >= 1
        cb.reset()
        assert cb.state == CircuitState.CLOSED

    def test_context_manager_and_decorator(self):
        from src.resilience.circuit_breaker import CircuitBreaker, CircuitOpenError
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=30, name="ctx")

        @cb
        def ok():
            return 5
        assert ok() == 5
        with pytest.raises(ValueError):
            with cb:
                raise ValueError("boom")
        with pytest.raises(CircuitOpenError):
            with cb:
                pass


class TestRateCounter:
    def test_token_bucket_burst_then_reject(self):
        rc = RateCounter()
        results = [rc.hit_bucket("k", capacity=3, refill_rate=0.01) for _ in range(4)]
        assert [r.allowed for r in results] == [True, True, True, False]
        assert results[0].remaining == 2
        assert results[-1].remaining == 0
        assert results[-1].reset_time > time.time()
        assert results[-1].limit == 3

    def test_token_bucket_window_returns_tokens(self):
        rc = RateCounter()
        assert rc.hit_bucket("k", capacity=2, refill_rate=20).allowed
        assert rc.hit_bucket("k", capacity=2, refill_rate=20).allowed
        assert not rc.hit_bucket("k", capacity=2, refill_rate=20).allowed
        time.sleep(0.12)
        assert rc.hit_bucket("k", capacity=2, refill_rate=20).allowed

    def test_keys_isolated(self):
        rc = RateCounter()
        assert rc.hit_bucket("a", capacity=1, refill_rate=0.01).allowed
        assert not rc.hit_bucket("a", capacity=1, refill_rate=0.01).allowed
        assert rc.hit_bucket("b", capacity=1, refill_rate=0.01).allowed

    def test_cost(self):
        rc = RateCounter()
        r = rc.hit_bucket("k", capacity=5, refill_rate=0.01, cost=3)
        assert r.allowed and r.remaining == 2
        assert not rc.hit_bucket("k", capacity=5, refill_rate=0.01, cost=3).allowed
        assert rc.hit_bucket("k", capacity=5, refill_rate=0.01, cost=2).allowed

    def test_moving_window(self):
        rc = RateCounter()
        assert [rc.hit_moving("k", limit=2, window_seconds=60).allowed
                for _ in range(3)] == [True, True, False]

    def test_fixed_window(self):
        rc = RateCounter()
        assert [rc.hit_fixed("k", limit=2, window_seconds=60).allowed
                for _ in range(3)] == [True, True, False]

    def test_stats_and_clear(self):
        rc = RateCounter()
        rc.hit_bucket("k", capacity=4, refill_rate=0.01)
        assert rc.bucket_remaining("k", capacity=4, refill_rate=0.01) == 3
        rc.clear_bucket("k", capacity=4, refill_rate=0.01)
        assert rc.bucket_remaining("k", capacity=4, refill_rate=0.01) == 4

    @pytest.mark.parametrize("kw", [
        {"capacity": 0, "refill_rate": 1}, {"capacity": -1, "refill_rate": 1},
        {"capacity": True, "refill_rate": 1}, {"capacity": 3, "refill_rate": 0},
        {"capacity": 3, "refill_rate": -1},
        {"capacity": 3, "refill_rate": float("inf")},
        {"capacity": 3, "refill_rate": 1, "cost": 0},
        {"capacity": 3, "refill_rate": 1, "cost": -1},
    ])
    def test_invalid_bucket_fail_closed(self, kw):
        with pytest.raises(RateCountingError):
            RateCounter().hit_bucket("k", **kw)

    @pytest.mark.parametrize("fn,kw", [
        ("hit_moving", {"limit": 0, "window_seconds": 60}),
        ("hit_moving", {"limit": 2, "window_seconds": 0}),
        ("hit_fixed", {"limit": True, "window_seconds": 60}),
        ("hit_fixed", {"limit": 2, "window_seconds": -5}),
    ])
    def test_invalid_window_fail_closed(self, fn, kw):
        with pytest.raises(RateCountingError):
            getattr(RateCounter(), fn)("k", **kw)

    def test_empty_key_fail_closed(self):
        with pytest.raises(RateCountingError):
            RateCounter().hit_bucket("", capacity=1, refill_rate=1)


class TestRateShells:
    def test_gateway_token_bucket_shell(self):
        from src.gateway.rate_limiter import TokenBucket
        bucket = TokenBucket(capacity=2, refill_rate=0.01)
        assert bucket.try_consume(1)[0] is True
        assert bucket.try_consume(1)[0] is True
        allowed, info = bucket.try_consume(1)
        assert allowed is False
        assert info["limit"] == 2 and info["remaining"] == 0
        assert info["reset"] > time.time()
        assert bucket.tokens == 0.0

    def test_security_manager_strategies(self):
        from src.security.rate_limit import RateLimitManager, RateLimitStrategy
        mgr = RateLimitManager()
        for strategy in RateLimitStrategy:
            results = [mgr.check(f"k-{strategy.value}", limit=2, window=60,
                                 strategy=strategy) for _ in range(3)]
            assert [r.allowed for r in results] == [True, True, False], strategy
            assert results[0].remaining == 1
        mgr.reset("k-token_bucket")
        assert mgr.check("k-token_bucket", limit=2, window=60).allowed

    def test_resilience_limiter_shell(self):
        from src.resilience.rate_limiter import TokenBucketRateLimiter
        rl = TokenBucketRateLimiter(rate=1, burst_capacity=2)
        assert rl.available_tokens == 2.0
        assert rl.try_acquire() is True
        assert rl.try_acquire() is True
        assert rl.try_acquire() is False
        assert rl.metrics.rejected_requests == 1
        rl.reset()
        assert rl.available_tokens == 2.0
        assert rl.try_acquire() is True
