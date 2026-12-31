"""cors-check-c 2026-12-28 守卫（残留影子/一致性）。

1. secret/拆分 secret 形 method/header 照入名单，下发
   Access-Control-Allow-Methods/Headers 并骑日志。
2. 通配在 100 条封顶之后出现漏检 wildcard_seen，生产
   启动拒绝口径被绕；全角/子域通配形不算通配。
3. enabled/allow_credentials 影子重复键（Enabled/全角/
   allow-credentials）与 exact 键并存，影子 false 被无视。
4. 显式写坏的 origins/methods/headers 全被滤空后回退
   localhost/默认方法/默认令牌头，显式配置反被放宽。
"""
from __future__ import annotations

SECRET = "sk-" + "a" * 40


def test_secret_methods_headers_rejected():
    from src.common.cors_value import (
        normalize_cors_headers, normalize_cors_methods)

    assert normalize_cors_headers(
        [SECRET, "s.k-" + "a" * 40, "sk_-" + "a" * 40,
         "Authorization", "X-Jarvis-Token"]) == [
        "Authorization", "X-Jarvis-Token"]
    assert normalize_cors_methods(
        ["sk-" + "a" * 10, "GET", "POST"]) == ["GET", "POST"]


def test_wildcard_seen_past_cap_and_shadow_forms():
    from src.common.cors_value import normalize_cors_origins

    origins, wildcard = normalize_cors_origins(
        [f"https://a{i}.example.com" for i in range(100)] + ["*"])
    assert len(origins) == 100
    assert wildcard is True
    for bad in ("＊", "∗", "https://*", "*.example.com",
                "https://*.example.com"):
        origins, wildcard = normalize_cors_origins(
            [bad, "https://console.example"])
        assert origins == ["https://console.example"], bad
        assert wildcard is True, bad


def test_flag_shadow_duplicate_fail_closed():
    from src.common.cors_value import cors_flag_or_default

    assert cors_flag_or_default(
        {"enabled": True, "Enabled": False}, "enabled", True) is False
    assert cors_flag_or_default(
        {"enabled": True, "ｅｎａｂｌｅｄ": False},
        "enabled", True) is False
    assert cors_flag_or_default(
        {"allow_credentials": True, "allow-credentials": False},
        "allow_credentials", True) is False
    assert cors_flag_or_default(
        {"enabled": True, "enabled ": False}, "enabled", True) is False
    # 无影子重复照常。
    assert cors_flag_or_default({"enabled": True}, "enabled", False) is True
    assert cors_flag_or_default({}, "enabled", True) is True


def test_explicit_invalid_cors_not_widened_to_defaults(monkeypatch):
    import src.gateway.main as main

    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.delenv("JARVIS_CORS_ALLOW_ORIGINS", raising=False)
    monkeypatch.setattr(main, "_read_yaml", lambda path: {
        "server": {"cors": {
            "allow_origins": ["not-an-origin"],
            "allow_methods": ["*"],
            "allow_headers": ["*"],
        }}})
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["allow_origins"] == []
    assert runtime["cors"]["allow_methods"] == []
    assert runtime["cors"]["allow_headers"] == []

    # 缺席仍读 shipped 默认（不误伤无配置部署）。
    monkeypatch.setattr(main, "_read_yaml", lambda path: {})
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["allow_origins"] == [
        "http://localhost:3000", "http://localhost:5173"]
    assert "GET" in runtime["cors"]["allow_methods"]
    assert "Authorization" in runtime["cors"]["allow_headers"]
