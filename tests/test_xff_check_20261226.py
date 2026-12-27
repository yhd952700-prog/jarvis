"""xff-check 2026-12-26 守卫（探针先实证）。

此前 uvicorn 三入口未关 proxy_headers：回环对端带 XFF 即重写
scope client/scheme，绕过 trusted_proxies 配置与限流桶；中继
手机请求（x-jarvis-channel/relay 头在场）被 auth/owner 判本机；
启动状态面只查对端不查转发头；重复转发身份头先写胜出；
trusted 网段主机位静默扩宽、mapped 网段永不命中、XFF 空段/
zone/巨头照收、垃圾对端原样进桶键。登记 docs/XFF-CHECK-20261226.md。
"""


class _Req:
    def __init__(self, peer, headers):
        self.client = type("c", (), {"host": peer})()
        self.headers = headers
        self.scope = {"headers": [
            (k.encode(), v.encode()) for k, v in headers.items()]}


def test_uvicorn_proxy_headers_disabled_all_entrypoints():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for rel in ("src/gateway/__main__.py", "src/desktop/_runner.py",
                "src/upgrade/startup_probe.py"):
        src = open(os.path.join(root, rel), encoding="utf-8").read()
        assert "proxy_headers=False" in src, rel


def test_relay_phone_is_not_local():
    from src.gateway.auth import local_session_allowed
    from src.gateway.owner_data import request_is_local

    relay = {"host": "127.0.0.1:8080", "x-jarvis-channel": "lan",
             "x-jarvis-device": "d1", "x-jarvis-client-ip": "192.168.1.50",
             "x-jarvis-relay": "secret"}
    assert request_is_local(_Req("127.0.0.1", relay)) is False
    assert local_session_allowed(_Req("127.0.0.1", relay)) is False
    # 中继头单独在场（无 device 的中继调用形）同样不是本机直达。
    assert request_is_local(_Req(
        "127.0.0.1", {"host": "127.0.0.1:8080",
                      "x-jarvis-relay": "secret"})) is False
    # 真本机直达不受影响。
    assert request_is_local(_Req(
        "127.0.0.1", {"host": "127.0.0.1:8080"})) is True


def test_duplicate_forwarded_identity_conflict_rejected():
    from src.gateway.auth import local_session_allowed
    from src.gateway.owner_data import request_is_local

    req = _Req("127.0.0.1", {"host": "127.0.0.1:8080",
                             "x-real-ip": "127.0.0.1"})
    req.scope = {"headers": [(b"host", b"127.0.0.1:8080"),
                             (b"x-real-ip", b"127.0.0.1"),
                             (b"x-real-ip", b"203.0.113.9")]}
    assert request_is_local(req) is False
    assert local_session_allowed(req) is False


def test_startup_forwarded_or_relay_not_local():
    from src.gateway import startup

    assert startup._is_local_client(_Req("127.0.0.1", {})) is True
    assert startup._is_local_client(_Req("127.0.0.2", {})) is True
    assert startup._is_local_client(_Req("::ffff:127.0.0.1", {})) is True
    for headers in ({"x-forwarded-for": "203.0.113.9"},
                    {"x-forwarded-for": "127.0.0.1"},
                    {"forwarded": "for=203.0.113.9"},
                    {"x-real-ip": "127.0.0.1"},
                    {"x-jarvis-relay": "secret"},
                    {"x-jarvis-channel": "lan"}):
        assert startup._is_local_client(
            _Req("127.0.0.1", headers)) is False, headers
    assert startup._is_local_client(_Req("203.0.113.9", {})) is False
    assert startup._is_local_client(_Req("0.0.0.0", {})) is False


def test_device_loopback_authority():
    from src.gateway import device_sessions as ds

    assert ds._is_loopback(_Req("127.0.0.2", {})) is True
    assert ds._is_loopback(_Req("::ffff:127.0.0.1", {})) is True
    assert ds._is_loopback(_Req("::ffff:7f00:1", {})) is True
    assert ds._is_loopback(_Req("testclient", {})) is False
    assert ds._is_loopback(_Req("203.0.113.9", {})) is False
    assert ds._is_loopback(_Req("[::1]evil", {})) is False


def test_trusted_networks_and_xff_chain_shapes():
    from src.gateway.rate_limiter import resolve_client_ip

    # 主机位网段不静默扩宽：127.0.0.1/8 不是 127.0.0.0/8。
    assert resolve_client_ip(
        "127.9.9.9", "1.2.3.4", ["127.0.0.1/8"]) == "127.9.9.9"
    assert resolve_client_ip(
        "192.168.1.99", "1.2.3.4", ["192.168.1.1/24"]) == "192.168.1.99"
    # 规范网段照常；mapped 网段与 v4 对端同口径。
    assert resolve_client_ip(
        "127.9.9.9", "1.2.3.4", ["127.0.0.0/8"]) == "1.2.3.4"
    assert resolve_client_ip(
        "127.0.0.1", "1.2.3.4", ["::ffff:127.0.0.0/120"]) == "1.2.3.4"
    assert resolve_client_ip(
        "127.0.0.1", "1.2.3.4", ["::ffff:127.0.0.1"]) == "1.2.3.4"
    # 空段/zone/巨头整链作废回对端，不跳过采信。
    for bad in ("1.2.3.4,,127.0.0.1", ",1.2.3.4", "1.2.3.4,",
                "fe80::1%eth0", "1.2.3.4:1234", "[::1]",
                ",".join(["1.2.3.4"] * 100)):
        assert resolve_client_ip(
            "127.0.0.1", bad, ["127.0.0.1"]) == "127.0.0.1", bad
    # 垃圾对端不原样进桶键（换行/超长/容器）。
    assert resolve_client_ip("evil\nkey", None, []) == "unknown"
    assert resolve_client_ip("x" * 500, None, []) == "unknown"
    assert resolve_client_ip(["127.0.0.1"], None, []) == "unknown"
    # 对端规范化：mapped 与展开形同一桶。
    assert resolve_client_ip("::ffff:127.0.0.1", None, []) == "127.0.0.1"
    assert resolve_client_ip("0:0:0:0:0:0:0:1", None, []) == "::1"
