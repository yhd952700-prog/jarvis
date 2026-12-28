"""cors-check-d 2026-12-28 守卫（残留影子/一致性）。

1. exact bool 旗标依赖 TS 核，核不可用时 true 反读关、
   缺席却读默认开；camel 影子旗标须同口径 fail-closed。
2. 影子 allow-origins/allow-methods/allow-headers/max-age
   与影子 CORS/Server 节被无视，回退 localhost/默认方法/
   令牌头/600，显式限制反被放宽；exact+影子冲突同病。
3. 星号形 origin（**、*://、*example.com）不算
   wildcard_seen，生产启动拒绝被绕；1000 条垃圾前缀
   藏掉其后的 * 与真 origin/method/header。
4. 百分编码拆分 secret 头照入名单下发预检响应。
5. 边缘标点 method/header 照入永不命中；影子空白填充
   被 Python strip 吞掉照收。
6. max_age 全角０显式零读默认 600，非规范拼写照收。
"""
from __future__ import annotations


def test_exact_bool_flag_and_camel_shadow():
    from src.common.cors_value import cors_flag_or_default

    # exact bool 是 typed fact，不靠 TS 核判定。
    assert cors_flag_or_default(
        {"enabled": True}, "enabled", False) is True
    assert cors_flag_or_default(
        {"enabled": False}, "enabled", True) is False
    assert cors_flag_or_default({}, "enabled", True) is True
    assert cors_flag_or_default(
        {"enabled": "maybe"}, "enabled", True) is False
    # camel 影子重复与 exact 并存 fail-closed。
    assert cors_flag_or_default(
        {"allow_credentials": True, "allowCredentials": False},
        "allow_credentials", True) is False


def _runtime(monkeypatch, doc, env="development"):
    import src.gateway.main as main

    monkeypatch.setenv("APP_ENV", env)
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.delenv("JARVIS_CORS_ALLOW_ORIGINS", raising=False)
    monkeypatch.setattr(main, "_read_yaml", lambda path: doc)
    return main._load_runtime_config_uncached()


def test_shadow_cors_keys_not_widened_to_defaults(monkeypatch):
    runtime = _runtime(monkeypatch, {"server": {"cors": {
        "allow-origins": ["https://console.example"],
        "allowMethods": ["GET"],
        "allow_headers ": ["X-A"],
        "max-age": 0,
    }}})
    assert runtime["cors"]["allow_origins"] == []
    assert runtime["cors"]["allow_methods"] == []
    assert runtime["cors"]["allow_headers"] == []
    assert runtime["cors"]["max_age"] == 0

    # exact + 影子冲突：影子限制不得被无视放宽。
    runtime = _runtime(monkeypatch, {"server": {"cors": {
        "allow_origins": ["https://a.example"],
        "allow-origins": ["https://b.example"],
        "allow_methods": ["GET", "POST"],
        "allow-methods": ["GET"],
        "max_age": 600,
        "maxAge": 0,
    }}})
    assert runtime["cors"]["allow_origins"] == []
    assert runtime["cors"]["allow_methods"] == []
    assert runtime["cors"]["max_age"] == 0

    # 影子 CORS / Server 节：显式限制不得回退默认全开。
    for doc in (
            {"server": {"CORS": {
                "allow_origins": ["https://console.example"],
                "enabled": False}}},
            {"Server": {"cors": {
                "allow_origins": ["https://console.example"],
                "enabled": False}}}):
        runtime = _runtime(monkeypatch, doc)
        assert runtime["cors"]["enabled"] is False
        assert runtime["cors"]["allow_origins"] == []
        assert runtime["cors"]["allow_headers"] == []


def test_wildcard_forms_and_garbage_prefix():
    from src.common.cors_value import (
        normalize_cors_headers, normalize_cors_methods,
        normalize_cors_origins)

    for bad in ("**", "*://example.com",
                "https://*example.com", "https://exam*ple.com",
                "*example.com", "example.*"):
        origins, wildcard = normalize_cors_origins(
            [bad, "https://console.example"])
        assert origins == ["https://console.example"], bad
        assert wildcard is True, bad
    origins, wildcard = normalize_cors_origins(
        ["junk"] * 1000 + ["*"])
    assert origins == [] and wildcard is True
    origins, wildcard = normalize_cors_origins(
        ["junk"] * 1000 + ["https://console.example"])
    assert origins == ["https://console.example"]
    assert wildcard is False
    assert normalize_cors_methods(
        ["bad method"] * 1000 + ["GET"]) == ["GET"]
    assert normalize_cors_headers(
        ["bad header"] * 1000 + ["Authorization"]) == [
        "Authorization"]


def test_encoded_split_secret_headers_rejected():
    from src.common.cors_value import normalize_cors_headers

    assert normalize_cors_headers([
        "%73k-" + "a" * 40, "s%6b-" + "a" * 40,
        "%67hp_" + "a" * 40, "Authorization",
        "X-Jarvis-Token"]) == ["Authorization", "X-Jarvis-Token"]


def test_edge_punctuation_and_shadow_padding_rejected():
    from src.common.cors_value import (
        normalize_cors_headers, normalize_cors_methods)

    assert normalize_cors_methods(
        [".GET", "-POST", "PUT.", "(DELETE)",
         "\u00a0GET\u00a0", "M-SEARCH", "GET"]) == [
        "M-SEARCH", "GET"]
    assert normalize_cors_headers(
        [".Authorization", "-X-Token", "X-Token.",
         "\u3000X-A\u3000", "X-Custom", "Authorization"]) == [
        "X-Custom", "Authorization"]


def test_max_age_shadow_zero_and_canonical():
    from src.common.cors_value import cors_max_age_or_default

    assert cors_max_age_or_default("０") == 0
    assert cors_max_age_or_default("６００") == 600
    assert cors_max_age_or_default(0) == 0
    assert cors_max_age_or_default("600") == 600
    # 非规范拼写读默认，不猜。
    assert cors_max_age_or_default("+600") == 600
    assert cors_max_age_or_default("0600") == 600
    assert cors_max_age_or_default("6_00") == 600
    assert cors_max_age_or_default(-1) == 600
