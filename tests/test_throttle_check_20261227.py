"""throttle-check 20261227: gateway throttle shapes fail-closed, bounded."""

import math


def test_env_timeout_queue_bounded(monkeypatch):
    from src.gateway.rate_limiter import (
        identity_queue_wait_seconds, identity_timeout_seconds)
    for raw in ("inf", "-inf", "nan", "1e308", "abc", "-5", "0"):
        monkeypatch.setenv("JARVIS_IDENTITY_TIMEOUT_SECONDS", raw)
        assert identity_timeout_seconds() == 2.0, raw
    monkeypatch.setenv("JARVIS_IDENTITY_TIMEOUT_SECONDS", "5")
    assert identity_timeout_seconds() == 5.0
    for raw in ("inf", "nan", "1e308", "abc", "-1"):
        monkeypatch.setenv("JARVIS_IDENTITY_QUEUE_WAIT_SECONDS", raw)
        assert identity_queue_wait_seconds() == 0.2, raw
    monkeypatch.setenv("JARVIS_IDENTITY_QUEUE_WAIT_SECONDS", "0")
    assert identity_queue_wait_seconds() == 0.0


def test_limiter_init_garbage_defaults_not_crash():
    from src.gateway.rate_limiter import RateLimiter
    for kw in (dict(default_capacity=float("nan")),
               dict(default_capacity=-5), dict(default_capacity=True),
               dict(default_capacity={"api_key": "SECRET"}),
               dict(default_rate=float("inf")),
               dict(default_rate="fast"), dict(default_rate=0),
               dict(max_buckets="many"), dict(max_buckets=float("inf")),
               dict(max_buckets=True)):
        limiter = RateLimiter(**kw)
        bucket = limiter._get_bucket("k|control", [])
        assert bucket.capacity == 100, kw
        assert bucket.refill_rate == 1.0, kw
        assert limiter._max_buckets == 4096, kw
    assert RateLimiter(respect_scopes="false")._respect_scopes is False
    assert RateLimiter(respect_scopes=True)._respect_scopes is True
    assert RateLimiter(default_capacity=10**12)._get_bucket(
        "k|control", []).capacity <= 1000000


def test_scopes_bare_string_and_garbage():
    from src.gateway.rate_limiter import RateLimiter
    limiter = RateLimiter()
    assert limiter._get_bucket("a|control", "admin").capacity == 1000
    assert limiter._get_bucket("b|control", 123).capacity == 100
    assert limiter._get_bucket(
        "c|control", [{"api_key": "SECRET"}]).capacity == 100
    assert limiter._get_bucket(
        "d|control", ["admin", 123]).capacity == 1000


def test_headers_garbage_no_crash_no_repr():
    from src.gateway.rate_limiter import RateLimiter, _rate_limit_headers

    class Resp:
        def __init__(self):
            self.headers = {}

    infos = [
        {"reset": {"api_key": "SECRET"}, "remaining": 1, "limit": 100},
        {"reset": 9999999999, "remaining": {"x": 1},
         "limit": {"api_key": "SECRET"}},
        {"reset": float("inf"), "remaining": float("nan"), "limit": True},
        None, "junk",
    ]
    for info in infos:
        resp = Resp()
        RateLimiter().add_rate_limit_headers(resp, False, info)
        assert "SECRET" not in str(resp.headers), info
        headers = _rate_limit_headers(False, info)
        assert "SECRET" not in str(headers), info
        assert int(headers["Retry-After"]) <= 86400, info
        assert int(headers["X-Rate-Limit-Limit"]) <= 1000000, info


def test_path_jwt_limit_code_garbage():
    from src.gateway.rate_limiter import limit_code, looks_like_jwt, path_family
    assert path_family({"x": 1}) == "control"
    assert path_family(None) == "control"
    assert path_family("/v1/chat") == "chat"
    assert looks_like_jwt({"x": 1}) is False
    assert looks_like_jwt("eyJa.b.c") is True
    assert limit_code(None) == "RATE_LIMITED_PRINCIPAL"
    assert limit_code({"key_id": {"api_key": "SECRET"}}) == \
        "RATE_LIMITED_PRINCIPAL"
    assert limit_code({"key_id": "ip:1.2.3.4|chat"}) == "RATE_LIMITED_IP"


def test_middleware_paths_and_global_limit_garbage():
    from src.gateway.rate_limiter import (
        DEFAULT_PROTECTED_PATHS, GlobalRateLimitMiddleware,
        RateLimitMiddleware)

    async def app(scope, receive, send):  # pragma: no cover
        pass

    mw = RateLimitMiddleware(app, paths="/v1/chat")
    assert mw.paths == ("/v1/chat",)
    assert mw._matches("/v1/chat") and not mw._matches("/v1/other")
    mw = RateLimitMiddleware(app, paths=123)
    assert mw.paths == DEFAULT_PROTECTED_PATHS
    mw = RateLimitMiddleware(app, paths=["/v1/chat", 123, {"x": 1}])
    assert mw.paths == ("/v1/chat",)
    mw = RateLimitMiddleware(app, trusted_proxies="10.0.0.0/8")
    assert mw.trusted_proxies == ("10.0.0.0/8",)
    for raw in (float("nan"), float("inf"), True, {"api_key": "SECRET"}):
        assert GlobalRateLimitMiddleware(
            app, limit_per_minute=raw).limit == 0, raw
    assert GlobalRateLimitMiddleware(app, limit_per_minute="60").limit == 60
    assert GlobalRateLimitMiddleware(app, limit_per_minute=-5).limit == 0
    assert math.isfinite(GlobalRateLimitMiddleware(
        app, limit_per_minute=10**12).limit)
