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
import unicodedata
from typing import Any, List, Optional, Tuple

from .origin_value import parse_origin_or_none

#: 名单封顶：配置垃圾无界入集是内存面，超限截断
#: （fail-closed，其余条目不生效）。
MAX_CORS_ORIGINS = 100
MAX_CORS_METHODS = 32
MAX_CORS_HEADERS = 64

_TOKEN = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_DEFAULT_PORTS = {"http": 80, "https": 443}
# cors-check-d: scan bound for config lists -- the shared
# string_items 1000 cap hid a "*" (and valid entries) behind
# 1000 junk rows from the production startup refusal.
_MAX_SCAN = 10000


def _scan_items(value: Any) -> List[str]:
    """Exact string items, bounded scan, collect judged cap.

    Bare string is one entry; evil subclass hooks never run.
    """
    if type(value) is str:
        return [value] if len(value) <= 8192 else []
    if type(value) in (list, tuple):
        return [item for item in list(value)[:_MAX_SCAN]
                if type(item) is str and len(item) <= 8192]
    return []


def _secret_shaped(text: str) -> bool:
    # cors-check-c/d: secret / separator-split / percent- or
    # entity-encoded split secret spellings rode
    # allow_methods/allow_headers into preflight responses
    # and logs; judgement delegates to the discovery secret
    # authority (exact + split + decoded copies).
    from .discovery_value import _secret_shaped as judged

    return judged(text)


def _wildcard_shaped(item: str) -> bool:
    # cors-check-c/d: any asterisk spelling in an origin
    # entry is wildcard intent ("**", "*://host",
    # "https://*example.com", fullwidth/operator asterisk)
    # -- never admitted, and production startup refusal
    # must see it, not silently drop it.  A valid origin
    # never contains an asterisk.
    folded = unicodedata.normalize("NFKC", item[:8192])
    folded = folded.replace("∗", "*").replace("✱", "*")
    return "*" in folded


def _token_or_none(item: str, max_len: int) -> Optional[str]:
    # cors-check-d: OWS padding only -- shadow-whitespace
    # padding was swallowed by str.strip() and admitted;
    # edge punctuation (".GET", "-POST", "PUT.",
    # ".Authorization") rode the lists and never matches a
    # browser preflight token.
    text = item.strip(" \t")
    if not text or len(text) > max_len or text == "*":
        return None
    if not text[0].isalnum() or not text[-1].isalnum() \
            or ".." in text:
        return None
    if not _TOKEN.match(text) or _secret_shaped(text):
        return None
    return text


def cors_shadow_key_present(cfg: Any, key: str) -> bool:
    """Shadow spelling of ``key`` present in exact dict cfg.

    Judgement delegates to the catalog squashed-key
    authority (case / fullwidth / separator / camel are one
    key); scan bounded, garbage keys never crash.
    """
    if type(cfg) is not dict or type(key) is not str:
        return False
    from .catalog_value import squashed_key

    target = squashed_key(key)
    if not target:
        return False
    for existing in list(cfg)[:_MAX_SCAN]:
        if type(existing) is str and existing != key \
                and len(existing) <= 128 \
                and squashed_key(existing) == target:
            return True
    return False


def cors_config_entry(cfg: Any, key: str) -> Tuple[bool, Any]:
    """(explicit, value) for one cors config key.

    cors-check-d: a shadow spelling (allow-origins /
    allowMethods / max-age) was ignored and the explicit
    restriction widened back to shipped defaults; an
    exact+shadow conflict likewise ignored the shadow.
    Shadow or conflict reads explicit with no value, so
    callers fail closed (empty lists / max_age 0) instead
    of widening.  Absent reads (False, None).
    """
    if type(cfg) is not dict or type(key) is not str:
        return False, None
    if cors_shadow_key_present(cfg, key):
        return True, None
    if key in cfg:
        return True, cfg.get(key)
    return False, None


def cors_origin_or_none(value: Any) -> Optional[str]:
    """配置 origin → 浏览器序列化形；垃圾/通配/null 读 None。

    尾随 ``/``、大写 host、显式默认端口、IDN Unicode 归一
    到浏览器实际发送的 ``Origin`` 形；path/query/fragment/
    userinfo/非 http(s)/``*``/``null`` 永不入名单。
    """
    # cors-check-b: delegate to origin_value sole authority --
    # exact str, length-before-strip, raw tail (/./ and %2e
    # disguised paths), secret-shaped and unspecified hosts
    # all judged there; this surface only formats the browser
    # serialized form (default port omitted).
    parsed = parse_origin_or_none(value)
    if parsed is None:
        return None
    host = parsed.host_ascii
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
    # cors-check-c: scan the whole (already bounded) list for
    # a wildcard -- breaking at the origins cap hid a "*"
    # after 100 entries from the production startup refusal.
    for item in _scan_items(value):
        if _wildcard_shaped(item):
            wildcard = True
            continue
        if len(origins) >= MAX_CORS_ORIGINS:
            continue
        origin = cors_origin_or_none(item)
        if origin and origin not in origins:
            origins.append(origin)
    return origins, wildcard


def normalize_cors_methods(value: Any) -> List[str]:
    """methods 判定：HTTP token 大写归一，通配/垃圾不入。"""
    methods: List[str] = []
    for item in _scan_items(value):
        text = _token_or_none(item, 32)
        if text is None:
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
    for item in _scan_items(value):
        text = _token_or_none(item, 128)
        if text is None:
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

    # cors-check-b: exact dict only -- evil get/__contains__
    # hooks forged an enabled flag.
    if type(cfg) is not dict or type(key) is not str:
        return default
    # cors-check-c/d: a shadow duplicate key (Enabled /
    # fullwidth / allow-credentials / allowCredentials /
    # trailing space) beside the exact one is the same flag
    # written twice; the shadow false was ignored and the
    # exact true won.  Conflicting spellings fail closed.
    if cors_shadow_key_present(cfg, key):
        return False
    if key not in cfg:
        return default
    value = cfg.get(key)
    # cors-check-d: an exact bool is a typed fact, not a
    # word to judge -- routing it through the TS bool core
    # read explicit true as off whenever the core was
    # unavailable, while an absent flag read the default on.
    if type(value) is bool:
        return value
    parsed = parse_bool_or_none(value)
    return parsed if parsed is not None else False


def cors_max_age_or_default(value: Any, default: int = 600) -> int:
    """max_age 判定：exact 整数/纯数字串 0..86400，垃圾回默认。

    此前 gateway.main 手写判定：evil int 比较钩子绕界、
    evil str strip 造数字串，篡改值原样进 CORSMiddleware。
    """
    if type(default) is not int or not 0 <= default <= 86400:
        default = 600
    if type(value) is int:
        return value if 0 <= value <= 86400 else default
    if type(value) is str and len(value) <= 16:
        # cors-check-d: shadow digits are the same number --
        # an explicit fullwidth zero read the 600 default and
        # widened the preflight cache; non-canonical
        # spellings (+600 / 0600 / 6_00) are not guessed.
        text = "".join(
            str(unicodedata.decimal(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in value).strip(" \t")
        if re.fullmatch(r"0|[1-9][0-9]{0,4}", text):
            number = int(text)
            return number if number <= 86400 else default
    return default


__all__ = [
    "MAX_CORS_HEADERS",
    "MAX_CORS_METHODS",
    "MAX_CORS_ORIGINS",
    "cors_config_entry",
    "cors_flag_or_default",
    "cors_shadow_key_present",
    "cors_max_age_or_default",
    "cors_origin_or_none",
    "normalize_cors_headers",
    "normalize_cors_methods",
    "normalize_cors_origins",
]
