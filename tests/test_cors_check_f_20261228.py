"""cors-check-f 2026-12-28 守卫（残留新形状）。

1. max_age 分数字符（½/⅓）让 unicodedata.digit 抛
   ValueError 崩配置加载；显式零的 000/+0/-0/换行填充/
   Decimal(0) 形读默认 600 放宽预检缓存。
2. 编码通配（%2a/&#42;/&ast;/\\u002a）与星形字符
   （⁎/✳/✴/❋/⁂）不算 wildcard_seen，生产启动拒绝被绕。
3. legacy 无分号实体影子键（allow&lowbarorigins/
   max&lowbarage）判定不认（unknown 整节关只在 main，
   权威面 entry/flag 仍与 exact 口径分裂）。
4. 百分编码 method/header token（G%45T/X-%41）照入名单
   永不命中浏览器预检、骑预检响应。
5. 判定帽被垃圾吃光藏真条目：10001 条无效 origin
   （空标签/坏端口/path/userinfo/secret 主机）藏真
   origin，secret 形 method/header 垃圾藏 GET/
   Authorization。
"""
from __future__ import annotations


def test_max_age_fraction_crash_and_zero_shapes():
    from decimal import Decimal
    from fractions import Fraction

    from src.common.cors_value import cors_max_age_or_default

    for bad in ("½", "⅓", "¼", "½00"):
        assert cors_max_age_or_default(bad) == 600, bad
    for zero in ("000", "+0", "-0", "0\n", "0\r\n",
                 "0\u200b", "\u200b0", "00.0",
                 Decimal(0), Fraction(0, 1)):
        assert cors_max_age_or_default(zero) == 0, zero
    assert cors_max_age_or_default(600) == 600
    assert cors_max_age_or_default("600") == 600
    assert cors_max_age_or_default(-1) == 600
    assert cors_max_age_or_default(1.5) == 600


def test_encoded_and_star_wildcard_seen(monkeypatch):
    from src.common.cors_value import normalize_cors_origins

    for bad in ("%2a", "%252a", "&#42;", "&ast;",
                "\\u002a", "https://%2a.example.com",
                "⁎", "✳", "✴", "❋", "⁂"):
        origins, wildcard = normalize_cors_origins([bad])
        assert origins == [] and wildcard is True, bad
    origins, wildcard = normalize_cors_origins(
        ["https://console.example"])
    assert origins == ["https://console.example"]
    assert wildcard is False
    # env 编码通配在生产仍须被看见（启动拒绝标记）。
    import src.gateway.main as main
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JARVIS_CORS_ALLOW_ORIGINS", "%2a")
    monkeypatch.setattr(
        main, "_read_yaml",
        lambda path: {"server": {"cors": {}}})
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["allow_origins"] == ["*"]


def test_legacy_entity_shadow_keys():
    from src.common.cors_value import (
        cors_config_entry, cors_flag_or_default)

    assert cors_flag_or_default(
        {"allow_credentials": True,
         "allow&lowbarcredentials": False},
        "allow_credentials", True) is False
    for key in ("allow&lowbarorigins",
                "allow&UnderBarorigins"):
        assert cors_config_entry(
            {key: []}, "allow_origins") == (True, None), key
    assert cors_config_entry(
        {"max&lowbarage": 0}, "max_age") == (True, None)
    assert cors_config_entry(
        {"note": "fish & chips"}, "allow_origins") == (
            False, None)


def test_percent_encoded_tokens_rejected():
    from src.common.cors_value import (
        normalize_cors_headers, normalize_cors_methods)

    assert normalize_cors_methods(["G%45T", "GET"]) == ["GET"]
    assert normalize_cors_headers(
        ["X-%41", "Authorization"]) == ["Authorization"]
    assert normalize_cors_methods(["M-SEARCH"]) == ["M-SEARCH"]
    assert normalize_cors_headers(
        ["X-Custom_Thing"]) == ["X-Custom_Thing"]


def test_judged_cap_garbage_hides_valid():
    from src.common.cors_value import (
        normalize_cors_headers, normalize_cors_methods,
        normalize_cors_origins)

    for junk in (
            [f"https://{i}..example" for i in range(10001)],
            [f"https://h{i}.example:99999"
             for i in range(10001)],
            [f"https://h{i}.example/path"
             for i in range(10001)],
            [f"https://u{i}@h.example" for i in range(10001)],
            [f"https://sk-{i:020d}.example"
             for i in range(10001)]):
        origins, wildcard = normalize_cors_origins(
            junk + ["https://real.example.com"])
        assert origins == ["https://real.example.com"]
        assert wildcard is False
    assert normalize_cors_methods(
        [f"sk-{i:020d}" for i in range(10001)]
        + ["GET"]) == ["GET"]
    assert normalize_cors_headers(
        [f"X-sk-{i:020d}" for i in range(10001)]
        + ["Authorization"]) == ["Authorization"]
