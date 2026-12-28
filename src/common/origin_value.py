"""Origin 判定唯一权威（origin-check 2026-12-26）。

此前 Origin 解析散在 gateway.main / a2a / auth 三处同形手写，
回环判定 auth 与 owner_data 又各写一份：

* ``[::1]evil`` / ``[localhost]evil`` 方括号垃圾被手写切分
  读成回环（X-Forwarded-For 跳可伪造成本机），owner_data
  还把 Starlette 合成对端 ``testclient`` 读本机；反之
  ``localhost.`` / IPv4-mapped 回环被误拒；
* 回环 Origin 只认 127.0.0.1/localhost/::1 三字面量，
  mapped / 127.0.0.2 同端口同源写被误杀，与 auth
  本机会话（任意回环 IP）口径分裂；
* 重定向 http→https 升级只比主机不比端口，跨端口跨源
  仍保留凭据、``same_origin_only`` 面同样放行。

本模块只做 Origin 判定：解析归 url_parse（yarl）唯一权威，
回环归 loopback 唯一权威。Origin 必须是 RFC 6454 序列化形
``http(s)://host[:port]``（配置面尾随 ``/`` 兼容保留）；
userinfo/path/query/fragment/``null``/非 http(s) 一律
fail-closed。CORS 配置面判定仍归 cors_value（浏览器序列化
形、默认端口省略），请求面完整来源比对归本模块
（缺省端口显式化），两面不合并。
"""
from __future__ import annotations

import re
from typing import Any, Optional

from .loopback import is_loopback_host
from .url_parse import ParsedUrl, UrlParseError, parse_absolute_url

_AUTHORITY_TAIL = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://[^/?#]*([/?#].*)?$")


def parse_origin_or_none(value: Any) -> Optional[ParsedUrl]:
    """严格解析 Origin；非法/``null``/垃圾读 None。"""
    # returnurl-check: exact str -- evil strip() forged origins.
    if type(value) is not str:
        return None
    raw = value.strip()
    if not raw or len(raw) > 512:
        return None
    # yarl 会把 /./ 归一成 /，原始尾巴先判：只许空或单个 /。
    match = _AUTHORITY_TAIL.match(raw)
    if not match or match.group(1) not in (None, "/"):
        return None
    try:
        parsed = parse_absolute_url(
            raw, allowed_schemes=("http", "https"))
    except UrlParseError:
        return None
    if (parsed.has_userinfo or parsed.has_fragment
            or parsed.query_string
            or parsed.path not in ("", "/")):
        return None
    return parsed


def canonical_origin_or_empty(value: Any) -> str:
    """Origin → ``scheme://host:port``（缺省端口显式化）。"""
    parsed = parse_origin_or_none(value)
    if parsed is None:
        return ""
    host = parsed.host_ascii
    if ":" in host:  # IPv6 字面量拼接还原方括号
        host = f"[{host}]"
    return f"{parsed.scheme}://{host}:{parsed.port}"


def origin_host_or_empty(value: Any) -> str:
    """Origin 主机名（A-label）；非法读空串。"""
    parsed = parse_origin_or_none(value)
    return parsed.host_ascii if parsed is not None else ""


def loopback_origin_or_none(value: Any) -> Optional[ParsedUrl]:
    """http 回环 Origin（任意回环形，归 loopback 权威）。"""
    parsed = parse_origin_or_none(value)
    if parsed is None or parsed.scheme != "http":
        return None
    if not is_loopback_host(parsed.host_ascii):
        return None
    return parsed


def loopback_client_value(value: Any) -> bool:
    """对端/转发跳/Host 值是否回环（loopback 唯一权威）。

    ``testclient`` 是 Starlette 合成对端、不是真回环，
    与 auth 本机会话口径一致永不读本机。
    """
    return is_loopback_host(value)


def same_origin_as_host(origin: Any, host_header: Any) -> bool:
    """Origin 与 Host 头是否同源（host + 有效端口全等）。

    Host 头无 scheme，有效端口按 Origin scheme 缺省归一；
    任一解析失败 fail-closed。
    """
    parsed = parse_origin_or_none(origin)
    if parsed is None or type(host_header) is not str:
        return False
    host = host_header.strip()
    if not host:
        return False
    try:
        parsed_host = parse_absolute_url(f"{parsed.scheme}://{host}")
    except UrlParseError:
        return False
    if (parsed_host.has_userinfo or parsed_host.has_fragment
            or parsed_host.query_string
            or parsed_host.path not in ("", "/")):
        return False
    return (parsed.host_ascii == parsed_host.host_ascii
            and parsed.port == parsed_host.port)


def urls_same_origin(old: Any, new: Any, *,
                     allow_upgrade: bool = False) -> bool:
    """两 URL 是否同源（scheme+host+有效端口全等）。

    ``allow_upgrade`` 时 http→https 同主机升级算同源，但
    端口必须同源：默认端口对（80→443）或同端口；
    跨端口升级是跨源，凭据不得保留。
    """
    try:
        old_parsed = parse_absolute_url(
            old, allowed_schemes=("http", "https"))
        new_parsed = parse_absolute_url(
            new, allowed_schemes=("http", "https"))
    except (UrlParseError, TypeError):
        return False
    if not old_parsed.host_ascii or not new_parsed.host_ascii:
        return False
    if old_parsed.host_ascii != new_parsed.host_ascii:
        return False
    if old_parsed.scheme == new_parsed.scheme:
        return old_parsed.port == new_parsed.port
    if not allow_upgrade:
        return False
    if old_parsed.scheme != "http" or new_parsed.scheme != "https":
        return False
    return (old_parsed.port == new_parsed.port
            or (old_parsed.port == 80 and new_parsed.port == 443))


__all__ = [
    "canonical_origin_or_empty",
    "loopback_client_value",
    "loopback_origin_or_none",
    "origin_host_or_empty",
    "parse_origin_or_none",
    "same_origin_as_host",
    "urls_same_origin",
]
