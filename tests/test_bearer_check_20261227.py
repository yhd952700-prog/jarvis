"""bearer-check 20261227 守卫：重复令牌头冲突、metrics 弱令牌、
限流身份大小写/双空格、X 客户端垃圾令牌。

探针实证（修复前）：重复 Authorization/X-Jarvis-Token 不同值过
HostGuard 200（下游 Headers.get 先写胜出静默吞第二头）；metrics
1 字符令牌照收；限流 lowercase/双空格 bearer 退 IP 桶（与 policy
权威口径不一致，可换桶绕主体限流）；XClient 容器令牌
AttributeError 崩、空格/CRLF/10 万字符令牌照存。
"""
from __future__ import annotations

import asyncio

import pytest


def _run_guard(headers):
    from src.gateway.main import HostGuardMiddleware

    sent = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200,
                    "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    async def collect(message):
        sent.append(message)

    mw = HostGuardMiddleware(app, ["127.0.0.1"])
    scope = {"type": "http", "method": "GET", "path": "/v1/x",
             "headers": headers, "client": ("127.0.0.1", 1)}
    asyncio.run(mw(scope, lambda: None, collect))
    return sent[0]["status"]


def test_duplicate_credential_headers_conflict_fail_closed():
    host = (b"host", b"127.0.0.1")
    for name in (b"authorization", b"x-jarvis-token",
                 b"x-liuhao-token", b"x-jarvis-metrics-token"):
        assert _run_guard([host, (name, b"Bearer AAA"),
                           (name, b"Bearer BBB")]) == 400, name
        # 同值重复（代理常见）不算冲突
        assert _run_guard([host, (name, b"Bearer AAA"),
                           (name, b"Bearer AAA")]) == 200, name


def test_metrics_weak_or_garbage_token_never_authorizes(monkeypatch):
    from fastapi import HTTPException

    from src.gateway.observability import (
        METRICS_TOKEN_ENV, _authorize_metrics)

    class Req:
        def __init__(self, headers):
            self.headers = headers

    monkeypatch.setenv(METRICS_TOKEN_ENV, "x")
    with pytest.raises(HTTPException):
        _authorize_metrics(Req({"authorization": "Bearer x"}))
    monkeypatch.setenv(METRICS_TOKEN_ENV, "a-strong-scrape-token-123")
    _authorize_metrics(
        Req({"authorization": "Bearer a-strong-scrape-token-123"}))
    _authorize_metrics(
        Req({"x-jarvis-metrics-token": "a-strong-scrape-token-123"}))
    for bad in ({"authorization": "Bearer a-strong-scrape-token-123 extra"},
                {"authorization": "Basic a-strong-scrape-token-123"},
                {"x-jarvis-metrics-token": "a-strong-scrape-token-124"}):
        with pytest.raises(HTTPException):
            _authorize_metrics(Req(bad))


def test_rate_limiter_identity_uses_bearer_authority(monkeypatch):
    from src.gateway.rate_limiter import RateLimiter
    from src.security import api_keys

    class Key:
        id = "k1"

    monkeypatch.setattr(api_keys, "validate_api_key",
                        lambda token: Key() if token == "key-abc" else None)
    rl = RateLimiter.__new__(RateLimiter)

    class Headers(dict):
        def get(self, name, default=None):
            return super().get(name.lower(), default)

    class Req:
        def __init__(self, headers):
            self.headers = Headers(headers)
            self.scope = {"headers": [(k.encode(), v.encode())
                                       for k, v in headers.items()]}
            self.client = type("C", (), {"host": "1.2.3.4"})()
            self.url = type("U", (), {"path": "/v1/x"})()

    for headers in ({"authorization": "Bearer key-abc"},
                    {"authorization": "bearer key-abc"},
                    {"authorization": "Bearer  key-abc"},
                    {"x-jarvis-token": "bearer key-abc"}):
        assert rl._identity(Req(headers))[0] == "key:k1", headers


def test_x_client_garbage_token_rejected_not_crash():
    from src.x.client import XClient, XNotConfiguredError

    for bad in (["a"], {"t": 1}, "tok en", "tok\r\nX-Evil: 1",
                "x" * 100000, "", None):
        with pytest.raises(XNotConfiguredError):
            XClient(bad)
    assert XClient("test-token")._token == "test-token"


def test_shared_secret_authority_shapes():
    from src.common.token_value import shared_secret_or_none

    assert shared_secret_or_none("a-strong-scrape-token-123")
    for bad in ("short", "has space in it ok", ["x"], None,
                "x" * 20000, "line\nbreak-token-1234"):
        assert shared_secret_or_none(bad) is None, bad
