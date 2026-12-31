"""middleware-check: residual http_limits/rate middleware shapes."""
import asyncio
from unittest.mock import patch

import src.gateway.rate_limiter as rl
from src.gateway.http_limits import (
    BodyPreflightMiddleware,
    JsonBodyGuardMiddleware,
)
from src.gateway.rate_limiter import (
    GlobalRateLimitMiddleware,
    RateLimitMiddleware,
)

SECRET = {"api_key": "SECRET123"}


async def _ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200,
                "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


async def _recv():
    return {"type": "http.request", "body": b"{}", "more_body": False}


def _run(mw, scope):
    sent = []

    async def send(message):
        sent.append(message)

    asyncio.run(mw(scope, _recv, send))
    return sent


def _status(sent):
    return sent[0]["status"] if sent else None


def test_unhashable_method_never_crashes_guards():
    scope = {"type": "http", "method": [SECRET], "path": "/v1/chat",
             "headers": []}
    assert _status(_run(JsonBodyGuardMiddleware(_ok_app),
                        dict(scope))) == 200
    assert _status(_run(BodyPreflightMiddleware(_ok_app),
                        dict(scope))) == 200


def test_non_dict_scope_passes_through_rate_middlewares():
    assert _status(_run(RateLimitMiddleware(_ok_app), [SECRET])) == 200
    mw = GlobalRateLimitMiddleware(_ok_app, limit_per_minute=10)
    assert _status(_run(mw, [SECRET])) == 200
    scope = {"type": "http", "path": [SECRET], "headers": []}
    assert _status(_run(RateLimitMiddleware(_ok_app), scope)) == 200


def test_route_cache_key_never_carries_repr():
    app = type("A", (), {"router": type("R", (), {"routes": []})()})()
    pf = BodyPreflightMiddleware(_ok_app, fastapi_app=app)
    assert pf._route_for({"type": "http", "method": SECRET,
                          "path": SECRET}) is None
    assert "SECRET123" not in repr(list(pf._route_cache.keys()))


def test_required_labels_garbage_never_crashes_or_repr():
    for fields in ([SECRET], "abc", {"x": SECRET}):
        model = type("M", (), {"model_fields": fields})()
        assert BodyPreflightMiddleware._required_labels(model) == []
    info = type("I", (), {"is_required": lambda s: True,
                          "alias": SECRET})()
    model = type("M", (), {"model_fields": {"x": info}})()
    labels = BodyPreflightMiddleware._required_labels(model)
    assert labels and "SECRET123" not in repr(labels)


class _Limiter:
    def __init__(self, verdict):
        self.verdict = verdict

    def check_rate_limit(self, request, proxies, identity=None):
        return self.verdict


async def _identity(limiter, request, proxies):
    return object()


def _rate_run(verdict):
    mw = RateLimitMiddleware(_ok_app)
    scope = {"type": "http", "method": "POST", "path": "/v1/chat",
             "headers": [], "client": ("127.0.0.1", 1)}
    with patch.object(rl, "get_rate_limiter",
                      lambda: _Limiter(verdict)), \
            patch.object(rl, "resolve_identity_off_loop", _identity):
        return _run(mw, scope)


def test_rate_verdict_only_true_true_allows():
    assert _status(_rate_run((True, {}))) == 200
    for verdict in (("false", {}), (1, {}), (False, [SECRET]),
                    (False, {"limit": SECRET, "remaining": []}),
                    "garbage", None):
        assert _status(_rate_run(verdict)) == 429, verdict
