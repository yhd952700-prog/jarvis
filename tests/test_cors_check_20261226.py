"""cors-check 2026-12-26 守卫。

1. 非浏览器序列化形 origin（大写 host/默认端口/尾随斜杠）
   配置了却永不命中浏览器 Origin，写守卫与 CORS 口径分裂。
2. ``null`` 入名单带凭据可读；``*`` 非生产反射任意来源。
3. methods/headers 通配反射、小写方法永不命中、CRLF 垃圾。
4. enabled/allow_credentials 垃圾值读开启（fail-open）。
5. 生产回环过滤只认三字面量，mapped/127.0.0.2 残留。
"""
from __future__ import annotations


def test_origin_normalization_and_rejection():
    from src.common.cors_value import normalize_cors_origins

    origins, wildcard = normalize_cors_origins([
        "https://EXAMPLE.com:443/", "null", "*",
        "https://evil.example/path",
        "https://user:pass@victim.example",
        "https://ok.example?x=1", "ftp://ok.example",
        "https://münchen.example", "http://[0:0:0:0:0:0:0:1]:3000",
        "https://ok.example", "https://ok.example:443", 123,
    ])
    assert origins == [
        "https://example.com",
        "https://xn--mnchen-3ya.example",
        "http://[::1]:3000",
        "https://ok.example",
    ]
    assert wildcard is True


def test_methods_headers_tokens():
    from src.common.cors_value import (
        normalize_cors_headers,
        normalize_cors_methods,
    )

    assert normalize_cors_methods(
        ["get", "*", "GE T", "DELETE\r\nX: y", "post", "GET"]
    ) == ["GET", "POST"]
    assert normalize_cors_headers(
        ["Authorization", "authorization", "*", "X-Custom",
         "Bad Header", "X-Bad\r\nInjected: 1"]
    ) == ["Authorization", "X-Custom"]


def test_flag_garbage_fails_closed():
    from src.common.cors_value import cors_flag_or_default

    assert cors_flag_or_default({}, "enabled", True) is True
    assert cors_flag_or_default(
        {"enabled": "maybe"}, "enabled", True) is False
    assert cors_flag_or_default(
        {"enabled": ["true"]}, "enabled", True) is False
    assert cors_flag_or_default(
        {"enabled": "false"}, "enabled", True) is False
    assert cors_flag_or_default(
        {"enabled": True}, "enabled", True) is True


def test_runtime_config_cors_surface(monkeypatch):
    import src.gateway.main as main

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.setenv(
        "JARVIS_CORS_ALLOW_ORIGINS",
        "https://EXAMPLE.com:443/,null,"
        "http://[::ffff:127.0.0.1]:3000,http://127.0.0.2:3000,"
        "https://console.example")
    runtime = main._load_runtime_config_uncached()
    # 非规范形归一命中浏览器 Origin；null 不入；生产回环
    # mapped/127.0.0.2 同滤。
    assert runtime["cors"]["allow_origins"] == [
        "https://example.com", "https://console.example"]
    assert "::ffff:7f00:1" not in runtime["trusted_hosts"]

    # 非生产通配丢弃，不反射任意来源（回落 localhost 开发名单）。
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("JARVIS_CORS_ALLOW_ORIGINS", "*")
    runtime = main._load_runtime_config_uncached()
    assert "*" not in runtime["cors"]["allow_origins"]

    # methods/headers 通配与垃圾不入，旗标垃圾关。
    monkeypatch.setenv("JARVIS_CORS_ALLOW_ORIGINS", "")
    monkeypatch.setattr(main, "_read_yaml", lambda path: {
        "server": {"cors": {
            "allow_origins": ["https://console.example"],
            "allow_methods": ["get", "*"],
            "allow_headers": ["Authorization", "*"],
            "enabled": "maybe",
            "allow_credentials": "maybe",
        }}})
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["allow_methods"] == ["GET"]
    assert runtime["cors"]["allow_headers"] == ["Authorization"]
    assert runtime["cors"]["enabled"] is False
    assert runtime["cors"]["allow_credentials"] is False


def test_production_wildcard_still_refused(monkeypatch):
    import src.gateway.main as main

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JARVIS_CORS_ALLOW_ORIGINS", "*")
    runtime = main._load_runtime_config_uncached()
    # 保留标记供 get_app 启动拒绝口径不变。
    assert runtime["cors"]["allow_origins"] == ["*"]
