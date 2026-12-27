"""出站 HTTP 请求形状唯一判定权威（httpx-check，2026-12-26）。

单出口 ``http_client`` 此前不判形状（探针实证）：timeout=None
无限挂、NaN/inf/负数/bool/巨值照收，空 method 照发，ftp 与
userinfo URL 照发（凭据随异常 request.url 原样泄漏），头
CRLF/坏名照进请求、重复 Authorization 被 httpx 合并成
``a, b``，params NaN 照发，transport 垃圾构造时不报、关闭时
迟崩。头名/头值判定委托 ``http_headers`` 唯一权威，本模块只
做出口契约外壳 fail-closed：垃圾一律 ValueError/TypeError
拒绝，零请求发出。
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, Mapping
from urllib.parse import urlparse

__all__ = [
    "MAX_HTTP_TIMEOUT",
    "http_auth_or_raise",
    "http_headers_or_raise",
    "http_method_or_raise",
    "http_params_or_raise",
    "http_timeout_or_raise",
    "http_transport_or_raise",
    "http_url_or_raise",
]

#: 单请求超时上限（秒）：长下载/首 token 均远在此内；超此读
#: 配置垃圾，不给无限挂留口子。
MAX_HTTP_TIMEOUT = 3600.0

_TOKEN_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_CTL_RE = re.compile(r"[\x00-\x20\x7f]")


def _timeout_number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid http timeout")
    number = float(value)
    if not math.isfinite(number) or number <= 0 or number > MAX_HTTP_TIMEOUT:
        raise ValueError("invalid http timeout")
    return number


def http_timeout_or_raise(value: Any) -> Any:
    """有限正超时（秒）或四面全有限的 httpx.Timeout。

    None（httpx 无限等）、NaN/inf、负数、0、bool、字符串、
    巨值一律拒绝；Timeout 任一面 None/垃圾同拒。
    """
    if all(hasattr(value, attr)
           for attr in ("connect", "read", "write", "pool")):
        for attr in ("connect", "read", "write", "pool"):
            _timeout_number(getattr(value, attr))
        return value
    return _timeout_number(value)


def http_method_or_raise(value: Any) -> str:
    if not isinstance(value, str) or not _TOKEN_RE.match(value):
        raise ValueError("invalid http method")
    return value.upper()


def http_url_or_raise(value: Any) -> str:
    """http(s) 绝对 URL：有 host、无 userinfo、无空白/CTL。

    userinfo 凭据改走 headers/auth：URL 里的密码会随异常
    ``request.url`` 与日志原样泄漏（探针实证）。
    """
    if not isinstance(value, str) or not value or _CTL_RE.search(value):
        raise ValueError("invalid http url")
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("invalid http url")
    if parsed.username or parsed.password:
        raise ValueError("http url must not carry userinfo credentials")
    try:
        parsed.port
    except ValueError:
        raise ValueError("invalid http url port") from None
    return value


def http_headers_or_raise(headers: Any) -> Dict[str, str]:
    """映射/对序列头判定：token 名、无 CTL 值、同名异值拒绝。

    同名同值折叠为一（代理常见形态）；同名异值此前被 httpx
    合并成 ``a, b``，Authorization 双值语义含糊，拒绝猜测。
    """
    if headers is None:
        return {}
    from src.common.http_headers import headers_from_mapping_or_pairs

    judged = headers_from_mapping_or_pairs(headers)
    pairs = (list(headers.items()) if isinstance(headers, Mapping)
             or hasattr(headers, "items") else list(headers))
    out: Dict[str, str] = {}
    seen: Dict[str, str] = {}
    for name, value in pairs:
        key = name.lower()
        if key in seen:
            if seen[key] != value:
                raise ValueError(f"duplicate http header with "
                                 f"conflicting values: {name}")
            continue
        seen[key] = value
        out[name] = judged.get(name)
    return out


def _param_scalar(value: Any) -> bool:
    if isinstance(value, bool) or isinstance(value, str):
        return not (isinstance(value, str) and _CTL_RE.search(value)
                    and any(ord(ch) < 0x20 for ch in value))
    if isinstance(value, int):
        return True
    return isinstance(value, float) and math.isfinite(value)


def http_params_or_raise(params: Any) -> Any:
    """查询参数判定：映射/对序列，值须有限标量（或其列表）。

    裸字符串 query、None（httpx 读空值）、NaN/inf（照发
    ``a=nan``）一律拒绝。
    """
    if params is None:
        return None
    if isinstance(params, (str, bytes)):
        raise ValueError("http params must be a mapping or pairs")
    pairs = (list(params.items()) if isinstance(params, Mapping)
             or hasattr(params, "items") else None)
    if pairs is None:
        try:
            pairs = [tuple(pair) for pair in params]
        except TypeError:
            raise ValueError(
                "http params must be a mapping or pairs") from None
    for pair in pairs:
        if len(pair) != 2:
            raise ValueError("http params must be a mapping or pairs")
        key, value = pair
        if not isinstance(key, str) or not key or _CTL_RE.search(key):
            raise ValueError("invalid http param name")
        values = value if isinstance(value, (list, tuple)) else [value]
        if not values or not all(_param_scalar(v) for v in values):
            raise ValueError(f"invalid http param value: {key}")
    return params


def http_transport_or_raise(transport: Any) -> Any:
    """transport 须真传输形状（handle_request + close）。

    垃圾对象此前构造照收、关闭时 AttributeError 迟崩。
    """
    if transport is None:
        return None
    if not (callable(getattr(transport, "handle_request", None))
            and callable(getattr(transport, "close", None))):
        raise TypeError("invalid http transport")
    return transport


def http_auth_or_raise(auth: Any) -> Any:
    """auth 须 (str, str) 对或带 auth_flow 的 httpx Auth 形状。"""
    if auth is None:
        return None
    if isinstance(auth, (tuple, list)):
        if len(auth) != 2 or not all(isinstance(v, str) for v in auth):
            raise ValueError("invalid http auth")
        return tuple(auth)
    if callable(getattr(auth, "auth_flow", None)):
        return auth
    raise ValueError("invalid http auth")
