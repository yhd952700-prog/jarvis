"""主机核查续批 i（2026-12-28）先红后绿，登记 docs/HOST-CHECK-20261226.md。

探针实证（基线 7c7cac7f9，探针只临时目录）：
1. 伪 A-label（xn--a / xn--abc / xn--invalid_punycode /
   xn--n3h）被 parse_host_header/normalize_allowed_host/
   proxy 面照收，to_ascii_hostname 早已拒绝；同一拼写进
   Origin/URL 面让 yarl host 解码抛 UnicodeError 裸崩
   （攻击者 Origin 500，不是判定拒绝）。webpush 面同病
   已修，主机面没跟。
2. IDN 双尾点（münchen.de..）被 Host 解析照收归一，
   ASCII 双尾点（localhost..）与 Origin/URL 面早已拒绝，
   两面分裂；to_ascii_hostname rstrip(".") 全剥是根因。
"""
from __future__ import annotations

import os

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/host-check-i-audit.db")

_FAKE = ("xn--a.example", "xn--abc.example",
         "xn--invalid_punycode.example", "xn--n3h.example",
         "a_b.xn--a.example", "xn--a")


def test_fake_a_label_rejected_host_faces():
    from src.common.host_value import (
        allowed_host_set, normalize_allowed_host)
    from src.common.http_headers import parse_host_header

    for form in _FAKE:
        assert parse_host_header(form) is None, form
        assert normalize_allowed_host(form) is None, form
    assert allowed_host_set(list(_FAKE) + ["localhost"]) == {"localhost"}
    # 真 A-label / 真 IDN / 下划线内网名保留
    assert parse_host_header("xn--bcher-kva.example") == (
        "xn--bcher-kva.example", "")
    assert parse_host_header("XN--BCHER-KVA.EXAMPLE") == (
        "xn--bcher-kva.example", "")
    assert parse_host_header("bücher.example") == (
        "xn--bcher-kva.example", "")
    assert parse_host_header("my_host.example") is not None
    assert normalize_allowed_host("xn--mnchen-3ya.example") == \
        "xn--mnchen-3ya.example"


def test_fake_a_label_origin_url_neutral_refusal():
    from src.common.origin_value import canonical_origin_or_empty
    from src.common.url_parse import UrlParseError, parse_absolute_url

    for form in _FAKE:
        assert canonical_origin_or_empty(f"http://{form}") == "", form
        try:
            parse_absolute_url(f"http://{form}/")
        except UrlParseError:
            pass
        else:  # pragma: no cover
            raise AssertionError(form)
    assert canonical_origin_or_empty(
        "http://xn--bcher-kva.example") == \
        "http://xn--bcher-kva.example:80"


def test_fake_a_label_proxy_faces():
    from src.common.proxy_value import (
        judged_no_proxy_env, proxy_url_or_none)

    assert proxy_url_or_none("http://xn--a.example:8080") is None
    assert proxy_url_or_none(
        "http://xn--bcher-kva.example:8080") is not None
    assert judged_no_proxy_env("xn--a.example,ok.com") == "ok.com"
    assert judged_no_proxy_env(
        "xn--bcher-kva.example,ok.com") == \
        "xn--bcher-kva.example,ok.com"


def test_double_trailing_dot_one_judgement():
    import pytest

    from src.common.host_value import normalize_allowed_host
    from src.common.http_headers import parse_host_header
    from src.common.idna_host import to_ascii_hostname

    for form in ("münchen.de..", "bücher.example..", "localhost..",
                 "example.com.."):
        assert parse_host_header(form) is None, form
        assert normalize_allowed_host(form) is None, form
        with pytest.raises(ValueError):
            to_ascii_hostname(form)
    # 单尾点 FQDN 保留
    assert parse_host_header("münchen.de.") == ("xn--mnchen-3ya.de", "")
    assert parse_host_header("localhost.") == ("localhost", "")
    assert to_ascii_hostname("example.com.") == "example.com"
    assert to_ascii_hostname("münchen.de.") == "xn--mnchen-3ya.de"
