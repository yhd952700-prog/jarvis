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

from src.common.policy_value import HTTP_SCHEMES, CONTROL_FORMAT_SURROGATE_CATEGORIES

import math
import re
import unicodedata
from typing import Any, Dict
from urllib.parse import urlparse

from src.common.policy_value import finite_number_or_none as _finite_number_or_none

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

MAX_HTTP_URL = 16384
MAX_HTTP_PARAMS = 1000
MAX_HTTP_TEXT = 8192


def _text_ok(value, limit=MAX_HTTP_TEXT):
    return (type(value) is str and len(value) <= limit
            and not any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
                        for ch in value))


def _timeout_number(value: Any) -> float:
    number = _finite_number_or_none(value)
    if number is None or number <= 0 or number > MAX_HTTP_TIMEOUT:
        raise ValueError("invalid http timeout")
    return number


def http_timeout_or_raise(value: Any) -> Any:
    """有限正超时（秒）或四面全有限的 httpx.Timeout。

    None（httpx 无限等）、NaN/inf、负数、0、bool、字符串、
    巨值一律拒绝；Timeout 任一面 None/垃圾同拒。
    """
    # Identity first, name/module fallback (same ruling as
    # http_transport_or_raise below): importing the openai SDK
    # rewrites httpx.Timeout.__module__ to "openai" (its __init__
    # renames every re-exported symbol), so a name/module-only
    # check refuses a genuine httpx.Timeout whenever openai was
    # imported earlier in the process (CI 53211470804 shard5:
    # Timeout(5) refused, garbage still refused via the number
    # path, masking the break).  Identity against the real
    # httpx/httpx2 Timeout class cannot be renamed away.
    cls = type(value)
    is_timeout = cls.__name__ == "Timeout" and \
        type(cls.__module__) is str and \
        cls.__module__.startswith("httpx")
    if not is_timeout and cls.__name__ == "Timeout":
        import importlib

        for mod_name in ("httpx", "httpx2"):
            try:
                mod = importlib.import_module(mod_name)
            except Exception:  # noqa: BLE001 - alias may be absent
                continue
            if cls is mod.__dict__.get("Timeout"):
                is_timeout = True
                break
    if is_timeout:
        for attr in ("connect", "read", "write", "pool"):
            _timeout_number(vars(value).get(attr))
        return value
    return _timeout_number(value)


def http_method_or_raise(value: Any) -> str:
    if type(value) is not str or len(value) > 32 \
            or not _TOKEN_RE.match(value):
        raise ValueError("invalid http method")
    return value.upper()


def http_url_or_raise(value: Any) -> str:
    """http(s) 绝对 URL：有 host、无 userinfo、无空白/CTL。

    userinfo 凭据改走 headers/auth：URL 里的密码会随异常
    ``request.url`` 与日志原样泄漏（探针实证）。
    """
    if not _text_ok(value, MAX_HTTP_URL) or not value \
            or _CTL_RE.search(value):
        raise ValueError("invalid http url")
    parsed = urlparse(value)
    if parsed.scheme not in HTTP_SCHEMES or not parsed.hostname:
        raise ValueError("invalid http url")
    from src.common.redaction import contains_secret
    if contains_secret(parsed.hostname):
        raise ValueError("invalid http url host")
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

    # 单次判定读（header-check）：二次读原输入会被 evil items()
    # 造头、生成器耗尽静默空；只认判定快照。
    judged = headers_from_mapping_or_pairs(headers)
    out: Dict[str, str] = {}
    seen: Dict[str, str] = {}
    for name, value in judged.items():
        key = name.lower()
        if key in seen:
            if seen[key] != value:
                raise ValueError("duplicate http header with "
                                 "conflicting values")
            continue
        seen[key] = value
        out[name] = value
    return out


def _param_scalar(value: Any) -> bool:
    if type(value) is bool:
        return True
    if type(value) is str:
        return _text_ok(value)
    if type(value) is int:
        return value.bit_length() <= 256
    return type(value) is float and math.isfinite(value)


def http_params_or_raise(params: Any) -> Any:
    """查询参数判定并回判定快照（对列表），原输入不再二次读。

    evil Mapping items() 此前判定后原样交 httpx 二次读造
    secret 参数；裸串/None 值/NaN/巨 int/无界一律拒绝。
    合法密钥参数（Trello key 等）为调用方意图，不在此拒。
    """
    if params is None:
        return None
    if type(params) is dict:
        pairs = list(params.items())
    elif type(params) in (list, tuple):
        pairs = list(params)
    else:
        raise ValueError("http params must be a mapping or pairs")
    if len(pairs) > MAX_HTTP_PARAMS:
        raise ValueError("too many http params")
    out = []
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            raise ValueError("http params must be a mapping or pairs")
        key, value = pair
        if not _text_ok(key, 256) or not key or _CTL_RE.search(key):
            raise ValueError("invalid http param name")
        values = value if type(value) in (list, tuple) else [value]
        if not values or len(values) > MAX_HTTP_PARAMS or \
                not all(_param_scalar(v) for v in values):
            raise ValueError("invalid http param value")
        out.extend((key, v) for v in values)
    return out


def http_transport_or_raise(transport: Any) -> Any:
    """transport 须真 httpx 同步传输（BaseTransport 子类实例）。

    鸭子/描述符/元类/static 形状此前判定照收、请求时才
    ``__enter__`` 迟崩，描述符钩子还在判定里跑（secret 回吐）；
    实例影子 handle_request/close 只判类也照收。现只认 MRO 里
    有真 httpx/httpx2 BaseTransport（身份优先、名/模块兜底）、
    handle_request/close 在类字典里是普通函数、实例字典无影子
    的真传输；全程不 getattr，钩子永不跑。异步传输同拒（同步
    出口）。handle_request/close/__enter__/__exit__ 均须类字典
    普通函数（Client.__enter__ 真调 transport.__enter__）；
    MockTransport 无上下文协议的旧形状豁免后两项。
    """
    if transport is None:
        return None
    import types as _types

    cls = type(transport)
    mro = cls.__mro__
    # httpx 0.28 (uv.lock) MockTransport derives from
    # AsyncBaseTransport only and has no __enter__/__exit__;
    # it is still httpx's own dual sync/async transport and
    # the sync Client accepts it.  Accept that exact class
    # (handle_request/close still plain functions below);
    # async-only transports stay refused.
    # Identity first: a same-process test that rewrites
    # BaseTransport.__module__ (or a release moving the class)
    # must not make a real subclass read as a duck transport
    # (CI 53184780013: MockTransport passed, a plain
    # BaseTransport subclass was refused).  Name/module stays
    # as fallback for the httpx2 alias shape.
    real_base: tuple = ()
    real_mock: tuple = ()
    for mod_name in ("httpx", "httpx2"):
        try:
            import importlib

            mod = importlib.import_module(mod_name)
        except Exception:  # noqa: BLE001 - alias may be absent
            continue
        base = mod.__dict__.get("BaseTransport")
        if type(base) is type:
            real_base += (base,)
        mock = mod.__dict__.get("MockTransport")
        if type(mock) is type:
            real_mock += (mock,)

    def _named(c: Any, name: str) -> bool:
        return (c.__name__ == name
                and c.__module__.split(".")[0] in ("httpx", "httpx2"))

    is_mock = any(any(c is m for m in real_mock)
                  or _named(c, "MockTransport")
                  for c in mro)
    if not is_mock and not any(
            any(c is b for b in real_base)
            or _named(c, "BaseTransport")
            for c in mro):
        raise TypeError("invalid http transport")
    for name in ("handle_request", "close", "__enter__", "__exit__"):
        for klass in mro:
            if name in klass.__dict__:
                # A method inherited from httpx's own
                # BaseTransport/MockTransport is the library's
                # shape, whatever descriptor form that release
                # uses; only a user subclass redefining it must
                # present a plain function (descriptor hooks in
                # the subclass still refuse, never run).
                if any(klass is b for b in real_base + real_mock) or (
                        klass.__module__.split(".")[0] in (
                            "httpx", "httpx2")
                        and klass.__name__ in (
                            "BaseTransport", "AsyncBaseTransport",
                            "MockTransport")):
                    break
                if type(klass.__dict__[name]) is not _types.FunctionType:
                    raise TypeError("invalid http transport")
                break
        else:
            if is_mock and name in ("__enter__", "__exit__"):
                continue
            raise TypeError("invalid http transport")
    try:
        shadow = vars(transport)
    except TypeError:
        shadow = {}
    if type(shadow) is dict and any(
            name in shadow for name in
            ("handle_request", "close", "__enter__", "__exit__")):
        raise TypeError("invalid http transport")
    return transport


def http_auth_or_raise(auth: Any) -> Any:
    """auth 须 (str, str) 对或带 auth_flow 的 httpx Auth 形状。"""
    if auth is None:
        return None
    if type(auth) in (tuple, list):
        if len(auth) != 2 or not all(_text_ok(v, 4096) for v in auth) \
                or not auth[0]:
            raise ValueError("invalid http auth")
        return (auth[0], auth[1])
    # 真 httpx Auth 子类且 auth_flow 为类字典普通函数；描述符/
    # 元类钩子此前在判定里跑并回吐 secret（transport-check）。
    import types as _types

    mro = type(auth).__mro__
    if any(c.__name__ == "Auth"
           and c.__module__.split(".")[0] in ("httpx", "httpx2")
           for c in mro):
        for klass in mro:
            if "auth_flow" in klass.__dict__:
                if type(klass.__dict__["auth_flow"]) \
                        is _types.FunctionType:
                    try:
                        shadow = vars(auth)
                    except TypeError:
                        shadow = {}
                    if not (type(shadow) is dict
                            and "auth_flow" in shadow):
                        return auth
                break
    raise ValueError("invalid http auth")
