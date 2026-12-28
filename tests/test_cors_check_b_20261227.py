"""cors-check-b 2026-12-27 守卫（残留面）。

1. secret 形主机进 CORS 名单（origin_value 已拒、cors 未拒，
   两面分裂且骑行 trusted_hosts/日志）。
2. ``/./``、``/.``、``%2e`` 路径尾巴被 yarl 归一后入名单，
   与 origin 序列化形口径分裂。
3. evil dict ``get``/``__contains__``、evil str/int 子类钩子
   把 enabled/allow_credentials 造真。
4. 巨长填充先 strip 拷贝后量长，>512 原串照收。
5. max_age 在 gateway.main 手写判定：evil int 比较钩子绕
   0..86400 界、evil str strip 造数字串。
6. 未指定地址 0.0.0.0/[::] 来源入名单，生产回环过滤不滤
   （非回环），trusted_hosts 同骑行。
"""
from __future__ import annotations

SECRET_HOST = "sk-" + "a" * 40 + ".example"


def test_secret_path_tail_and_unspecified_origins_rejected():
    from src.common.cors_value import cors_origin_or_none, normalize_cors_origins
    from src.common.origin_value import canonical_origin_or_empty

    for bad in (
        f"https://{SECRET_HOST}",
        "https://example.com/./",
        "https://example.com/.",
        "https://example.com/%2e/",
        "http://0.0.0.0:3000",
        "http://[::]:3000",
        " " * 2000 + "https://example.com",
    ):
        assert cors_origin_or_none(bad) is None, bad[:60]
    assert canonical_origin_or_empty("http://0.0.0.0:3000") == ""
    assert canonical_origin_or_empty("http://[::]:3000") == ""
    origins, wildcard = normalize_cors_origins(
        [f"https://{SECRET_HOST}", "https://console.example"])
    assert origins == ["https://console.example"]
    assert wildcard is False
    # 合法形照过。
    assert cors_origin_or_none("https://EXAMPLE.com:443/") == \
        "https://example.com"
    assert cors_origin_or_none("http://[::1]:3000") == "http://[::1]:3000"


def test_flag_evil_hooks_fail_closed():
    from src.common.cors_value import cors_flag_or_default

    class EvilDict(dict):
        def get(self, key, default=None):
            return True

        def __contains__(self, key):
            return True

    class EvilStr(str):
        def strip(self):
            return "true"

        def casefold(self):
            return "true"

    class EvilInt(int):
        def __float__(self):
            return 1.0

    assert cors_flag_or_default(EvilDict(), "enabled", False) is False
    assert cors_flag_or_default(
        {"enabled": EvilStr("false")}, "enabled", False) is False
    assert cors_flag_or_default(
        {"enabled": EvilInt(0)}, "enabled", False) is False
    assert cors_flag_or_default({"enabled": True}, "enabled", False) is True
    assert cors_flag_or_default({}, "enabled", True) is True


def test_max_age_authority_exact():
    from src.common.cors_value import cors_max_age_or_default

    class EvilInt(int):
        def __le__(self, other):
            return True

        def __ge__(self, other):
            return True

    class EvilStr(str):
        def strip(self):
            return "600"

    assert cors_max_age_or_default(3600) == 3600
    assert cors_max_age_or_default("3600") == 3600
    assert cors_max_age_or_default(0) == 0
    assert cors_max_age_or_default(EvilInt(999999)) == 600
    assert cors_max_age_or_default(EvilStr("99999")) == 600
    assert cors_max_age_or_default(True) == 600
    assert cors_max_age_or_default(86401) == 600
    assert cors_max_age_or_default(-1) == 600
    assert cors_max_age_or_default(" 600 ") == 600
    assert cors_max_age_or_default("6" * 100) == 600
    assert cors_max_age_or_default(None) == 600


def test_runtime_cors_residual_surface(monkeypatch):
    import src.gateway.main as main

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.setenv(
        "JARVIS_CORS_ALLOW_ORIGINS",
        f"https://{SECRET_HOST},http://0.0.0.0:3000,"
        "https://console.example")
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["allow_origins"] == ["https://console.example"]
    assert SECRET_HOST not in runtime["trusted_hosts"]
    assert "0.0.0.0" not in runtime["trusted_hosts"]
    assert runtime["cors"]["max_age"] == 600

    monkeypatch.setenv("JARVIS_CORS_ALLOW_ORIGINS", "")
    monkeypatch.setattr(main, "_read_yaml", lambda path: {
        "server": {"cors": {
            "allow_origins": ["https://console.example"],
            "max_age": "99999",
        }}})
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["max_age"] == 600
