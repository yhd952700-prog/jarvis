"""Resilience-check guards (20261226). docs/RESILIENCE-CHECK-20261226.md"""
import pytest

from src.resilience.bulkhead import Bulkhead, BulkheadRegistry
from src.resilience.fallback import (
    DegradationChain, FallbackHandler, FallbackResult,
)
from src.resilience.rate_limiter import TokenBucketRateLimiter, rate_limited
from src.resilience.retry import Retry


def _fail():
    raise ValueError("boom")


def test_fallback_config_judgement():
    for kw in ({"use_cache": "false"}, {"cache_ttl": float("nan")},
               {"cache_ttl": float("inf")}, {"cache_ttl": -1},
               {"cache_ttl": "x"}, {"cache_max_entries": "x"},
               {"cache_max_entries": 10 ** 18},
               {"cache_max_entries": True},
               {"fallbacks": "abc"}, {"fallbacks": [42]},
               {"catch_exceptions": "x"}, {"catch_exceptions": ()},
               {"catch_exceptions": (KeyboardInterrupt,)},
               {"name": ["a"]}, {"name": "a\nb"}):
        with pytest.raises((TypeError, ValueError)):
            FallbackHandler(**kw)
    # bare exception class / bare callable normalise, not crash later
    h = FallbackHandler(fallbacks=lambda: "fb",
                        catch_exceptions=ValueError, default_value="d")
    assert h.call(_fail).value == "fb"
    with pytest.raises(TypeError):
        h.add_fallback(42)
    with pytest.raises(TypeError):
        h.call(42)
    assert h.metrics.total_calls == 1  # noncallable not counted/masked


def test_fallback_cache_none_and_bounded_key():
    h = FallbackHandler(use_cache=True, cache_ttl=60, default_value="d")
    state = {"fail": False}

    def primary():
        if state["fail"]:
            raise ValueError("boom")
        return None
    assert h.call(primary).source == "primary"
    state["fail"] = True
    r = h.call(primary)
    assert r.source == "cached" and r.value is None
    assert h.metrics.cache_hits == 1
    assert len(h._cache_key(lambda x: x, ("x" * 100000,), {})) <= 128
    # external list mutation does not widen the chain
    fbs = [lambda: "one"]
    h2 = FallbackHandler(fallbacks=fbs, default_value="d")
    fbs.append(lambda: "two")
    assert len(h2._fallbacks) == 1


def test_degradation_chain_judgement():
    c = DegradationChain(name="chain")
    c.add_level("full", lambda: "ok", "Full")
    for args in ((["x"], lambda: 1), ("full", lambda: 1),
                 ("reduced", 42), ("reduced", lambda: 1, ["d"])):
        with pytest.raises((TypeError, ValueError)):
            c.add_level(*args)
    assert c.execute().value == "ok" and c.current_level == "full"
    c2 = DegradationChain()
    c2.add_level("full", lambda: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        c2.execute()
    assert c2.current_level is None
    r = FallbackResult(fallback_index="x", source=["s"],
                       duration_seconds=float("nan"))
    d = r.to_dict()
    assert d["fallback_index"] == -1 and d["source"] == "none"
    assert d["duration_seconds"] == 0.0 and d["is_fallback"] is False


def test_retry_residual_judgement():
    for kw in ({"jitter": "false"}, {"backoff_strategy": "bogus"},
               {"backoff_strategy": ["constant"]},
               {"retry_on_exceptions": ("x",)},
               {"retry_on_exceptions": ()},
               {"retry_on_exceptions": (KeyboardInterrupt,)},
               {"retry_condition": 42}, {"max_retries": True},
               {"max_retries": 1.9}, {"max_retries": "2"},
               {"base_delay": True}, {"base_delay": "0.5"},
               {"jitter_factor": "x"}):
        with pytest.raises((TypeError, ValueError)):
            Retry(**kw)
    assert Retry(backoff_strategy="constant").config.backoff_strategy.value \
        == "constant"
    assert "constant" in repr(Retry(backoff_strategy="constant"))
    # bare class / list normalise; condition only true True retries
    calls = []

    def flaky():
        calls.append(1)
        raise ValueError()
    with pytest.raises(Exception):
        Retry(max_retries=2, base_delay=0, retry_on_exceptions=[ValueError],
              retry_condition=lambda e: "false").call(flaky)
    assert len(calls) == 1
    r = Retry(max_retries=0, base_delay=0)
    with pytest.raises(TypeError):
        r.call(42)
    assert r.stats.total_calls == 0
    cfg = r.config
    cfg.max_retries = 10 ** 9
    assert r.config.max_retries == 0
    with pytest.raises((TypeError, ValueError)):
        r._calculate_delay("x")


def test_rate_limiter_judgement_and_metrics():
    for kw in ({"unit": "bogus"}, {"unit": ["per_minute"]},
               {"name": ["a"]}, {"rate": 1e18, "burst_capacity": 1e18},
               {"rate": "10"}, {"burst_capacity": True}):
        with pytest.raises((TypeError, ValueError, RuntimeError)):
            TokenBucketRateLimiter(**kw)
    rl = TokenBucketRateLimiter(rate=60, unit="per_minute", burst_capacity=10)
    assert rl.config.refill_rate == 1.0 and "per_minute" in repr(rl)
    rl2 = TokenBucketRateLimiter(rate=1, burst_capacity=1)
    assert rl2.try_acquire() is True
    assert rl2.acquire(timeout=0.22) is False
    m = rl2.metrics
    # one request per acquire call, not one per poll iteration
    assert (m.total_requests, m.allowed_requests,
            m.rejected_requests) == (2, 1, 1)
    for bad in ("x", float("nan"), float("inf"), -1, True):
        with pytest.raises((TypeError, ValueError)):
            rl2.acquire(timeout=bad)
    with pytest.raises((TypeError, ValueError)):
        rl2.acquire(tokens=100, timeout=0.1)  # can never fit burst
    with pytest.raises((TypeError, ValueError)):
        rl2.wait_time(100)
    with pytest.raises((TypeError, ValueError)):
        rate_limited(blocking="false")
    cfg = rl.config
    cfg.rate = float("nan")
    assert rl.try_acquire() is True


def test_bulkhead_base_exception_releases_slot():
    b = Bulkhead(max_concurrent=1, max_queue_size=0)
    with pytest.raises(KeyboardInterrupt):
        b.call(lambda: (_ for _ in ()).throw(KeyboardInterrupt()))
    assert b.active_count == 0
    assert b.metrics.failed_calls == 1
    with pytest.raises(TypeError):
        b.call(42)
    assert b.active_count == 0 and b.metrics.total_calls == 1
    reg = BulkheadRegistry()
    assert reg.get_or_create("a", max_concurrent=1) is \
        reg.get_or_create("a", max_concurrent=1)
    # bulk-check-b config honesty: differing config raises.
    with pytest.raises(ValueError):
        reg.get_or_create("a", max_concurrent=99)
