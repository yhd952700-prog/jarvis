"""CORS 配置判定唯一权威（cors-check 2026-12-26）。

此前 ``server.cors`` 只做容器形状判定（host-check），条目
原样进 Starlette ``CORSMiddleware`` 字面比对：

* ``https://EXAMPLE.com:443/`` 这类非浏览器序列化形配置了
  却永不命中浏览器 ``Origin: https://example.com``（写守卫
  规范化后放行、CORS 预检却拒绝，两面口径分裂）；
* ``null`` 原样入名单，沙箱 iframe / file:// 的不透明来源
  带凭据可读响应；``*`` 只在 production 启动拒绝，非生产
  （含 APP_ENV 未设的默认 development）Starlette 会把任意
  Origin 反射回去并带 ``allow-credentials: true``；
* ``allow_methods/allow_headers = ["*"]`` 同样反射任意
  方法/请求头，小写 ``get`` 预检永不命中，CRLF 垃圾条目
  原样进响应头拼接；
* ``enabled/allow_credentials`` 垃圾值经 parse_bool 默认
  True 读成开启（fail-open）。

本模块只做配置面判定：origin 归一为浏览器序列化形
``scheme://host[:非默认端口]``（解析归 url_parse 唯一
权威），``*``/``null``/带 path/query/fragment/userinfo/
非 http(s) 一律不入名单；methods/headers 只收 HTTP token
（methods 大写归一），通配不入名单。请求面 Origin 精确
比对仍归 HostGuard + Starlette，不在此重做。
"""
from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

from .remote_value import string_items
from .url_parse import UrlParseError, parse_absolute_url

#: 名单封顶：配置垃圾无界入集是内存面，超限截断
#: （fail-closed，其余条目不生效）。
MAX_CORS_ORIGINS = 100
MAX_CORS_METHODS = 32
MAX_CORS_HEADERS = 64

_TOKEN = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_DEFAULT_PORTS = {"http": 80, "https": 443}


def cors_origin_or_none(value: Any) -> Optional[str]:
    """配置 origin → 浏览器序列化形；垃圾/通配/null 读 None。

    尾随 ``/``、大写 host、显式默认端口、IDN Unicode 归一
    到浏览器实际发送的 ``Origin`` 形；path/query/fragment/
    userinfo/非 http(s)/``*``/``null`` 永不入名单。
    """
    # returnurl-check: exact str -- evil strip() forged origins.
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > 512 or text in ("*", "null"):
        return None
    try:
        parsed = parse_absolute_url(
            text, allowed_schemes=("http", "https"))
    except UrlParseError:
        return None
    if (parsed.has_userinfo or parsed.has_fragment
            or parsed.query_string
            or parsed.path not in ("", "/")):
        return None
    host = parsed.host_ascii
    if not host:
        return None
    if ":" in host:  # IPv6 字面量还原方括号
        host = f"[{host}]"
    if parsed.port == _DEFAULT_PORTS[parsed.scheme]:
        return f"{parsed.scheme}://{host}"
    return f"{parsed.scheme}://{host}:{parsed.port}"


def normalize_cors_origins(value: Any) -> Tuple[List[str], bool]:
    """origin 名单判定：归一、去重、封顶。

    返回 ``(origins, wildcard_seen)``；通配 ``*`` 本身永不
    入名单，调用方据 wildcard_seen 在 production 维持
    启动拒绝口径、非生产记警告丢弃。
    """
    origins: List[str] = []
    wildcard = False
    for item in string_items(value):
        if item.strip() == "*":
            wildcard = True
            continue
        origin = cors_origin_or_none(item)
        if origin and origin not in origins:
            origins.append(origin)
            if len(origins) >= MAX_CORS_ORIGINS:
                break
    return origins, wildcard


def normalize_cors_methods(value: Any) -> List[str]:
    """methods 判定：HTTP token 大写归一，通配/垃圾不入。"""
    methods: List[str] = []
    for item in string_items(value):
        text = item.strip()
        if not text or len(text) > 32 or text == "*":
            continue
        if not _TOKEN.match(text):
            continue
        method = text.upper()
        if method not in methods:
            methods.append(method)
            if len(methods) >= MAX_CORS_METHODS:
                break
    return methods


def normalize_cors_headers(value: Any) -> List[str]:
    """headers 判定：HTTP token，通配/垃圾不入，大小写去重。"""
    headers: List[str] = []
    seen = set()
    for item in string_items(value):
        text = item.strip()
        if not text or len(text) > 128 or text == "*":
            continue
        if not _TOKEN.match(text):
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        headers.append(text)
        if len(headers) >= MAX_CORS_HEADERS:
            break
    return headers


def cors_flag_or_default(cfg: Any, key: str, default: bool) -> bool:
    """enabled/allow_credentials 判定：缺席读默认，垃圾关。

    此前 ``parse_bool(cfg.get(key, True), True)`` 让显式
    垃圾值（``"maybe"``/list）读成开启；安全旗标显式写坏
    必须 fail-closed，只有真布尔形才开。
    """
    from .bool_value import parse_bool_or_none

    if not isinstance(cfg, dict) or key not in cfg:
        return default
    parsed = parse_bool_or_none(cfg.get(key))
    return parsed if parsed is not None else False


__all__ = [
    "MAX_CORS_HEADERS",
    "MAX_CORS_METHODS",
    "MAX_CORS_ORIGINS",
    "cors_flag_or_default",
    "cors_origin_or_none",
    "normalize_cors_headers",
    "normalize_cors_methods",
    "normalize_cors_origins",
]
