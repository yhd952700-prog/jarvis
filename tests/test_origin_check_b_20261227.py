"""origin-check-b 2026-12-27 守卫（探针先实证）。

1. relay ``origin_is_own`` 手写第二份 Origin 判定（字符串
   等值比 authority）：无效端口/垃圾 Host/双点/secret 形/
   巨长主机只要 Origin 与 Host 同串就读自家；反之默认端口
   省略、尾点、IPv6 规范形、IDN 的真自家来源被误拒。
   与 origin_value 唯一权威口径分裂。
2. ``urls_same_origin(allow_upgrade="false")`` 假值字符串
   真值放行 http→https 升级同源（凭据保留面）。
3. secret 形主机进 canonical Origin（allowed_origins/日志
   骑行）；巨长空白填充 Origin/Host 先 strip 拷贝后才量长。
4. 回环放行端口判定在 gateway.main 手写等值：bool/float/
   evil int 端口照放行；同源回环 docker 路 client_host/
   raw_host evil strip 钩子造私有 IP/回环 Host，容器
   raw_host 更直接崩面。
"""
from __future__ import annotations

SECRET_HOST = "sk-1234567890abcdefghijklmnopqrstuv.example.com"


def test_relay_origin_judgement_single_authority():
    from src.common.relay_value import origin_is_own

    # 垃圾同串不再读自家（无效端口/双冒号/双点/secret/巨长）。
    for origin, host in (
        ("http://192.168.1.5:99999", "192.168.1.5:99999"),
        ("http://host:80:80", "host:80:80"),
        ("http://a..b:8080", "a..b:8080"),
        (f"http://{SECRET_HOST}:8080", f"{SECRET_HOST}:8080"),
        ("http://" + "a" * 100000 + ":8080", "a" * 100000 + ":8080"),
        ("https://192.168.1.5:8080", "192.168.1.5:8080"),
        ("http://evil.example:8080", "192.168.1.5:8080"),
    ):
        assert origin_is_own([origin], [host]) is False, origin
    # Referer 同口径：无效端口/userinfo/fragment 不读自家。
    for referer in ("http://192.168.1.5:99999/x",
                    "http://u:p@192.168.1.5:8080/x",
                    "http://192.168.1.5:8080/x#frag",
                    f"http://{SECRET_HOST}:8080/x"):
        assert origin_is_own(
            [], ["192.168.1.5:8080"], [], [referer]) is False, referer
    # 真自家规范变体认得：默认端口省略/尾点/IPv6 规范形/IDN。
    for origin, host in (
        ("http://192.168.1.5", "192.168.1.5:80"),
        ("http://192.168.1.5:8080", "192.168.1.5:8080"),
        ("http://myhost.local.:8080", "myhost.local:8080"),
        ("http://[0:0::1]:8080", "[::1]:8080"),
    ):
        assert origin_is_own([origin], [host]) is True, origin
    assert origin_is_own(
        [], ["192.168.1.5:8080"], [],
        ["http://192.168.1.5:8080/pair?x=1"]) is True
    # Sec-Fetch-Site 既有口径不破。
    assert origin_is_own([], ["192.168.1.5:8080"],
                         ["cross-site"]) is False
    assert origin_is_own([], ["192.168.1.5:8080"],
                         ["same-origin"]) is True
    assert origin_is_own([], ["192.168.1.5:8080"],
                         ["same-origin", "cross-site"]) is False


def test_upgrade_flag_exact_and_secret_host_rejected():
    from src.common.origin_value import (
        canonical_origin_or_empty,
        same_origin_as_host,
        urls_same_origin,
    )

    for flag in ("false", 1, [True], None):
        assert urls_same_origin(
            "http://h.example", "https://h.example",
            allow_upgrade=flag) is False, flag
    assert urls_same_origin(
        "http://h.example", "https://h.example",
        allow_upgrade=True) is True
    assert canonical_origin_or_empty(
        f"https://{SECRET_HOST}") == ""
    assert same_origin_as_host(
        f"https://{SECRET_HOST}", SECRET_HOST) is False
    # 巨长填充先量长后 strip，不拷贝整段。
    assert canonical_origin_or_empty(
        " " * 100000 + "https://example.com") == ""
    assert same_origin_as_host(
        "https://example.com", " " * 100000 + "example.com") is False
    # 合法形照过。
    assert canonical_origin_or_empty(
        "https://example.com") == "https://example.com:443"
    assert same_origin_as_host(
        "https://example.com", "example.com:443") is True


def test_loopback_allowed_exact_port():
    from src.common.origin_value import loopback_origin_allowed

    assert loopback_origin_allowed(
        "http://127.0.0.1:8080", 8080, "127.0.0.1") is True
    assert loopback_origin_allowed(
        "http://localhost", 80, "::1") is True

    class EvilInt(int):
        def __eq__(self, other):
            return True

    for port in (True, 8080.0, "8080", EvilInt(1), 0, 99999, None):
        assert loopback_origin_allowed(
            "http://127.0.0.1:8080", port, "127.0.0.1") is False, port
    assert loopback_origin_allowed(
        "http://127.0.0.1:1", True, "127.0.0.1") is False


def test_same_origin_loopback_evil_hooks():
    from src.common.origin_value import same_origin_loopback_allowed

    assert same_origin_loopback_allowed(
        "http://127.0.0.1:8080", "127.0.0.1:8080", "127.0.0.1",
        forwarded=False, docker_gateway_enabled=False) is True

    class EvilStr(str):
        def strip(self, *args):
            return "192.168.1.5"

    class EvilHost(str):
        def strip(self, *args):
            return "127.0.0.1:8080"

    # evil client strip 造私有 IP 不走 docker 路。
    assert same_origin_loopback_allowed(
        "http://127.0.0.1:8080", "127.0.0.1:8080",
        EvilStr("8.8.8.8"), forwarded=False,
        docker_gateway_enabled=True) is False
    # evil raw_host strip 造回环 Host 不放行；容器不崩。
    assert same_origin_loopback_allowed(
        "http://127.0.0.1:8080", EvilHost("evil.example"),
        "127.0.0.1", forwarded=False,
        docker_gateway_enabled=False) is False
    assert same_origin_loopback_allowed(
        "http://127.0.0.1:8080", ["127.0.0.1:8080"], "127.0.0.1",
        forwarded=False, docker_gateway_enabled=False) is False
    # forwarded 垃圾不读未转发（docker 路 fail-closed）。
    for forwarded in ("false", 0, None, [False]):
        assert same_origin_loopback_allowed(
            "http://127.0.0.1:8080", "127.0.0.1:8080",
            "192.168.1.5", forwarded=forwarded,
            docker_gateway_enabled=True) is False, forwarded
    # 真 docker 路照过：私有对端 + 未转发 + 显式开启。
    assert same_origin_loopback_allowed(
        "http://127.0.0.1:8080", "127.0.0.1:8080", "192.168.1.5",
        forwarded=False, docker_gateway_enabled=True) is True
    assert same_origin_loopback_allowed(
        "http://127.0.0.1:8080", "127.0.0.1:8080", "192.168.1.5",
        forwarded=False, docker_gateway_enabled="true") is False
