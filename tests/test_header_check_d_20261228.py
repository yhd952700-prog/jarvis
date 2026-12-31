"""header-check-d 2026-12-28 守卫：残留新形状。

探针实证（header 首批/c 已判定面不重做）：十六进制点分 Host
照收 reg-name、冲突超长/非 str 第二值漏查与名单截断、身份
getter evil 子类/bytes/int 读不在场、Content-Type 参数 CTL
照读主类型、私用区/包围标记头值照骑。
"""
import pytest

from src.common.http_headers import (
    HttpHeaders, HttpHeadersError, content_type_main,
    forwarded_identity_values, parse_host_header,
    relay_identity_present, scope_header_conflicts,
)


def test_hex_dotted_host_not_reg_name():
    for host in ("0x7f.1", "0x7f.0.0.1", "127.0x1", "0x7f.0x1"):
        assert parse_host_header(host) is None, host
    assert parse_host_header("example.com") == ("example.com", "")
    assert parse_host_header("0xample.com") == ("0xample.com", "")


def test_scope_conflicts_fail_closed_on_bad_second_value():
    scope = [(b"host", b"localhost"), (b"host", b"x" * 70000)]
    assert scope_header_conflicts(scope, ["host"]) == ("host",)
    scope = [(b"host", b"localhost"), (b"host", 123)]
    assert scope_header_conflicts(scope, ["host"]) == ("host",)
    scope = [(b"host", b"localhost"), (b"host", b"localhost")]
    assert scope_header_conflicts(scope, ["host"]) == ()
    names = ["x-a%d" % i for i in range(64)] + ["host"]
    scope = [(b"host", b"localhost"), (b"HOST", b"evil")]
    assert scope_header_conflicts(scope, names) == ("host",)


def test_identity_getter_non_exact_value_present():
    class Evil(str):
        pass

    assert relay_identity_present(lambda n: Evil("phone")) is True
    assert relay_identity_present(lambda n: b"phone") is True
    assert relay_identity_present(lambda n: 1) is True
    assert relay_identity_present(lambda n: None) is False
    assert relay_identity_present(lambda n: "") is False
    assert relay_identity_present(lambda n: b"") is False
    fwd = forwarded_identity_values(lambda n: Evil("1.2.3.4"))
    assert fwd and all(v for _, v in fwd)
    fwd = forwarded_identity_values(lambda n: b"1.2.3.4")
    assert fwd and all(v for _, v in fwd)
    assert forwarded_identity_values(lambda n: None) == ()


def test_content_type_ctl_params_rejected():
    assert content_type_main("text/html;\r\nX-Evil: 1") == ""
    assert content_type_main("multipart/form-data;\x00") == ""
    assert content_type_main("text/html; charset=utf-8") == "text/html"
    assert content_type_main("multipart/form-data; boundary=abc") == \
        "multipart/form-data"


def test_private_use_and_enclosing_mark_value_rejected():
    for value in ("a\ue000b", "a\u20e3b"):
        with pytest.raises(HttpHeadersError):
            HttpHeaders([("x-a", value)])
    assert HttpHeaders([("x-a", "café 中文")]).get("x-a") == "café 中文"
