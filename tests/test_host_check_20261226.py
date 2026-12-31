"""主机守卫核查（2026-12-26）先红后绿，登记 docs/HOST-CHECK-20261226.md。

探针实证（基线 78a31922a）：
1. WS 重复冲突 Host 头不查（HTTP 查）：localhost 在前、evil 在后
   的 WS 握手放行进内层；重复冲突 Origin/XFF 同病。
2. allowed_hosts 条目不归一：LocalHost:8080 / [::1]:8080 /
   localhost. 配置了却永不命中；* / http://… 垃圾条目原样入集。
3. Host 解析不规范化：[0:0:…:1] 不等于 ::1 白名单、
   [::ffff:127.0.0.1] 与 Origin 的 ::ffff:7f00:1 两形；
   127.1 / 0177.0.0.1 / 0x7f000001 非规范数字主机照收；
   IDN Unicode 主机（münchen.example）解析回空、配置静默丢弃。
4. scope 形状崩守卫：畸形 headers 对 / method 非字符串裸异常
   逃逸成 500；method 带空白绕过写 Origin 校验；client 字典
   形状在拒绝日志里崩。
5. resolve_trusted_hosts：production 垃圾值（None/0）加
   testserver；TRUSTED_HOSTS 裸 ::1 被丢、127.1 照收；
   HOST=[::] 时 IP 字面量放行旗标漏开（与通配口径不一致）。
6. CORS 配置形状：allow_origins 非字符串项 str() 化 repr 入
   名单；allow_methods/headers 裸字符串逐字拆；max_age 垃圾
   int() 崩启动。allow_ip_literals 放行 0.0.0.0/组播 Host。
"""
from __future__ import annotations

import asyncio
import os

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/host-check-audit.db")


async def _app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200,
                "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def _run(guard, scope):
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request"}

    asyncio.run(guard(scope, receive, send))
    return sent


def _status(sent):
    return sent[0].get("status", sent[0].get("code"))


def _scope(headers, method="GET", scope_type="http",
           client=("127.0.0.1", 1)):
    return {"type": scope_type, "method": method, "path": "/",
            "headers": headers, "client": client}


def test_host_value_authority():
    from src.common.host_value import (
        allowed_host_set,
        is_ip_literal_host,
        normalize_allowed_host,
    )

    assert normalize_allowed_host("LocalHost:8080") == "localhost"
    assert normalize_allowed_host("[::1]:8080") == "::1"
    assert normalize_allowed_host("::1") == "::1"
    assert normalize_allowed_host("::ffff:127.0.0.1") == "::ffff:7f00:1"
    assert normalize_allowed_host("localhost.") == "localhost"
    assert normalize_allowed_host("münchen.example") == \
        "xn--mnchen-3ya.example"
    for garbage in ("*", "*.example.com", "http://evil.example",
                    "localhost:bad", "127.1", "0177.0.0.1",
                    "0x7f000001", "2130706433", "", "  ", None, 123,
                    ["localhost"], "evil.example/path"):
        assert normalize_allowed_host(garbage) is None, garbage
    assert allowed_host_set(
        ["LocalHost:8080", "*", "ok.example", 123]) == \
        {"localhost", "ok.example"}
    assert allowed_host_set("phone.example") == {"phone.example"}
    assert is_ip_literal_host("8.8.8.8") is True
    assert is_ip_literal_host("::1") is True
    assert is_ip_literal_host("0.0.0.0") is False
    assert is_ip_literal_host("224.0.0.1") is False
    assert is_ip_literal_host("0177.0.0.1") is False
    assert is_ip_literal_host("localhost") is False


def test_host_header_canonical_shapes():
    from src.gateway.main import hostname_of

    assert hostname_of("[0:0:0:0:0:0:0:1]:8080") == "::1"
    assert hostname_of("[::ffff:127.0.0.1]") == "::ffff:7f00:1"
    assert hostname_of("münchen.example:8080") == \
        "xn--mnchen-3ya.example"
    assert hostname_of("xn--mnchen-3ya.example") == \
        "xn--mnchen-3ya.example"
    for garbage in ("127.1", "0177.0.0.1", "127.000.0.1",
                    "0x7f000001", "2130706433", "999.1.1.1",
                    "1.2.3.4.5"):
        assert hostname_of(garbage) == "", garbage
    # 既有合法形不回退：下划线内网名、普通域名、IPv4。
    assert hostname_of("my_pc.local:8080") == "my_pc.local"
    assert hostname_of("192.168.1.5:8080") == "192.168.1.5"


def test_ws_conflicting_headers_fail_closed():
    from src.gateway.main import HostGuardMiddleware

    guard = HostGuardMiddleware(_app, ["localhost"])
    dup_host = _scope(
        [(b"host", b"localhost"), (b"host", b"evil.example")],
        scope_type="websocket")
    assert _status(_run(guard, dup_host)) == 1008
    dup_origin = _scope(
        [(b"host", b"localhost"),
         (b"origin", b"http://localhost:8080"),
         (b"origin", b"http://evil.example")],
        scope_type="websocket")
    assert _status(_run(guard, dup_origin)) == 1008
    ok = _scope([(b"host", b"localhost")], scope_type="websocket")
    assert _status(_run(guard, ok)) == 200


def test_guard_scope_shapes_do_not_crash():
    from src.gateway.main import HostGuardMiddleware

    guard = HostGuardMiddleware(_app, ["localhost"])
    for headers in ([(b"host",)], ["host"], [(b"host", 123)],
                    None, "host", [(123, b"localhost")]):
        sent = _run(guard, _scope(headers))
        assert _status(sent) == 400, headers
    # method 形状：非字符串 / 带空白的写方法带跨站 Origin 一律拒。
    for method in (123, None, "POST ", " POST", "post"):
        sent = _run(guard, _scope(
            [(b"host", b"localhost"),
             (b"origin", b"http://evil.example")], method=method))
        assert _status(sent) == 403, method
    # client 字典形状在拒绝路径不崩。
    sent = _run(guard, _scope(
        [(b"host", b"evil.example")], client={"host": "8.8.8.8"}))
    assert _status(sent) == 400
    # allowed_hosts 配置归一后真命中。
    guard = HostGuardMiddleware(
        _app, ["LocalHost:8080", "[::1]:8080", "*", "münchen.example"])
    assert guard.allowed_hosts == {
        "localhost", "::1", "xn--mnchen-3ya.example"}
    sent = _run(guard, _scope([(b"host", b"[0:0:0:0:0:0:0:1]")]))
    assert _status(sent) == 200


def test_resolve_trusted_hosts_shapes(monkeypatch):
    from src.gateway.main import resolve_trusted_hosts

    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.delenv("JARVIS_LISTEN_HOST", raising=False)
    monkeypatch.delenv("HOST", raising=False)
    # production 只有真 False 才加 testserver，垃圾值 fail-closed。
    assert "testserver" in resolve_trusted_hosts([], False)
    for garbage in (True, None, 0, 1, "false"):
        assert "testserver" not in resolve_trusted_hosts([], garbage)
    monkeypatch.setenv(
        "JARVIS_TRUSTED_HOSTS", "::1,127.1,münchen.example,*")
    assert resolve_trusted_hosts([], True) == [
        "::1", "xn--mnchen-3ya.example"]


def test_runtime_cors_and_ip_literal_shapes(monkeypatch):
    import src.gateway.main as main

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("HOST", "[::]")
    monkeypatch.delenv("JARVIS_LISTEN_HOST", raising=False)
    monkeypatch.delenv("JARVIS_TRUSTED_HOSTS", raising=False)
    monkeypatch.setenv(
        "JARVIS_CORS_ALLOW_ORIGINS", "https://console.example")
    runtime = main._load_runtime_config_uncached()
    # [::] 通配与 0.0.0.0 同口径开 IP 字面量。
    assert runtime["host_guard_allow_ip_literals"] is True
    # 配置面形状判定走同一权威：非字符串 origin 不 repr 入名单，
    # 裸字符串 methods/headers 是一个条目，max_age 垃圾回默认。
    monkeypatch.setenv("JARVIS_CORS_ALLOW_ORIGINS", "")
    monkeypatch.setattr(main, "_read_yaml", lambda path: {
        "server": {"cors": {
            "allow_origins": [123, ["https://evil.example"],
                              "https://console.example"],
            "allow_methods": "GET",
            "allow_headers": "Authorization",
            "max_age": "abc",
        }}})
    runtime = main._load_runtime_config_uncached()
    assert runtime["cors"]["allow_origins"] == [
        "https://console.example"]
    assert runtime["cors"]["allow_methods"] == ["GET"]
    assert runtime["cors"]["allow_headers"] == ["Authorization"]
    assert runtime["cors"]["max_age"] == 600
    # LAN IPv6 同源写请求不误杀（重拼 Origin 还原方括号）。
    guard = main.HostGuardMiddleware(
        _app, ["fe80::1"], lan_bind=True, lan_port=8080)
    sent = _run(guard, _scope(
        [(b"host", b"[fe80::1]:8080"),
         (b"origin", b"http://[fe80::1]:8080")],
        method="POST", client=("fe80::2", 1)))
    assert _status(sent) == 200
    # IP 字面量放行不含未指定/组播。
    guard = main.HostGuardMiddleware(
        _app, ["localhost"], allow_ip_literals=True)
    for host, expected in (("8.8.8.8", 200), ("0.0.0.0", 400),
                           ("[::]", 400), ("224.0.0.1", 400)):
        sent = _run(guard, _scope(
            [(b"host", host.encode())], client=("8.8.8.8", 1)))
        assert _status(sent) == expected, host


def test_canonical_ip_text_version_independent():
    """CI 52037203160: newer CPython str() renders mapped IPv6 dotted;
    identity surfaces must keep one canonical form regardless."""
    import ipaddress

    from src.common.idna_host import canonical_ip_text, to_ascii_hostname

    cases = {
        "::ffff:127.0.0.1": "::ffff:7f00:1",
        "::ffff:7f00:1": "::ffff:7f00:1",
        "0:0:0:0:0:0:0:1": "::1",
        "::": "::",
        "1:0:0:2:0:0:0:3": "1:0:0:2::3",
        "2001:0db8:0000:0001:0001:0001:0001:0001":
            "2001:db8:0:1:1:1:1:1",
        "127.0.0.1": "127.0.0.1",
    }
    for raw, expected in cases.items():
        assert canonical_ip_text(ipaddress.ip_address(raw)) == expected
        assert to_ascii_hostname(raw) == expected
