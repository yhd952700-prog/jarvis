"""Ratelimit-check guards (20261227). docs/RATELIMIT-CHECK-20261227.md

Residual shapes only: rate_counting counting authority +
resilience rate_limiter shell. Prior sweeps judged middleware/
security/throttle/integrations/computer/gateway-config surfaces.
"""
import pytest

from src.common.rate_counting import RateCounter, RateCountingError


def test_namespace_judged_no_secret_repr():
    for bad in ({"api_key": "SECRET123"}, ["x"], None, "", "a\nb",
                "n" * 10000, 123):
        with pytest.raises(RateCountingError):
            RateCounter(namespace=bad)


def test_key_bounded_single_line():
    counter = RateCounter(namespace="jarvis-test")
    for bad in ("k" * 10000, "a\nSECRET", "", None, {"x": 1}, 123):
        with pytest.raises(RateCountingError):
            counter.hit_moving(bad, limit=5, window_seconds=60)
    hit = counter.hit_moving("user:1", limit=5, window_seconds=60)
    assert hit.allowed is True and hit.remaining == 4.0


def test_astronomical_params_fail_closed_not_overflow():
    counter = RateCounter(namespace="jarvis-test")
    calls = [
        lambda: counter.hit_moving("k", limit=10 ** 400,
                                   window_seconds=60),
        lambda: counter.hit_moving("k", limit=5,
                                   window_seconds=1e308),
        lambda: counter.hit_fixed("k", limit=10 ** 18,
                                  window_seconds=60),
        lambda: counter.hit_bucket("k", capacity=1e308,
                                  refill_rate=1e-308),
        lambda: counter.hit_bucket("k", capacity=1e18,
                                  refill_rate=1.0),
        lambda: counter.hit_moving("k", limit=5, window_seconds=60,
                                   cost=10 ** 400),
    ]
    for call in calls:
        with pytest.raises(RateCountingError):
            call()


def test_clear_pattern_judged():
    counter = RateCounter(namespace="jarvis-test")
    counter.hit_moving("user:1", limit=5, window_seconds=60)
    for bad in ({"x": 1}, None, "", "a\nb", "*" * 10000, 123):
        with pytest.raises(RateCountingError):
            counter.clear_pattern(bad)
    assert counter.clear_pattern("user:*") == 1


def test_mutated_resilience_config_rejudged_at_use():
    from src.resilience.rate_limiter import TokenBucketRateLimiter

    limiter = TokenBucketRateLimiter(rate=10, burst_capacity=10,
                                     name="probe")
    limiter._config.rate = 10 ** 18
    limiter._config.unit = "junk"
    with pytest.raises(ValueError):
        limiter.try_acquire()

    limiter2 = TokenBucketRateLimiter(rate=10, burst_capacity=10,
                                      name="probe2")
    limiter2._config.burst_capacity = float("inf")
    with pytest.raises(ValueError):
        limiter2.try_acquire()
