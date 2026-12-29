"""cors-check-g 2026-12-28 守卫（残留新形状）。

1. max_age Decimal NaN/sNaN 比较抛 InvalidOperation 崩
   配置加载；显式零的科学/进制/点形/关词形读默认 600
   放宽预检缓存。
2. origin 巨型端口数字 int 转换超限崩配置加载。
3. 星形字符（✢/✦/★/☆/⋆/⁑ 等）与编码通配
   （&ast 无分号/&star;/&bigstar;/%u002a/全角百分/
   过长 UTF-8 %c0%aa）不算 wildcard_seen，生产启动
   拒绝被绕。
4. leet 影子键（enab1ed/a11ow_origins/allow_0rigins/
   max_4ge）权威 entry/flag 判定不认（unknown 整节关
   只在 main，权威面与 exact 口径分裂，同 f 先例）。
5. 预筛放行的无效 origin（超长标签/标签尾连字符/
   坏 punycode/坏 IPv6）吃光判定帽藏真 origin，且
   secret 判定逐条昂贵；廉价形状须先判。
"""
from __future__ import annotations


def test_max_age_decimal_nan_and_zero_shapes():
    from decimal import Decimal

    from src.common.cors_value import cors_max_age_or_default

    for bad in (Decimal("NaN"), Decimal("sNaN"),
                Decimal("Infinity"), Decimal("-Infinity")):
        assert cors_max_age_or_default(bad) == 600, bad
    for zero in ("0e0", "0E5", "0x0", "0o0", "0b0", "0.",
                 ".0", "-.0", "+0.0e10", "0_0",
                 "false", "off", "zero"):
        assert cors_max_age_or_default(zero) == 0, zero
    assert cors_max_age_or_default(600) == 600
    assert cors_max_age_or_default("600") == 600
    assert cors_max_age_or_default("maybe") == 600
    assert cors_max_age_or_default(Decimal(600)) == 600


def test_huge_port_no_crash():
    from src.common.cors_value import normalize_cors_origins

    for bad in ("https://h.example:" + "9" * 5000,
                "https://[::1]:" + "9" * 5000):
        origins, wildcard = normalize_cors_origins([bad])
        assert origins == [] and wildcard is False
    origins, _ = normalize_cors_origins(
        ["https://h.example:000443"])
    assert origins == ["https://h.example"]


def test_star_and_encoded_wildcard_seen():
    from src.common.cors_value import normalize_cors_origins

    for bad in ("⁑", "✢", "✣", "✤", "✥", "✦", "✧",
                "✩", "✪", "✫", "✬", "✭", "✮", "✯",
                "✰", "✲", "✵", "✿", "❀", "❁", "❄",
                "❅", "❆", "❇", "❈", "❉", "٭", "★",
                "☆", "✡", "⍟", "⋆",
                "&ast", "&star;", "&bigstar;", "&Star;",
                "%u002a", "％2a", "%２a", "%2ａ",
                "%c0%aa"):
        origins, wildcard = normalize_cors_origins([bad])
        assert origins == [] and wildcard is True, bad
    origins, wildcard = normalize_cors_origins(
        ["https://console.example"])
    assert origins == ["https://console.example"]
    assert wildcard is False


def test_leet_shadow_keys():
    from src.common.cors_value import (
        cors_config_entry, cors_flag_or_default)

    assert cors_flag_or_default(
        {"enabled": True, "enab1ed": False},
        "enabled", True) is False
    assert cors_flag_or_default(
        {"allow_credentials": True,
         "allow_credentia1s": False},
        "allow_credentials", True) is False
    for key in ("a11ow_origins", "allow_0rigins",
                "allow_or1gins"):
        assert cors_config_entry(
            {key: []}, "allow_origins") == (True, None), key
    assert cors_config_entry(
        {"max_4ge": 0}, "max_age") == (True, None)
    assert cors_config_entry(
        {"note": "fish & chips"}, "allow_origins") == (
            False, None)


def test_prescreen_invalid_junk_hides_valid(monkeypatch):
    import src.common.cors_value as cors_value
    from src.common.cors_value import normalize_cors_origins

    # Isolate the judged-cap logic from the expensive
    # secret judgement; prescreen shape is the subject.
    monkeypatch.setattr(
        cors_value, "_secret_shaped", lambda text: False)
    for junk in (
            [f"https://{'a' * 64}{i}.example"
             for i in range(10001)],
            [f"https://h{i}-.example" for i in range(10001)],
            [f"https://h.-x{i}.example"
             for i in range(10001)],
            [f"https://xn--{i}.example"
             for i in range(10001)],
            [f"https://[::ffff:999.0.{i // 250}.{i % 250}]"
             for i in range(10001)]):
        origins, wildcard = normalize_cors_origins(
            junk + ["https://real.example.com"])
        assert origins == ["https://real.example.com"]
        assert wildcard is False
    origins, _ = normalize_cors_origins(
        ["https://xn--bcher-kva.example",
         "https://[::1]", "https://exa_mple.example"])
    assert origins == ["https://xn--bcher-kva.example",
                       "https://[::1]",
                       "https://exa_mple.example"]
