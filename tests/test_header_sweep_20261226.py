"""全仓请求头判定扫查（2026-12-26）先红后绿。

真缺陷类（探针实测）：
1. Host 头手写切分照收畸形：``[::1]evil`` / ``localhost:bad`` /
   ``localhost:99999`` / ``127.0.0.1:80:extra`` 都被 hostname_of
   切成回环主机放行 Host 闸门；auth._host_header_parts 同形。
2. 转发身份头只查 X-Forwarded-For/Forwarded：本机反代只设
   X-Real-IP / CF-Connecting-IP / True-Client-IP 时，远程来源
   经反代到达仍被判本机（owner_data.request_is_local 连
   Forwarded 都不查）。
3. BodyLimit multipart 判定子串匹配：任意路径带
   ``Content-Type: text/plain; x=multipart/form-data`` 即升
   upload 上限档；Content-Length 走 int() 照收 ``5_0``/负数/
   Unicode 数字。
4. tus Upload-Length/Offset 同 int() 宽松解析。
5. Accept-Encoding q 值 float() 照收 inf/>1。
6. 重复安全头（Host/Origin/XFF）Starlette Headers.get 先写
   胜出，冲突第二头被静默忽略（与 http_headers 权威
   「多值冲突 fail-closed」口径不一致）。
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest


def _req(peer="127.0.0.1", headers=None, raw=None):
    hdrs = dict(headers or {})
    scope = {"type": "http", "headers": raw or [
        (k.lower().encode(), v.encode()) for k, v in hdrs.items()]}

    class _H(dict):
        def get(self, k, d=None):
            for key, val in self.items():
                if key.lower() == k.lower():
                    return val
            return d

    return SimpleNamespace(
        client=SimpleNamespace(host=peer), headers=_H(hdrs), scope=scope)


# ---- 1. Host 头严格解析 ----

@pytest.mark.parametrize("raw", [
    "[::1]evil.example", "localhost:bad", "localhost:99999",
    "127.0.0.1:80:extra", "localhost:", "[::1]:", "[::1",
    "local host", "localhost/path", "user@localhost",
    "localhost\\@evil.example", "-bad-.example:8080",
])
def test_hostname_of_rejects_malformed_host(raw):
    from src.gateway.main import hostname_of
    assert hostname_of(raw) == ""


@pytest.mark.parametrize("raw,expected", [
    ("localhost", "localhost"), ("LocalHost:5173", "localhost"),
    ("127.0.0.1:8080", "127.0.0.1"), ("[::1]:8080", "::1"),
    ("[::1]", "::1"), ("example.com", "example.com"),
    ("sub.example.co.uk:443", "sub.example.co.uk"),
])
def test_hostname_of_accepts_wellformed(raw, expected):
    from src.gateway.main import hostname_of
    assert hostname_of(raw) == expected


def test_local_session_rejects_malformed_host_port():
    from src.gateway.auth import local_session_allowed
    assert not local_session_allowed(_req(headers={"host": "localhost:bad"}))
    assert not local_session_allowed(_req(headers={"host": "[::1]evil"}))
    assert local_session_allowed(_req(headers={"host": "localhost:8080"}))


# ---- 2. 转发身份头 ----

@pytest.mark.parametrize("name", [
    "x-real-ip", "cf-connecting-ip", "true-client-ip",
    "x-client-ip", "fastly-client-ip", "x-cluster-client-ip",
])
def test_local_session_rejects_remote_forwarded_identity(name):
    from src.gateway.auth import local_session_allowed
    req = _req(headers={"host": "localhost:8080", name: "203.0.113.9"})
    assert not local_session_allowed(req)
    ok = _req(headers={"host": "localhost:8080", name: "127.0.0.1"})
    assert local_session_allowed(ok)


@pytest.mark.parametrize("name", [
    "forwarded", "x-real-ip", "cf-connecting-ip", "true-client-ip",
])
def test_request_is_local_rejects_remote_forwarded_identity(name):
    from src.gateway.owner_data import request_is_local
    assert not request_is_local(_req(headers={name: "203.0.113.9"}))
    if name != "forwarded":
        assert request_is_local(_req(headers={name: "127.0.0.1"}))
    assert request_is_local(_req())


# ---- 3. BodyLimit multipart / Content-Length ----

def test_body_limit_multipart_exact_main_type():
    from src.gateway.http_limits import BodyLimitMiddleware

    async def app(scope, receive, send):
        pass

    mw = BodyLimitMiddleware(app, max_body_bytes=100,
                             max_upload_bytes=100000)
    fake = {"type": "http", "path": "/v1/chat",
            "headers": [(b"content-type",
                         b"text/plain; x=multipart/form-data")]}
    assert mw._limit_for(fake) == 100
    fake2 = {"type": "http", "path": "/v1/anything",
             "headers": [(b"content-type",
                          b"multipart/form-data-evil; boundary=x")]}
    assert mw._limit_for(fake2) == 100
    real = {"type": "http", "path": "/v1/anything",
            "headers": [(b"content-type",
                         b"Multipart/Form-Data; boundary=x")]}
    assert mw._limit_for(real) == 100000


def test_strict_nonneg_int_header():
    from src.common.http_headers import parse_nonneg_int_header
    assert parse_nonneg_int_header("0") == 0
    assert parse_nonneg_int_header(" 42 ") == 42
    for bad in ("5_0", "-1", "+5", "٥", "5.0", "", "  ", "5 5",
                "99999999999999999999999999", None, 5):
        assert parse_nonneg_int_header(bad) is None


# ---- 5. Accept-Encoding q ----

def test_accepts_gzip_q_bounds():
    from src.gateway.console_static import _accepts_gzip
    assert _accepts_gzip("gzip")
    assert _accepts_gzip("gzip;q=0.5")
    assert not _accepts_gzip("gzip;q=0")
    assert not _accepts_gzip("gzip;q=inf")
    assert not _accepts_gzip("gzip;q=nan")
    assert not _accepts_gzip("gzip;q=2")
    assert not _accepts_gzip("gzip;q=-0.5")


# ---- 6. 重复安全头冲突 ----

def test_local_session_duplicate_conflicting_host_rejected():
    from src.gateway.auth import local_session_allowed
    raw = [(b"host", b"localhost:8080"), (b"host", b"evil.example")]
    req = _req(headers={"host": "localhost:8080"}, raw=raw)
    assert not local_session_allowed(req)
    raw_same = [(b"host", b"localhost:8080"), (b"Host", b"localhost:8080")]
    req2 = _req(headers={"host": "localhost:8080"}, raw=raw_same)
    assert local_session_allowed(req2)


def test_scope_header_conflict_authority():
    from src.common.http_headers import scope_header_conflicts
    raw = [(b"host", b"a"), (b"Host", b"b"), (b"x-a", b"1"),
           (b"x-a", b"1")]
    assert scope_header_conflicts(raw, ("host", "x-a")) == ("host",)
    assert scope_header_conflicts([], ("host",)) == ()
    assert scope_header_conflicts(None, ("host",)) == ()
