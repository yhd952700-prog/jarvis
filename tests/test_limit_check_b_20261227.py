"""limit-check-b guards: security rate-limit shell shapes fail closed."""
import pytest

from src.security.rate_limit import (
    RateLimitConfig, RateLimitManager, RateLimitResult, RateLimitStatus,
    RateLimitStrategy, RateLimitTier,
)


def test_garbage_limit_window_key_rejected():
    m = RateLimitManager()
    for bad in (True, "10", -5, float("inf"), 10**18, None, {"s": 1}):
        with pytest.raises(ValueError):
            m.check("k", bad, 60)
    for strat in RateLimitStrategy:
        with pytest.raises(ValueError):
            m.check("k", 10, 0, strat)
        with pytest.raises(ValueError):
            m.check({"secret": "x"}, 10, 60, strat)
    with pytest.raises(ValueError):
        m.check("k" * 100000, 10, 60)
    with pytest.raises(ValueError):
        m.check("k", 10, 60, "banana")


def test_tiered_identity_and_config_judged():
    m = RateLimitManager()
    with pytest.raises(ValueError):
        m.check_tiered("api_requests", {"secret": "x"})
    with pytest.raises(ValueError):
        m.check_tiered({"secret": "x"}, "u1")
    with pytest.raises(ValueError):
        m.get_tiered_limits().set_limit(
            "x", RateLimitTier.FREE,
            RateLimitConfig(name="x", limit="bad", window=0))
    assert m.get_tiered_limits().get_limit("x") is None


def test_reset_pattern_injection_blocked():
    m = RateLimitManager()
    m.check_user("alice", "api_requests")
    m.check_user("bob", "api_requests")
    assert m.reset_user("*") == 0
    assert m.reset_user("alice") == 1


def test_headers_tampered_result_judged():
    h = RateLimitManager.make_headers(RateLimitResult(
        allowed=True, status=RateLimitStatus.ALLOWED,
        limit={"s": 1}, remaining="x", reset_time=float("inf"),
        retry_after=float("nan")))
    d = h.to_dict()
    assert d["X-RateLimit-Limit"] == "0"
    assert d["X-RateLimit-Remaining"] == "0"
    assert "Retry-After" not in d


def test_normal_paths_still_work():
    m = RateLimitManager()
    r = m.check("user:u1:api", 2, 60)
    assert r.allowed and r.limit == 2
    r2 = m.check_tiered("api_requests", "u1")
    assert r2.allowed and "u1" in r2.key
