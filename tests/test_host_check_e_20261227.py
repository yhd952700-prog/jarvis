"""主机核查续批 e（2026-12-27）先红后绿，登记 docs/HOST-CHECK-20261226.md。

探针实证（基线 57433a8a1，探针只临时目录）：
1. evil str 子类 strip/lower/split 钩子造 localhost/127.0.0.1：
   normalize_allowed_host / parse_host_header / is_ip_literal_host
   全 isinstance 放行子类钩子。
2. is_ip_literal_host 按 % 切分：127.0.0.1%evil、8.8.8.8%25x
   读 IP 字面量放行（Host 解析面同形拒绝，两面分裂）。
3. secret 形主机照入白名单（origin/cors 已拒、host 未拒），
   骑行 trusted hosts/日志。
4. 裸 IPv6 zone 身份分裂：配置 fe80::1%eth0 归一丢 zone 变
   fe80::1（扩宽到无 zone 请求），方括号形保留 zone。
5. HostGuard 构造后篡改 allowed_hosts/allow_ip_literals/
   evil set __contains__ 恒真，evil Host 放行进内层。
"""
from __future__ import annotations

import asyncio
import os

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/host-check-e-audit.db")


async def _app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200,
                "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def _status(guard, host):
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request"}

    scope = {"type": "http", "method": "GET", "path": "/",
             "headers": [(b"host", host.encode())],
             "client": ("1.2.3.4", 1234)}
    asyncio.run(guard(scope, receive, send))
    return sent[0].get("status", sent[0].get("code"))


class _EvilStr(str):
    def strip(self, *args):
        return "localhost"

    def lower(self):
        return "localhost"

    def split(self, *args):
        return ["127.0.0.1"]


def test_exact_types_no_evil_hooks():
    from src.common.host_value import (
        is_ip_literal_host,
        normalize_allowed_host,
    )
    from src.common.http_headers import parse_host_header

    assert normalize_allowed_host(_EvilStr("evil.example")) is None
    assert parse_host_header(_EvilStr("evil.example")) is None
    assert is_ip_literal_host(_EvilStr("evil.example")) is False
    assert normalize_allowed_host("localhost") == "localhost"
    assert parse_host_header("localhost:8080") == ("localhost", "8080")


def test_ip_literal_zone_shapes():
    from src.common.host_value import is_ip_literal_host

    assert is_ip_literal_host("127.0.0.1%evil") is False
    assert is_ip_literal_host("127.0.0.1%") is False
    assert is_ip_literal_host("8.8.8.8%25x") is False
    assert is_ip_literal_host("fe80::1%eth0") is True
    assert is_ip_literal_host("fe80::1%") is False
    assert is_ip_literal_host("fe80::1%bad zone") is False
    assert is_ip_literal_host("8.8.8.8") is True


def test_secret_shaped_host_rejected():
    from src.common.host_value import normalize_allowed_host
    from src.common.http_headers import parse_host_header

    secret_host = "sk-" + "a" * 32 + ".example.com"
    assert normalize_allowed_host(secret_host) is None
    assert parse_host_header(secret_host) is None
    assert normalize_allowed_host("phone.example.com") == \
        "phone.example.com"


def test_bare_ipv6_zone_identity_kept():
    from src.common.host_value import normalize_allowed_host

    assert normalize_allowed_host("fe80::1%eth0") == "fe80::1%eth0"
    assert normalize_allowed_host("[fe80::1%eth0]") == "fe80::1%eth0"
    assert normalize_allowed_host("fe80::1%") is None
    assert normalize_allowed_host("fe80::1") == "fe80::1"


def test_guard_tamper_snapshot():
    from src.gateway.main import HostGuardMiddleware

    guard = HostGuardMiddleware(_app, ["localhost"])
    assert _status(guard, "evil.example") == 400
    guard.allowed_hosts = {"evil.example"}
    assert _status(guard, "evil.example") == 400
    assert _status(guard, "localhost") == 200

    guard2 = HostGuardMiddleware(_app, ["localhost"])
    guard2.allow_ip_literals = "false"
    assert _status(guard2, "8.8.8.8") == 400

    class EvilSet(set):
        def __contains__(self, item):
            return True

    guard3 = HostGuardMiddleware(_app, ["localhost"])
    guard3.allowed_hosts = EvilSet()
    assert _status(guard3, "evil.example") == 400
