"""主机核查续批 h（2026-12-28）先红后绿，登记 docs/HOST-CHECK-20261226.md。

探针实证（基线 2e791830b，探针只临时目录）：
1. 不可见/default-ignorable 字符（BOM/ZWSP/WJ/SHY/180E/034F/
   3164/FFA0/115F/17B4/变体选择符）拼的 localhost 被 IDNA
   映射剥掉，parse_host_header/normalize 读真回环——第二拼写
   身份（header 值面已拒 Cf/空白字形，Host 解析面没跟）。
2. 垃圾/重复/非字符串前缀藏真主机：allowed_host_set 只扫
   1000 原始行，1000 条 ``*``/重复 localhost/非字符串后
   的真条目永不入集；JARVIS_TRUSTED_HOSTS 与 allow_origins
   推导、HostGuard allowed_origins 同病。
3. IPv6 zone 身份分裂：RFC6874 ``%25eth0`` 与 ``%eth0``
   两形互不命中；is_ip_literal_host 大写 zone 读假而解析面
   归一小写。
4. ASCII 标签超 63 照收（IDN 面早已拒绝），永不命中的
   白名单条目冒充已配置。
5. normalize_allowed_host 全 Unicode strip：NBSP/表意空格
   包裹的条目读真主机，请求面同形拒绝，两面分裂。
"""
from __future__ import annotations

import os

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/host-check-h-audit.db")


def test_invisible_host_second_spelling_rejected():
    from src.common.host_value import normalize_allowed_host
    from src.common.http_headers import parse_host_header

    for cp in (0xFEFF, 0x200B, 0x2060, 0x00AD, 0x180E, 0x034F,
               0x3164, 0xFFA0, 0x115F, 0x1160, 0x17B4, 0x17B5,
               0x2061, 0x206A, 0xFE0F, 0xE0100, 0x2800):
        ch = chr(cp)
        for form in (ch + "localhost", "local" + ch + "host",
                     "localhost" + ch, "münchen" + ch + ".example"):
            assert parse_host_header(form) is None, (hex(cp), form)
            assert normalize_allowed_host(form) is None, (hex(cp), form)
    # 真 IDN 与 ZWNJ 上下文形保留
    assert parse_host_header("münchen.example") == (
        "xn--mnchen-3ya.example", "")
    assert parse_host_header("می\u200cخواهم.example") is not None
    assert parse_host_header("localhost") == ("localhost", "")


def test_garbage_prefix_does_not_hide_true_host():
    from src.common.host_value import allowed_host_set

    assert allowed_host_set(["*"] * 1000 + ["localhost"]) == {"localhost"}
    assert allowed_host_set(
        ["localhost"] * 1000 + ["example.com"]) == {
            "localhost", "example.com"}
    assert allowed_host_set([123] * 1000 + ["localhost"]) == {"localhost"}
    assert allowed_host_set("localhost") == {"localhost"}
    #  distinct 封顶仍在
    many = [f"h{i}.example" for i in range(2000)]
    assert len(allowed_host_set(many)) == 1000


def test_trusted_hosts_garbage_prefix(monkeypatch):
    from src.gateway.main import HostGuardMiddleware, resolve_trusted_hosts

    monkeypatch.setenv(
        "JARVIS_TRUSTED_HOSTS",
        ",".join(["*"] * 1000 + ["myhost.example"]))
    assert resolve_trusted_hosts([], True) == ["myhost.example"]
    monkeypatch.setenv(
        "JARVIS_TRUSTED_HOSTS",
        ",".join(["localhost"] * 1000 + ["myhost.example"]))
    assert resolve_trusted_hosts([], True) == ["localhost", "myhost.example"]
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS")
    hosts = resolve_trusted_hosts(
        ["*"] * 1000 + ["https://ok.example"], True)
    assert "ok.example" in hosts

    async def app(scope, receive, send):  # pragma: no cover
        pass

    guard = HostGuardMiddleware(
        app, ["*"] * 1000 + ["localhost"],
        allowed_origins=["*"] * 1000 + ["https://ok.example"])
    assert guard.allowed_hosts == {"localhost"}
    assert guard.allowed_origins == {"https://ok.example:443"}


def test_zone_rfc6874_and_case_one_identity():
    from src.common.host_value import (
        is_ip_literal_host, normalize_allowed_host)
    from src.common.http_headers import parse_host_header

    assert parse_host_header("[fe80::1%25eth0]") == ("fe80::1%eth0", "")
    assert parse_host_header("[fe80::1%ETH0]") == ("fe80::1%eth0", "")
    assert normalize_allowed_host("fe80::1%25eth0") == "fe80::1%eth0"
    assert normalize_allowed_host("[fe80::1%25ETH0]") == "fe80::1%eth0"
    assert is_ip_literal_host("fe80::1%ETH0") is True
    assert is_ip_literal_host("fe80::1%25eth0") is True
    assert is_ip_literal_host("127.0.0.1%evil") is False


def test_ascii_label_over_63_rejected():
    from src.common.host_value import normalize_allowed_host
    from src.common.http_headers import parse_host_header

    assert parse_host_header("a" * 64 + ".example") is None
    assert normalize_allowed_host("a" * 64) is None
    assert parse_host_header("a" * 63 + ".example") is not None
    assert parse_host_header("my_host.example") is not None


def test_unicode_space_wrapped_entry_rejected():
    from src.common.host_value import normalize_allowed_host

    assert normalize_allowed_host("\u00a0localhost\u00a0") is None
    assert normalize_allowed_host("\u3000localhost") is None
    assert normalize_allowed_host(" localhost ") == "localhost"
    assert normalize_allowed_host("\tlocalhost\t") == "localhost"
