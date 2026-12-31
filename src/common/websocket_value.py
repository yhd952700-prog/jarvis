"""WebSocket 握手判定唯一权威（websocket-check 2026-12-28）。

此前 HostGuard 对 websocket scope 只查 Host 就放行内层，
Origin 校验只写在 a2a._ws_viewer 里，而 /v1/a2a/ws/status
端点已删除、_ws_viewer 无调用方——任何挂进网关的 WS 路由
若以为闸门查过 Origin，跨站页面即可直连回环端口握手
（CSWSH），HTTP 写请求却有 Origin 闸。重复握手头
（sec-websocket-key/version/protocol/extensions、upgrade、
cookie）也不在冲突名单：下游 Headers.get 先写胜出，
前置代理/框架读法可不一致（握手歧义）。

本模块只做握手判定：Origin 同源归 origin_value 唯一权威，
白名单/回环/LAN 放行由闸门算好 exact bool 传入，不另立
第二判定。无 Origin 的本机客户端（桌宠）靠令牌放行，
与 a2a 既有口径一致；但浏览器明示 Sec-Fetch-Site:
cross-site 且无 Origin 时 fail-closed（与 HTTP 写同口径）。
"""
from __future__ import annotations

from typing import Any

from .csrf_value import sec_fetch_cross_site
from .origin_value import referer_same_origin_as_host, same_origin_as_host

#: 重复多值冲突 fail-closed 的握手头（同值重复不算冲突，
#: 冲突判定归 http_headers.scope_header_conflicts）。
WS_CONFLICT_HEADERS = (
    "sec-websocket-key",
    "sec-websocket-version",
    "sec-websocket-protocol",
    "sec-websocket-extensions",
    "upgrade",
    "cookie",
)


def websocket_handshake_allowed(
    origin: Any,
    raw_host: Any,
    sec_fetch_site: Any = None,
    *,
    allowlisted: Any = False,
    referer: Any = None,
    referrer: Any = None,
) -> bool:
    """WS 握手 Origin 判定。

    带 Origin：须与 Host 同源，或闸门白名单/回环/LAN
    放行（exact True，evil 真值不算）。``null``/跨站/
    垃圾 Origin 一律拒绝。无 Origin：非浏览器客户端靠
    令牌放行，除非 Sec-Fetch-Site 明示 cross-site。
    exact 类型：evil str 子类 strip/eq 钩子不造放行。
    """
    if origin is not None and type(origin) is not str:
        return False
    # referer-check: 影子空 Origin 不是缺席（纯 OWS 才缺席）。
    value = origin.strip(" \t") if type(origin) is str else ""
    if len(value) > 512:
        return False
    if value:
        if allowlisted is True:
            return True
        return same_origin_as_host(value, raw_host)
    # csrf-check: same-site/影子拼写/垃圾 Sec-Fetch 与 HTTP
    # 写同口径 fail-closed，判定归 csrf_value 唯一权威。
    if sec_fetch_cross_site(sec_fetch_site):
        return False
    # referer-check: WS 此前不读 Referer，无 Origin + 外站
    # Referer 照握手，与 HTTP 写口径分裂；两拼写同判，
    # 解析归 origin_value 唯一权威。
    for signal in (referer, referrer):
        if signal is None:
            continue
        if type(signal) is not str:
            return False
        if signal.strip(" \t") and not referer_same_origin_as_host(
                signal, raw_host, allow_https=True):
            return False
    return True
