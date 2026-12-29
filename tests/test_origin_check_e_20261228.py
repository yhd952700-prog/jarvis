"""origin-check-e 2026-12-28 守卫（探针先实证）。

1. UTS46 兼容折叠第二身份：全角/上标/圈号数字、罗马数字
   ⅼ、表意句点 。/．/｡ 拼的 127.0.0.1/localhost/example
   被 IDNA 折成真回环/真主机照进 canonical Origin 与
   Host 同源判定；浏览器序列化形永不这样写。真 IDN
   （münchen/café/中文 → xn--）保留。
2. 非 ASCII 数字端口崩面/折叠：圈号/上标数字 isdigit()
   为真而 int() 抛 ValueError 未捕获，Origin 解析直接崩
   （500）而非 fail-closed；全角/阿拉伯数字端口 int()
   折成真端口照放行。端口只认 ASCII 数字（url_parse
   唯一权威）。
3. Referer 编码 secret 照骑：百分编码/双重编码/命名实体/
   Unicode 连字符拼的 secret 路径/查询 contains_secret
   与拆分 secret 权威都不命中，同源 Referer 照放行；
   café 百分编码路径保留。
"""
from __future__ import annotations

FOLDED_LOOPBACK = (
    "http://\uff11\uff12\uff17.0.0.1:8080",          # 全角 127
    "http://\u00b9\u00b2\u2077.0.0.1:8080",          # 上标 127
    "http://\u2460\u2461\u2466.0.0.1:8080",          # 圈号 127
    "http://\u217cocalhost:8080",                     # 罗马数字 l
    "http://localhost\u3002:8080",                    # 表意句点
    "http://localhost\uff0e:8080",                    # 全角句点
    "http://localhost\uff61:8080",                    # 半角表意句点
    "http://127\uff0e0\uff0e0\uff0e1:8080",
    "http://\uff45xample.com:8080",                   # 全角 e
    "http://\uff43af\u00e9.example:8080",             # 全角 c + café
)


def test_folded_ascii_host_origin_rejected_idn_kept():
    from src.common.origin_value import (
        canonical_origin_or_empty,
        loopback_origin_allowed,
        referer_same_origin_as_host,
        same_origin_as_host,
        urls_same_origin,
    )

    for origin in FOLDED_LOOPBACK:
        assert canonical_origin_or_empty(origin) == "", repr(origin)
        assert loopback_origin_allowed(
            origin, 8080, "127.0.0.1") is False, repr(origin)
    # Host 头折叠形不读同源。
    assert same_origin_as_host(
        "http://127.0.0.1:8080",
        "\uff11\uff12\uff17.0.0.1:8080") is False
    assert same_origin_as_host(
        "http://localhost:8080", "\u217cocalhost:8080") is False
    assert same_origin_as_host(
        "http://localhost:8080", "localhost\u3002:8080") is False
    # Referer / urls 同源面同口径。
    assert referer_same_origin_as_host(
        "http://\u217cocalhost:8080/admin",
        "localhost:8080") is False
    assert urls_same_origin(
        "http://\u217cocalhost/a", "http://localhost/b") is False
    # 真 IDN 保留（配置面 Unicode 主机 → punycode）。
    assert canonical_origin_or_empty(
        "http://m\u00fcnchen.example:8080"
    ) == "http://xn--mnchen-3ya.example:8080"
    assert canonical_origin_or_empty(
        "http://caf\u00e9.example:8080"
    ) == "http://xn--caf-dma.example:8080"
    assert canonical_origin_or_empty(
        "http://\u4e2d\u6587.example:8080"
    ) == "http://xn--fiq228c.example:8080"
    assert same_origin_as_host(
        "http://xn--mnchen-3ya.example:8080",
        "m\u00fcnchen.example:8080") is True
    # 规范形不变。
    assert canonical_origin_or_empty(
        "http://localhost.:8080") == "http://localhost:8080"
    assert canonical_origin_or_empty(
        "http://127.0.0.1:8080") == "http://127.0.0.1:8080"


def test_non_ascii_digit_port_rejected_not_crash():
    from src.common.origin_value import (
        canonical_origin_or_empty,
        same_origin_as_host,
    )
    from src.common.url_parse import UrlParseError, parse_absolute_url

    for port in ("\u2460\u2461", "\u00b2", "\uff18\uff10\uff18\uff10",
                 "\u0668\u0660\u0668\u0660"):
        origin = f"http://example.com:{port}"
        # 不崩、fail-closed 读空。
        assert canonical_origin_or_empty(origin) == "", repr(origin)
        assert same_origin_as_host(
            "http://example.com:8080",
            f"example.com:{port}") is False, repr(port)
        try:
            parse_absolute_url(origin)
        except UrlParseError:
            pass
        else:
            raise AssertionError(repr(origin))
    assert canonical_origin_or_empty(
        "http://example.com:8080") == "http://example.com:8080"


def test_referer_encoded_secret_rejected_cafe_kept():
    from src.common.origin_value import referer_same_origin_as_host

    host = "127.0.0.1:8080"
    for value in (
        "http://127.0.0.1:8080/%73k-abcdefghijklmnopqrst",
        "http://127.0.0.1:8080/%73%6b-abcdefghijklmnopqrst",
        "http://127.0.0.1:8080/%2573k-abcdefghijklmnopqrst",
        "http://127.0.0.1:8080/?q=s%5fk-abcdefghijklmnopqrst",
        "http://127.0.0.1:8080/s&lowbar;k-abcdefghijklmnopqrst",
        "http://127.0.0.1:8080/sk\u2010abcdefghijklmnopqrst",
    ):
        assert referer_same_origin_as_host(value, host) is False, repr(value)
    # café 百分编码/明文路径保留。
    assert referer_same_origin_as_host(
        "http://127.0.0.1:8080/%63af%C3%A9", host) is True
    assert referer_same_origin_as_host(
        "http://127.0.0.1:8080/caf\u00e9", host) is True
    assert referer_same_origin_as_host(
        "http://127.0.0.1:8080/admin?next=/home", host) is True
