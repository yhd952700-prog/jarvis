"""multidict HTTP 头唯一权威等价/负测（全球扩展第二十五批分片 A）。

旧面探针实测缺陷：
- view_as ASGI scope 头手写 lower-dict：重复 X-Jarvis-View-As /
  Authorization 静默后写胜出；畸形头对（str 对/元数不对）裸
  AttributeError/ValueError 逃逸中间件；CRLF 注入值、空名、空格名照收。
- api_usage caller_class 手写 lower-dict：重复 X-Jarvis-Client 静默
  后写胜出（browser 可被第二头改判 sidecar），非字符串值 str() 强转。
"""
from __future__ import annotations

import asyncio

import pytest

from src.common.http_headers import (
    HttpHeaders,
    HttpHeadersError,
    headers_from_asgi_scope,
    headers_from_mapping_or_pairs,
)
from src.observability.api_usage import caller_class


# ---- 等价面：正常头与旧 lower-dict 同结果 ----

def test_asgi_scope_basic_case_insensitive():
    h = headers_from_asgi_scope(
        [(b"X-Jarvis-View-As", b"alice"), (b"authorization", b"Bearer T")]
    )
    assert h.get("x-jarvis-view-as") == "alice"
    assert h.get("Authorization") == "Bearer T"
    assert h.get("missing") is None
    assert h.get("missing", "d") == "d"
    assert "X-JARVIS-VIEW-AS" in h


def test_asgi_scope_empty_and_none():
    assert headers_from_asgi_scope([]).get("x-a") is None
    assert headers_from_asgi_scope(None).get("x-a") is None


def test_identical_duplicates_collapse():
    h = headers_from_asgi_scope([(b"x-a", b"1"), (b"X-A", b"1")])
    assert h.get("x-a") == "1"
    assert h.get_all("x-a") == ("1", "1")


def test_mapping_and_pairs_equivalence():
    h1 = headers_from_mapping_or_pairs({"User-Agent": "Mozilla"})
    h2 = headers_from_mapping_or_pairs([("user-agent", "Mozilla")])
    assert h1.get("user-agent") == h2.get("USER-AGENT") == "Mozilla"
    assert headers_from_mapping_or_pairs(None).get("x") is None


def test_caller_class_equivalence():
    assert caller_class({"x-jarvis-client": "node-sidecar"}) == "sidecar"
    assert caller_class({"X-Jarvis-Client": "node-sidecar"}) == "sidecar"
    assert caller_class({"user-agent": "Mozilla/5.0 Chrome"}) == "browser"
    assert caller_class({"user-agent": "curl/8.0"}) == "automation"
    assert caller_class({}) == "unknown"
    assert caller_class(None) == "unknown"


# ---- 负测：旧缺陷 fail-closed ----

def test_conflicting_duplicates_rejected_on_get():
    h = headers_from_asgi_scope(
        [(b"x-jarvis-view-as", b"admin"), (b"X-Jarvis-View-As", b"viewer")]
    )
    with pytest.raises(HttpHeadersError):
        h.get("x-jarvis-view-as")
    # 未被访问的重复头不拖垮整请求（cookie 等多值头合法）
    h2 = headers_from_asgi_scope([(b"cookie", b"a=1"), (b"cookie", b"b=2")])
    assert h2.get_all("cookie") == ("a=1", "b=2")


def test_malformed_scope_pairs_rejected():
    for bad in (
        [("x-a", "1")],                 # str 对（旧裸 AttributeError）
        [(b"x-a",)],                    # 元数不对（旧裸 ValueError）
        [(b"x-a", b"1", b"extra")],
        [b"x-a: 1"],                    # 非对
        [(b"", b"v")],                  # 空名
        [(b" x-a ", b"v")],             # 空格名
        [(b"x a", b"v")],               # 名含空格
        [(b"x-a", b"a\r\nInjected: 1")],  # CRLF 注入值
        [(b"x-a", b"a\x00b")],          # NUL 值
        "x-a: 1",                       # 非序列对集合
    ):
        with pytest.raises(HttpHeadersError):
            headers_from_asgi_scope(bad)


def test_mapping_non_str_rejected():
    for bad in ({"user-agent": 12345}, {123: "x"}, [("x-a", None)], 42):
        with pytest.raises(HttpHeadersError):
            headers_from_mapping_or_pairs(bad)


def test_caller_class_conflicting_duplicate_unknown():
    # 旧面后写胜出改判 sidecar；现冲突 fail-closed 归 unknown
    assert caller_class(
        [("X-Jarvis-Client", "browser"), ("x-jarvis-client", "node-sidecar")]
    ) == "unknown"
    assert caller_class({"user-agent": 12345}) == "unknown"


# ---- view_as 中间件接线 ----

def _run_middleware(scope_headers, path="/v1/spaces", method="GET"):
    from src.gateway.view_as import ViewAsReadOnlyMiddleware

    seen = {}

    async def app(scope, receive, send):
        seen["called"] = True
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request"}

    scope = {"type": "http", "path": path, "method": method,
             "headers": scope_headers}
    asyncio.run(ViewAsReadOnlyMiddleware(app)(scope, receive, send))
    status = next(m["status"] for m in sent
                  if m["type"] == "http.response.start")
    return status, seen.get("called", False)


def test_view_as_no_header_passes_through():
    status, called = _run_middleware([(b"host", b"127.0.0.1")])
    assert (status, called) == (200, True)


def test_view_as_conflicting_duplicate_denied():
    status, called = _run_middleware([
        (b"x-jarvis-view-as", b"admin"),
        (b"X-Jarvis-View-As", b"viewer"),
    ])
    assert status == 403
    assert called is False


def test_view_as_malformed_headers_denied_not_500():
    status, called = _run_middleware([("x-jarvis-view-as", "alice")])
    assert status == 403
    assert called is False


def test_headers_type_is_single_exit():
    h = headers_from_asgi_scope([(b"x-a", b"1")])
    assert isinstance(h, HttpHeaders)
