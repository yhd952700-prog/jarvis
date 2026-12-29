"""cors-check-e 2026-12-28 守卫（残留新形状）。

1. 实体/百分编码影子键（allow&#95;origins、en&#97;bled、
   c&#111;rs 节）被无视，显式限制回退默认/旗标 false 被
   exact true 盖掉。
2. 超长分隔影子键（>128 字符）与 10001 条垃圾键前缀
   藏掉影子键，判定扫描封顶被垃圾吃光。
3. 10001 条垃圾条目前缀藏掉其后的 *（生产启动拒绝被
   绕）与真 origin/method/header；env origins 同病。
4. 显式非 dict 的 server/cors 节（cors: false 等）与
   cors 节内未知键（allow_origin 单数拼写）被无视，
   回退 localhost/令牌头/凭据开的默认全开。
5. max_age 显式零的 typed/编码形（false、0.0、&#48;、
   上标０）读默认 600，放宽预检缓存。
"""
from __future__ import annotations


def _runtime(monkeypatch, doc, env="development"):
    import src.gateway.main as main

    monkeypatch.setenv("APP_ENV", env)
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.delenv("JARVIS_CORS_ALLOW_ORIGINS", raising=False)
    monkeypatch.setattr(main, "_read_yaml", lambda path: doc)
    return main._load_runtime_config_uncached()


def test_encoded_shadow_keys_fail_closed(monkeypatch):
    from src.common.cors_value import (
        cors_config_entry, cors_flag_or_default)

    for key in ("allow&#95;origins", "allow%5forigins",
                "&#97;llow_origins", "allow%255forigins"):
        assert cors_config_entry(
            {key: []}, "allow_origins") == (True, None), key
    # 编码影子旗标 false 不得被 exact true 盖掉；
    # 只有编码影子键时也不得回退默认开。
    assert cors_flag_or_default(
        {"enabled": True, "en&#97;bled": False},
        "enabled", True) is False
    assert cors_flag_or_default(
        {"en&#97;bled": False}, "enabled", True) is False
    # 编码影子节：显式限制不得回退默认全开。
    for doc in (
            {"server": {"c&#111;rs": {"enabled": False}}},
            {"s&#101;rver": {"cors": {"enabled": False}}}):
        runtime = _runtime(monkeypatch, doc)
        assert runtime["cors"]["enabled"] is False
        assert runtime["cors"]["allow_origins"] == []
        assert runtime["cors"]["allow_headers"] == []


def test_long_and_garbage_hidden_shadow_keys():
    from src.common.cors_value import (
        cors_config_entry, cors_flag_or_default)

    long_key = "allow" + "_" * 200 + "origins"
    assert cors_config_entry(
        {long_key: []}, "allow_origins") == (True, None)
    cfg = {f"junk{i}": 1 for i in range(10001)}
    cfg["allow-origins"] = []
    assert cors_config_entry(cfg, "allow_origins") == (True, None)
    cfg = {f"junk{i}": 1 for i in range(10001)}
    cfg["enabled"] = True
    cfg["Enabled"] = False
    assert cors_flag_or_default(cfg, "enabled", True) is False
    # 普通未知键不误判影子。
    assert cors_config_entry(
        {"note": "fish & chips", "coverage": "100%"},
        "allow_origins") == (False, None)


def test_wildcard_and_valid_after_garbage_prefix(monkeypatch):
    from src.common.cors_value import (
        normalize_cors_headers, normalize_cors_methods,
        normalize_cors_origins)

    origins, wildcard = normalize_cors_origins(
        ["junk"] * 10001 + ["*"])
    assert origins == [] and wildcard is True
    origins, wildcard = normalize_cors_origins(
        ["junk"] * 10001 + ["＊"])
    assert origins == [] and wildcard is True
    origins, wildcard = normalize_cors_origins(
        ["junk"] * 10001 + ["https://console.example"])
    assert origins == ["https://console.example"]
    assert wildcard is False
    assert normalize_cors_methods(
        ["bad method"] * 10001 + ["GET"]) == ["GET"]
    assert normalize_cors_headers(
        ["bad header"] * 10001 + ["Authorization"]) == [
        "Authorization"]
    # env origins：垃圾前缀后的 * 在生产仍须被看见
    # （启动拒绝标记），不得静默丢弃。
    import src.gateway.main as main
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv(
        "JARVIS_CORS_ALLOW_ORIGINS",
        ",".join(["junk"] * 10001 + ["*"]))
    monkeypatch.setattr(
        main, "_read_yaml",
        lambda path: {"server": {"cors": {}}})
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["allow_origins"] == ["*"]


def test_explicit_garbage_section_and_unknown_key(monkeypatch):
    for doc in (
            {"server": {"cors": False}},
            {"server": {"cors": "disabled"}},
            {"server": {"cors": []}},
            {"server": False},
            {"server": "x"},
            {"server": {"cors": {"allow_origin": []}}},
            {"server": {"cors": {
                "allow_credential": False}}}):
        runtime = _runtime(monkeypatch, doc)
        assert runtime["cors"]["enabled"] is False, doc
        assert runtime["cors"]["allow_origins"] == [], doc
        assert runtime["cors"]["allow_headers"] == [], doc
        assert runtime["cors"]["allow_credentials"] is False, doc
    # 合法 exact 配置保留，server 节其他键不误伤。
    runtime = _runtime(monkeypatch, {"server": {
        "cors": {
            "enabled": True,
            "allow_origins": ["https://console.example"],
            "allow_methods": ["GET"],
            "allow_headers": ["Authorization"],
            "allow_credentials": False,
            "max_age": 60,
        },
        "rate_limit": {"enabled": True},
    }})
    assert runtime["cors"]["enabled"] is True
    assert runtime["cors"]["allow_origins"] == [
        "https://console.example"]
    assert runtime["cors"]["allow_methods"] == ["GET"]
    assert runtime["cors"]["max_age"] == 60


def test_max_age_explicit_zero_shapes():
    from src.common.cors_value import cors_max_age_or_default

    assert cors_max_age_or_default(False) == 0
    assert cors_max_age_or_default(0.0) == 0
    assert cors_max_age_or_default("0.0") == 0
    assert cors_max_age_or_default("&#48;") == 0
    assert cors_max_age_or_default("⁰") == 0
    assert cors_max_age_or_default(600.0) == 600
    assert cors_max_age_or_default(600) == 600
    # 非规范/垃圾仍读默认，不猜（d 批口径保留）。
    assert cors_max_age_or_default("+600") == 600
    assert cors_max_age_or_default(-1) == 600
    assert cors_max_age_or_default(1.5) == 600
