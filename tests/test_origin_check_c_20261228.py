"""origin-check-c 2026-12-28 守卫（探针先实证）。

1. 影子空白填充 Origin 照放行：parse_origin/same_origin
   用 Python strip()，NBSP/U+3000/VT/FF/EM 空格/CR/LF
   填充的回环 Origin 被 CSRF/WS 闸读白名单放行；Referer/
   Sec-Fetch/relay 面早已只剥 OWS（空格/Tab），Origin 面
   残留。auth/a2a 消费面还先 strip() 再判定，影子空
   Origin 读缺席。
2. 拆分 secret 形主机进 canonical Origin：s_k-… 主机
   contains_secret 不命中，allowed_origins/日志骑行；
   Referer 面早已委托拆分 secret 权威，Origin 面残留。
3. urls_same_origin 与 parse_origin 口径分裂：未指定
   地址（0.0.0.0/[::]）、userinfo、secret/拆分 secret
   主机两 URL 读同源，凭据保留面（重定向/adapter）与
   Origin 面拒绝口径不一致。
"""
from __future__ import annotations

SHADOW_PADS = ("\u00a0", "\u3000", "\x0b", "\x0c", "\u2003",
               "\r", "\n", "\r\n", "\u202f", "\u2007")


def test_shadow_whitespace_padded_origin_rejected():
    from src.common.origin_value import (
        canonical_origin_or_empty,
        loopback_origin_allowed,
        same_origin_as_host,
        same_origin_loopback_allowed,
    )

    for pad in SHADOW_PADS:
        for origin in (f"{pad}http://127.0.0.1:8080",
                       f"http://127.0.0.1:8080{pad}"):
            assert canonical_origin_or_empty(origin) == "", repr(origin)
            assert loopback_origin_allowed(
                origin, 8080, "127.0.0.1") is False, repr(origin)
        assert same_origin_as_host(
            "http://127.0.0.1:8080",
            f"{pad}127.0.0.1:8080") is False, repr(pad)
        assert same_origin_as_host(
            "http://127.0.0.1:8080",
            f"127.0.0.1:8080{pad}") is False, repr(pad)
        assert same_origin_loopback_allowed(
            "http://127.0.0.1:8080", f"{pad}127.0.0.1:8080",
            "127.0.0.1") is False, repr(pad)
    # docker 网关对端填充空格不读私有 IP。
    assert same_origin_loopback_allowed(
        "http://127.0.0.1:8080", "127.0.0.1:8080",
        " 192.168.1.5 ", forwarded=False,
        docker_gateway_enabled=True) is False
    # OWS（空格/Tab）填充是 HTTP 头正常形，照过。
    assert canonical_origin_or_empty(
        " http://127.0.0.1:8080 ") == "http://127.0.0.1:8080"
    assert canonical_origin_or_empty(
        "\thttp://127.0.0.1:8080\t") == "http://127.0.0.1:8080"
    assert same_origin_as_host(
        "http://127.0.0.1:8080", " 127.0.0.1:8080 ") is True
    # CSRF/WS 闸同口径：影子填充回环 Origin 不放行。
    from src.common.csrf_value import csrf_write_rejected
    from src.common.websocket_value import websocket_handshake_allowed

    origin = "\u00a0http://127.0.0.1:8080"
    allow = loopback_origin_allowed(origin, 8080, "127.0.0.1")
    assert csrf_write_rejected(
        "POST", origin, None, None, "127.0.0.1:8080",
        origin_allowlisted=allow) is True
    assert websocket_handshake_allowed(
        origin, "127.0.0.1:8080") is False


def test_split_secret_host_rejected():
    from src.common.origin_value import (
        canonical_origin_or_empty,
        same_origin_as_host,
    )

    host = "s_k-abcdefghijklmnopqrstuv.example"
    assert canonical_origin_or_empty(f"http://{host}:8080") == ""
    assert same_origin_as_host(
        f"http://{host}:8080", f"{host}:8080") is False
    assert same_origin_as_host(
        "http://example.com:8080", f"{host}:8080") is False
    # 合法主机照过。
    assert canonical_origin_or_empty(
        "http://myhost.local:8080") == "http://myhost.local:8080"


def test_urls_same_origin_judgement_parity():
    from src.common.origin_value import urls_same_origin

    # 未指定地址不是真实来源，两 URL 不读同源。
    assert urls_same_origin(
        "http://0.0.0.0:8080/x", "http://0.0.0.0:8080/y") is False
    assert urls_same_origin(
        "http://[::]:8080/x", "http://[::]:8080/y") is False
    # userinfo 任一侧在场不读同源（凭据不得保留）。
    assert urls_same_origin(
        "http://a@evil.example/x", "http://evil.example/y") is False
    assert urls_same_origin(
        "http://evil.example/x", "http://b@evil.example/y") is False
    # secret/拆分 secret 主机不读同源。
    for host in ("sk-abcdefghijklmnopqrstuv.example",
                 "s_k-abcdefghijklmnopqrstuv.example"):
        assert urls_same_origin(
            f"https://{host}/x", f"https://{host}/y") is False, host
    # 合法同源/升级照过。
    assert urls_same_origin(
        "http://example.com/x", "http://example.com/y") is True
    assert urls_same_origin(
        "http://example.com/x", "https://example.com/y",
        allow_upgrade=True) is True
    assert urls_same_origin(
        "http://127.0.0.1:8080/x", "http://127.0.0.1:8080/y") is True
