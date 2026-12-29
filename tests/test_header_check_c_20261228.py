"""header-check-c 2026-12-28 守卫：残留新形状。

探针实证（header 首批/b 停线已判定面不重做）：折叠拼写 Host
读真回环、超长转发/中继身份头在场漏读、冲突名单 set/生成器
静默空、C1/空白字形/非字符头值照骑、整数/Content-Type
Unicode 空白 strip 造值。
"""
import pytest

from src.common.http_headers import (
    HttpHeaders, HttpHeadersError, content_type_main,
    forwarded_identity_values, headers_from_asgi_scope,
    parse_host_header, parse_nonneg_int_header,
    relay_identity_present, scope_header_conflicts,
)


def test_folded_host_spelling_not_loopback():
    for host in (
        "ｌｏｃａｌｈｏｓｔ", "¹²⁷.0.0.1", "①②⑦.0.0.1",
        "ⅼocalhost", "localhost。", "localhost．", "localhost｡",
        "\u00a0localhost\u00a0", "\u3000localhost", "localhost\u3000",
        "local。host",
    ):
        assert parse_host_header(host) is None, host
    # 真 IDN / 规范形保留
    assert parse_host_header("münchen.de") == ("xn--mnchen-3ya.de", "")
    assert parse_host_header("café.example") == ("xn--caf-dma.example", "")
    assert parse_host_header(" localhost:8080 ") == ("localhost", "8080")
    assert parse_host_header("127.0.0.1") == ("127.0.0.1", "")


def test_oversize_identity_presence_not_missed():
    assert relay_identity_present(
        lambda n: "x" * 600 if n == "x-jarvis-relay" else None)
    assert relay_identity_present(
        lambda n: " " * 600 + "1" if n == "x-jarvis-relay" else None)
    assert not relay_identity_present(lambda n: "   ")
    fwd = forwarded_identity_values(
        lambda n: "x" * 600 if n == "x-real-ip" else None)
    assert fwd and fwd[0][0] == "x-real-ip"
    fwd = forwarded_identity_values(
        lambda n: "203.0.113.9" + " " * 600 if n == "x-real-ip" else None)
    assert fwd == (("x-real-ip", "203.0.113.9"),)


def test_conflict_names_container_shapes():
    scope = [(b"host", b"a"), (b"host", b"b")]
    assert scope_header_conflicts(scope, ["host"]) == ("host",)
    assert scope_header_conflicts(scope, {"host"}) == ("host",)
    assert scope_header_conflicts(scope, frozenset({"host"})) == ("host",)
    assert scope_header_conflicts(
        scope, (x for x in ["host"])) == ("host",)
    # OWS 差异不是冲突（判定面统一剥离）
    assert scope_header_conflicts(
        [(b"host", b"a"), (b"host", b" a\t")], ["host"]) == ()


def test_c1_blank_noncharacter_values_refused():
    for ch in ("\x80", "\x85", "\x9f", "\u3164", "\uffa0", "\u115f",
               "\u2800", "\ufdd0", "\ufffe"):
        with pytest.raises(HttpHeadersError):
            HttpHeaders([("x-a", "a" + ch + "b")])
    with pytest.raises(HttpHeadersError):
        headers_from_asgi_scope([(b"x-a", b"a\x85b")])
    # obs-text / 中文 / HTAB 保留
    assert headers_from_asgi_scope(
        [(b"x-a", b"caf\xe9")]).get("x-a") == "café"
    assert HttpHeaders([("x-a", "中文\t值")]).get("x-a") == "中文\t值"


def test_ows_only_strip_int_and_content_type():
    assert parse_nonneg_int_header(" 5\t") == 5
    assert parse_nonneg_int_header("5\n") is None
    assert parse_nonneg_int_header("\u00a05") is None
    assert parse_nonneg_int_header("5\u3000") is None
    assert content_type_main("text/html; charset=utf-8") == "text/html"
    assert content_type_main("text/html\u00a0") == ""
    assert content_type_main("\u00a0text/html") == ""
    # $ 锚放行尾随换行：头名/Content-Type 换行形拒绝
    assert content_type_main("text/html\n") == ""
    with pytest.raises(HttpHeadersError):
        HttpHeaders([("x-a\n", "1")])
