"""header-check 2026-12-27 守卫：exact/secret/无界残留。

探针实证（header-sweep/bearer/host/origin/cors 已判定面不重做）：
evil str 子类 strip/lower/split 钩子造转发 IP/Content-Type/冲突名；
evil dict items() 造 Authorization；无界头数/名/值照收；bidi 值照存；
secret 形头名进异常文案；http_value 二次读原输入（evil/生成器耗尽）。
"""
import pytest

from src.common.http_headers import (
    HttpHeaders, HttpHeadersError, content_type_main,
    forwarded_identity_values, headers_from_asgi_scope,
    headers_from_mapping_or_pairs, parse_nonneg_int_header,
    relay_identity_present, scope_header_conflicts,
)


class EvilStr(str):
    def strip(self, *a, **k):
        return "5"

    def lower(self):
        return "host"

    def split(self, *a, **k):
        return ["multipart/form-data"]


class EvilDict(dict):
    def items(self):
        return [("Authorization", "Bearer evil")]


def test_evil_subclass_hooks_never_run():
    with pytest.raises(HttpHeadersError):
        headers_from_mapping_or_pairs([(EvilStr("X-Ok"), "v")])
    with pytest.raises(HttpHeadersError):
        headers_from_mapping_or_pairs([("X-Ok", EvilStr("v"))])
    # evil dict 只读真实内容，不读 items() 伪造
    assert headers_from_mapping_or_pairs(EvilDict()).get("authorization") is None
    assert parse_nonneg_int_header(EvilStr("999")) is None
    assert content_type_main(EvilStr("text/html")) == ""
    # header-check-d：evil 子类身份值读在场占位 fail-closed，
    # 不跑钩子取真值，也不读不在场冒充本机。
    assert forwarded_identity_values(
        lambda n: EvilStr("x") if n == "x-real-ip" else None) == (
        ("x-real-ip", "invalid"),)
    assert relay_identity_present(lambda n: EvilStr("x")) is True  # header-check-d fail-closed
    assert scope_header_conflicts(
        [(EvilStr("x"), "a"), (EvilStr("y"), "b")], ["host"]) == ()
    assert scope_header_conflicts(
        [(b"host", b"a"), (b"host", b"b")], [EvilStr("zzz")]) == ()


def test_bounded_count_name_value():
    with pytest.raises(HttpHeadersError):
        headers_from_mapping_or_pairs([("X-A", "v")] * 1001)
    with pytest.raises(HttpHeadersError):
        headers_from_mapping_or_pairs([("X" * 257, "v")])
    with pytest.raises(HttpHeadersError):
        headers_from_mapping_or_pairs([("X-A", "v" * 65537)])
    with pytest.raises(HttpHeadersError):
        headers_from_asgi_scope([(b"x-a", b"v" * 65537)])
    with pytest.raises(HttpHeadersError):
        HttpHeaders([("X-A", "v")] * 1001)
    # 合法大值照过
    assert len(headers_from_mapping_or_pairs(
        [("X-A", "v" * 8192)]).get("x-a")) == 8192


def test_bidi_and_secret_not_riding():
    with pytest.raises(HttpHeadersError):
        headers_from_mapping_or_pairs([("X-A", "ok\u202eevil")])
    with pytest.raises(HttpHeadersError) as exc:
        headers_from_mapping_or_pairs([("sk-1234567890abcdefghij bad", "v")])
    assert "sk-" not in str(exc.value)


def test_exact_containers_and_tamper():
    class EvilList(list):
        def __iter__(self):
            return iter([(b"host", b"evil.example")])

    with pytest.raises(HttpHeadersError):
        headers_from_asgi_scope(EvilList())
    with pytest.raises(HttpHeadersError):
        headers_from_asgi_scope([(bytearray(b"host"), b"x")])
    h = headers_from_mapping_or_pairs([("X-A", "1")])
    h._data = None
    assert h.get("x-a") == "1"  # 判定快照，篡改存储不崩不改判
    assert h.items() == (("X-A", "1"),)
    with pytest.raises(HttpHeadersError):
        h.get(EvilStr("whatever"))


def test_http_value_single_judged_read():
    from src.common.http_value import http_headers_or_raise

    assert http_headers_or_raise(EvilDict()) == {}
    gen = (pair for pair in [("X-A", "1")])
    # 生成器不是 exact 容器：拒绝而非二次读耗尽静默空
    with pytest.raises(Exception):
        http_headers_or_raise(gen)
    assert http_headers_or_raise([("X-A", "1"), ("x-a", "1")]) == {"X-A": "1"}
    with pytest.raises(Exception):
        http_headers_or_raise([("X-A", "1"), ("x-a", "2")])
