"""origin-check 2026-12-26 守卫（探针先实证）。

1. auth/owner_data 各手写一份回环判定：``[::1]evil`` /
   ``[localhost]evil`` 方括号垃圾读回环（XFF 跳可伪造），
   owner_data 还把合成对端 ``testclient`` 读本机；反之
   ``localhost.`` / IPv4-mapped 回环被误拒。与 loopback
   唯一权威口径分裂。
2. 重定向 http→https 升级只比主机不比端口：
   ``http://h:8080`` → ``https://h:8443`` 跨源仍保留凭据，
   ``same_origin_only`` 面同样放行。
3. 适配器 ``_build_url`` 只拦 ``://`` 形：``file:/etc/passwd``
   / ``ftp:evil`` / ``http:evil`` 经 urljoin 原样直通，
   带适配器凭据的请求会打到非 http(s) 目标。
4. 写守卫 method 判定：未知/垃圾方法（``PURGE`` /
   ``PO ST``）带跨站 Origin 不校验直达内层；无 Origin 但
   ``Sec-Fetch-Site: cross-site`` 的写请求不拦。
5. 回环 Origin 只认三字面量：mapped / 127.0.0.2 同端口
   同源写被误杀，与 auth 本机会话口径分裂。
"""
from __future__ import annotations

import asyncio
import io
import urllib.error
import urllib.request

import pytest


def test_origin_authority_canonical_and_loopback():
    from src.common.origin_value import (
        canonical_origin_or_empty,
        loopback_origin_or_none,
        origin_host_or_empty,
    )

    assert canonical_origin_or_empty(
        "HTTP://LOCALHOST.:8080/") == "http://localhost:8080"
    assert canonical_origin_or_empty(
        "https://EXAMPLE.com:443") == "https://example.com:443"
    assert canonical_origin_or_empty(
        "http://[::ffff:127.0.0.1]:8080") == \
        "http://[::ffff:7f00:1]:8080"
    for garbage in ("null", "*", "http://user@127.0.0.1:8080",
                    "http://127.0.0.1:8080/path",
                    "http://127.0.0.1:8080/.",
                    "http://127.0.0.1:8080, http://evil.example",
                    "ftp://127.0.0.1", "", None, 123):
        assert canonical_origin_or_empty(garbage) == "", garbage
    assert origin_host_or_empty("http://[::1]:8080") == "::1"
    # mapped / 127.0.0.2 / localhost. 都是真回环来源。
    for origin in ("http://127.0.0.1:8080", "http://localhost.:8080",
                   "http://[::ffff:127.0.0.1]:8080",
                   "http://127.0.0.2:8080", "http://[::1]:8080"):
        parsed = loopback_origin_or_none(origin)
        assert parsed is not None and parsed.port == 8080, origin
    for origin in ("https://127.0.0.1:8080", "http://0.0.0.0:8080",
                   "http://evil.example:8080"):
        assert loopback_origin_or_none(origin) is None, origin


def test_loopback_client_judgement_single_authority():
    from src.gateway.auth import _loopback_host_value
    from src.gateway.owner_data import _is_loopback_client

    for judge in (_loopback_host_value, _is_loopback_client):
        for good in ("127.0.0.1", "127.0.0.2", "localhost",
                     "localhost.", "[::1]", "::ffff:127.0.0.1"):
            assert judge(good), (judge.__name__, good)
        for bad in ("[::1]evil", "[localhost]evil",
                    "[127.0.0.1]junk", "testclient", "0.0.0.0",
                    "evil.example", "", None, 123):
            assert not judge(bad), (judge.__name__, bad)


def _redirect(old, new, same_origin_only=False):
    from src.common.redirect_guard import CredentialSafeRedirectHandler

    handler = CredentialSafeRedirectHandler(
        same_origin_only=same_origin_only)
    req = urllib.request.Request(
        old, headers={"Authorization": "Bearer x"})
    return handler.redirect_request(
        req, io.BytesIO(b""), 302, "Found", {}, new)


def test_redirect_upgrade_must_keep_origin_port():
    # 跨端口升级是跨源：凭据剥掉，same_origin_only 拒绝。
    moved = _redirect("http://example.com:8080/a",
                      "https://example.com:8443/b")
    assert moved.get_header("Authorization") is None
    with pytest.raises(urllib.error.HTTPError):
        _redirect("http://example.com:8080/a",
                  "https://example.com:8443/b", same_origin_only=True)
    with pytest.raises(urllib.error.HTTPError):
        _redirect("http://example.com:8080/a",
                  "https://example.com/b", same_origin_only=True)
    # 默认端口升级 / 同端口升级仍保留凭据。
    for old, new in (("http://example.com/a", "https://example.com/b"),
                     ("http://example.com:8443/a",
                      "https://example.com:8443/b")):
        kept = _redirect(old, new, same_origin_only=True)
        assert kept.get_header("Authorization") == "Bearer x"


def test_adapter_build_url_rejects_non_http_scheme_forms():
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter, IntegrationConfig, IntegrationError)

    class _A(BaseIntegrationAdapter):
        def connect(self):
            return True

        def disconnect(self):
            pass

        def _make_request(self, *a, **k):
            pass

        def get_status(self):
            pass

    ad = _A(IntegrationConfig(
        name="t", base_url="https://api.example.com/v1/"))
    assert ad._build_url("users") == "https://api.example.com/v1/users"
    for path in ("file:/etc/passwd", "file:etc/passwd",
                 "ftp:evil.example/x", "http:evil.example/x",
                 "ws:evil.example/x", "data:text/plain,hi"):
        with pytest.raises(IntegrationError):
            ad._build_url(path)


async def _app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200,
                "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def _run(guard, headers, method="POST"):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b""}

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": method, "path": "/v1/x",
             "headers": headers, "client": ("127.0.0.1", 12345)}
    asyncio.run(guard(scope, receive, send))
    return sent[0]["status"]


def test_write_guard_unknown_method_and_sec_fetch():
    from src.gateway.main import HostGuardMiddleware

    guard = HostGuardMiddleware(
        _app, ["localhost", "127.0.0.1"], loopback_port=8080)
    evil = [(b"host", b"localhost:8080"),
            (b"origin", b"http://evil.example")]
    # 未知/垃圾方法带跨站 Origin 同样校验，不直达内层。
    for method in ("PURGE", "PO ST", "PROPFIND", ""):
        assert _run(guard, evil, method=method) == 403, method
    # 安全方法不拦（读面口径不变）。
    for method in ("GET", "HEAD", "OPTIONS"):
        assert _run(guard, evil, method=method) == 200, method
    # 无 Origin 但浏览器明示跨站的写请求拒绝；同源/无头放行。
    cross = [(b"host", b"localhost:8080"),
             (b"sec-fetch-site", b"cross-site")]
    assert _run(guard, cross) == 403
    same = [(b"host", b"localhost:8080"),
            (b"sec-fetch-site", b"same-origin")]
    assert _run(guard, same) == 200
    assert _run(guard, [(b"host", b"localhost:8080")]) == 200
    # mapped / 127.0.0.2 同端口回环 Origin 与 auth 同口径放行。
    for origin in (b"http://[::ffff:127.0.0.1]:8080",
                   b"http://127.0.0.2:8080"):
        headers = [(b"host", b"localhost:8080"), (b"origin", origin)]
        assert _run(guard, headers) == 200, origin
