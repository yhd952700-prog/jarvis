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

from src.common.policy_value import HTTP_SCHEMES
from src.common.policy_value import SHADOW_IL_VARIANTS

import re
import unicodedata
from typing import Any, List, Optional, Tuple

from .idna_host import has_fake_a_label, to_ascii_hostname
from .origin_value import parse_origin_or_none

#: 名单封顶：配置垃圾无界入集是内存面，超限截断
#: （fail-closed，其余条目不生效）。
MAX_CORS_ORIGINS = 100
MAX_CORS_METHODS = 32
MAX_CORS_HEADERS = 64

_TOKEN = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_DEFAULT_PORTS = {"http": 80, "https": 443}
# cors-check-d/e: judged-row bound for config lists.  The
# cap counts only rows passing a cheap shape prescreen
# (deduplicated), never raw rows: 10001 junk rows hid a "*"
# (and valid entries) behind the old raw scan cap from the
# production startup refusal.
_MAX_SCAN = 10000
# Every character whose NFKC fold contains "*", plus the
# operator/small asterisk spellings d already judged:
# cheap substring scan, no per-row normalization.
_STAR_CHARS = ("*", "﹡", "＊", "∗", "✱", "⁎", "✳",
               "✴", "❋", "⁂", "✶", "✷", "✸", "✹", "✺",
               "✻", "✼", "✽", "✾", "❂", "❃", "❊",
               # cors-check-g: remaining dingbat / star
               # shapes and the entity-decoded star forms
               # (&star; / &bigstar; / &Star;) were not
               # wildcard_seen.
               "⁑", "✢", "✣", "✤", "✥", "✦", "✧", "✩",
               "✪", "✫", "✬", "✭", "✮", "✯", "✰", "✲",
               "✵", "✿", "❀", "❁", "❄", "❅", "❆", "❇",
               "❈", "❉", "٭", "★", "☆", "✡", "⍟", "⋆")


def _iter_items(value: Any):
    """Exact string items, deduplicated, no raw scan cap.

    Bare string is one entry; evil subclass hooks never
    run.  Callers apply cheap prescreens so junk rows do
    not eat the judged-row cap; the dedupe set itself is
    capped so distinct junk cannot grow it without bound.
    """
    if type(value) is str:
        yield value
        return
    if type(value) in (list, tuple):
        seen = set()
        for item in list(value):
            if type(item) is not str:
                continue
            if item in seen:
                continue
            if len(seen) < 20000:
                seen.add(item)
            yield item


def _decoded_copies(text: str) -> List[str]:
    """Entity/percent/escape-decoded copies, bounded.

    cors-check-e: ``allow&#95;origins`` / ``allow%5forigins``
    / ``en&#97;bled`` are the same config key written
    encoded; the shadow judgement only folded the raw
    spelling and the explicit restriction was ignored.
    Decoded copies are strictly shorter, so this ends.
    """
    import html
    from urllib.parse import unquote

    copies = [text]
    # cors-check-g: fullwidth encoding spellings
    # ("％2a" / "%２a" / "%2ａ") fold to the ASCII
    # encoding under NFKC; judgement only.
    folded = unicodedata.normalize("NFKC", text)
    if folded != text:
        copies.append(folded)
    decoded = text
    for _ in range(3):
        # cors-check-g: IIS "%u002a", legacy "&ast"
        # without semicolon, and overlong UTF-8 percent
        # bytes ("%c0%aa" for "*") are the same encoded
        # spelling; decode them before the generic pass.
        step = re.sub(
            r"%u([0-9a-fA-F]{4})",
            lambda m: chr(int(m.group(1), 16)), decoded)
        step = re.sub(r"&ast(?![0-9A-Za-z])", "*", step)
        step = re.sub(
            r"%([cC][0-1])%([89aAbB][0-9a-fA-F])",
            lambda m: chr(
                ((int(m.group(1), 16) & 0x1F) << 6)
                | (int(m.group(2), 16) & 0x3F)), step)
        nxt = re.sub(
            r"\\u([0-9a-fA-F]{4})",
            lambda m: chr(int(m.group(1), 16)),
            re.sub(r"\\x([0-9a-fA-F]{2})",
                   lambda m: chr(int(m.group(1), 16)),
                   unquote(html.unescape(step))))
        if nxt == decoded or len(nxt) >= len(decoded):
            break
        decoded = nxt
        copies.append(decoded)
    if folded != text:
        # The folded spelling decodes the same way.
        for copy in _decoded_copies(folded):
            if copy not in copies:
                copies.append(copy)
    return copies


def _secret_shaped(text: str) -> bool:
    # cors-check-c/d: secret / separator-split / percent- or
    # entity-encoded split secret spellings rode
    # allow_methods/allow_headers into preflight responses
    # and logs; judgement delegates to the discovery secret
    # authority (exact + split + decoded copies).
    from .discovery_value import _secret_shaped as judged

    return judged(text)


def _wildcard_shaped(item: str) -> bool:
    # cors-check-c/d/e/f: any asterisk spelling in an
    # origin entry is wildcard intent ("**", "*://host",
    # "https://*example.com", fullwidth/operator/low
    # asterisk, encoded "%2a"/"&#42;"/"&ast;") -- never
    # admitted, and production startup refusal must see
    # it, not silently drop it.  A valid origin never
    # contains an asterisk.  Cheap substring scan over
    # every row, however long, so junk prefixes and
    # overlong rows cannot hide it; decoded copies only
    # when an encoding marker is present.
    if any(star in item for star in _STAR_CHARS):
        return True
    if any(marker in item for marker in ("%", "&", "\\")) \
            or unicodedata.normalize("NFKC", item) != item:
        return any(star in copy
                   for copy in _decoded_copies(item)
                   for star in _STAR_CHARS)
    return False


def _token_shape(item: str, max_len: int) -> Optional[str]:
    # cors-check-d: OWS padding only -- shadow-whitespace
    # padding was swallowed by str.strip() and admitted;
    # edge punctuation (".GET", "-POST", "PUT.",
    # ".Authorization") rode the lists and never matches a
    # browser preflight token.  Cheap shape only; the
    # secret judgement runs on judged rows within cap.
    if type(max_len) is not int or len(item) > max_len + 64:
        return None
    text = item.strip(" \t")
    # cors-check-f: percent-encoded token spellings
    # ("G%45T"/"X-%41") are a second identity that never
    # matches a browser preflight token.
    if not text or len(text) > max_len or text == "*" \
            or "%" in text:
        return None
    if not text[0].isalnum() or not text[-1].isalnum() \
            or ".." in text:
        return None
    if not _TOKEN.match(text):
        return None
    return text


def _token_or_none(item: str, max_len: int) -> Optional[str]:
    text = _token_shape(item, max_len)
    if text is None or _secret_shaped(text):
        return None
    return text


def _key_matches(existing: Any, target: str) -> bool:
    """One cfg key is a shadow spelling of squashed target.

    cors-check-e: encoded spellings (entity/percent/escape)
    decode to the same key; overlong separator spellings
    (``allow___...___origins``) are the same key too -- the
    old 128-char skip ignored both and widened explicit
    restrictions back to defaults.
    """
    from .catalog_value import squashed_key

    if type(existing) is not str:
        return False
    if len(existing) > 8192:
        # Too long to decode cheaply: judge the ASCII
        # skeleton; an encoded overlong key cannot be
        # proven innocent, so it reads as a shadow.
        skeleton = "".join(re.findall(
            r"[0-9A-Za-z]+", existing))
        if squashed_key(skeleton) == target:
            return True
        return "&" in existing or "%" in existing
    copies = _decoded_copies(existing)
    # cors-check-f: legacy no-semicolon entity names
    # ("allow&lowbarorigins") are the same key with the
    # entity name written into it; removing the entity
    # sequence reads the shadow spelling.
    copies.append(re.sub(
        r"&(?:lowbar|UnderBar|sol|hyphen|dash|period|"
        r"colon|semi|comma|quest|num|percnt|ast|plus|"
        r"equals|verbar|excl|commat|grave);?",
        "", existing))
    # cors-check-g: leet spellings (enab1ed /
    # a11ow_origins / allow_0rigins / max_4ge) are the
    # same key; the authority entry/flag judgement did
    # not recognise them (unknown-section close lives
    # only in the consumer).  "1" folds both ways.
    leet = []
    for copy in copies:
        for one in SHADOW_IL_VARIANTS:
            leet.append(copy.translate(str.maketrans({
                "0": "o", "1": one, "3": "e", "4": "a",
                "5": "s", "7": "t", "8": "b",
                "@": "a", "$": "s"})))
    return any(squashed_key(copy) == target
               for copy in copies + leet)


def cors_shadow_key_present(cfg: Any, key: str) -> bool:
    """Shadow spelling of ``key`` present in exact dict cfg.

    Judgement delegates to the catalog squashed-key
    authority (case / fullwidth / separator / camel are one
    key) over raw and decoded copies; every key is scanned
    (10001 junk keys hid the shadow behind the old cap),
    garbage keys never crash.
    """
    if type(cfg) is not dict or type(key) is not str:
        return False
    from .catalog_value import squashed_key

    target = squashed_key(key)
    if not target:
        return False
    for existing in list(cfg):
        if existing != key and _key_matches(existing, target):
            return True
    return False


#: The closed cors config key set (shipped config uses
#: exactly these).  A shadow spelling of one is handled
#: per-entry; anything else is an unknown key.
CORS_KNOWN_KEYS = frozenset({
    "enabled", "allow_origins", "allow_methods",
    "allow_headers", "allow_credentials", "max_age",
})


def cors_unknown_key_present(cfg: Any) -> bool:
    """Unknown key in the cors section.

    cors-check-e: ``allow_origin`` / ``allow_credential``
    (singular typo spellings) were silently ignored and
    the explicit restriction widened back to localhost
    origins / credentials on.  The section is a closed
    set; an unknown key fails the section closed in the
    consumer instead of being dropped.
    """
    if type(cfg) is not dict:
        return False
    from .catalog_value import squashed_key

    known = {squashed_key(name) for name in CORS_KNOWN_KEYS}
    for existing in list(cfg):
        if type(existing) is str \
                and existing in CORS_KNOWN_KEYS:
            continue
        if any(_key_matches(existing, target)
               for target in known):
            continue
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


def _origin_prescreen(item: str) -> bool:
    """Cheap invalid-origin prescreen (cors-check-f).

    Rows that can never be a browser origin (non-http(s)
    scheme, userinfo, path/query/fragment, empty host
    label, bad port, secret-shaped) must not eat the
    judged-row cap and hide a valid origin behind 10001
    junk rows.  Full judgement stays in origin_value.
    """
    scheme, sep, rest = item.partition("://")
    if not sep or scheme.lower() not in HTTP_SCHEMES:
        return False
    authority, slash, tail = rest.partition("/")
    if slash and tail:
        return False
    if not authority or "@" in authority \
            or "?" in authority or "#" in authority:
        return False
    host = authority
    if authority.startswith("["):
        end = authority.find("]")
        if end < 0:
            return False
        host = authority[1:end]
        port = authority[end + 1:]
        if port:
            # cors-check-g: bound the port spelling
            # before int() -- a 5000-digit port crashed
            # config load on the int conversion limit.
            if not port.startswith(":") \
                    or not port[1:].isascii() \
                    or not port[1:].isdigit() \
                    or len(port[1:].lstrip("0")) > 5 \
                    or not 1 <= int(port[1:].lstrip("0")
                                    or "0") <= 65535:
                return False
        # cors-check-g: a bad IPv6 literal is cheap to
        # reject here; judged rows must not be eaten by
        # 10001 of them hiding a valid origin.
        import ipaddress

        if "%" in host:
            return False
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return False
    elif ":" in authority:
        host, _, port = authority.rpartition(":")
        if not port.isascii() or not port.isdigit() \
                or len(port.lstrip("0")) > 5 \
                or not 1 <= int(port.lstrip("0") or "0") \
                <= 65535:
            return False
    if not host or ".." in host or host.startswith(".") \
            or host.startswith("-"):
        return False
    if not authority.startswith("["):
        # cors-check-g: label shape (overlong label,
        # hyphen-edge label, bad punycode, overlong
        # host) is cheap; these invalid rows passed the
        # prescreen, ate the judged cap, and each paid
        # the expensive secret judgement first.
        bare = host[:-1] if host.endswith(".") else host
        if not bare or len(bare) > 253:
            return False
        for label in bare.split("."):
            if not label or len(label) > 63 \
                    or label.startswith("-") \
                    or label.endswith("-"):
                return False
            if any(ord(ch) <= 32 or ch in '%\\^`{|}~<>"'
                   for ch in label):
                return False
            if not label.isascii():
                try:
                    if len(to_ascii_hostname(label)) > 63:
                        return False
                except (UnicodeError, ValueError):
                    return False
            if label.lower().startswith("xn--") \
                    and has_fake_a_label(label):
                return False
    return not _secret_shaped(item)


def normalize_cors_origins(value: Any) -> Tuple[List[str], bool]:
    """origin 名单判定：归一、去重、封顶。

    返回 ``(origins, wildcard_seen)``；通配 ``*`` 本身永不
    入名单，调用方据 wildcard_seen 在 production 维持
    启动拒绝口径、非生产记警告丢弃。
    """
    origins: List[str] = []
    wildcard = False
    judged = 0
    # cors-check-c/e: scan every row for a wildcard --
    # breaking at the origins cap hid a "*" after 100
    # entries, and the raw scan cap hid it after 10001
    # junk rows, from the production startup refusal.
    # Junk rows (no scheme separator) never eat the
    # judged-row cap.
    for item in _iter_items(value):
        if _wildcard_shaped(item):
            wildcard = True
            continue
        if len(origins) >= MAX_CORS_ORIGINS \
                or len(item) > 8192 \
                or not _origin_prescreen(item):
            continue
        judged += 1
        if judged > _MAX_SCAN:
            continue
        origin = cors_origin_or_none(item)
        if origin and origin not in origins:
            origins.append(origin)
    return origins, wildcard


def normalize_cors_methods(value: Any) -> List[str]:
    """methods 判定：HTTP token 大写归一，通配/垃圾不入。"""
    methods: List[str] = []
    judged = 0
    for item in _iter_items(value):
        text = _token_shape(item, 32)
        if text is None:
            continue
        # cors-check-f: secret-shaped junk must not eat
        # the judged cap and hide a valid entry.
        if _secret_shaped(text):
            continue
        judged += 1
        if judged > _MAX_SCAN:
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
    judged = 0
    for item in _iter_items(value):
        text = _token_shape(item, 128)
        if text is None:
            continue
        if _secret_shaped(text):
            continue
        judged += 1
        if judged > _MAX_SCAN:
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
    # cors-check-e: typed zero shapes are explicit zero --
    # ``max_age: false`` / ``0.0`` read the 600 default and
    # widened the preflight cache.  Integral floats are
    # the same number; fractional garbage reads default.
    if type(value) is bool:
        # false is explicit off/zero; true is not a number
        # shape and keeps the shipped default (b guard).
        return 0 if value is False else default
    if type(value) is int:
        return value if 0 <= value <= 86400 else default
    if type(value) is float:
        if 0 <= value <= 86400 and value == int(value):
            return int(value)
        return default
    # cors-check-f: exact Decimal/Fraction zero is the
    # same typed zero; integral values in range are the
    # same number, fractional garbage reads default.
    from decimal import Decimal
    from fractions import Fraction

    if type(value) in (Decimal, Fraction):
        # cors-check-g: Decimal NaN/sNaN comparisons
        # raise InvalidOperation and crashed config
        # load; non-finite reads the default.
        if type(value) is Decimal \
                and not value.is_finite():
            return default
        if value == 0:
            return 0
        if 0 < value <= 86400 and value == int(value):
            return int(value)
        return default
    if type(value) is str and len(value) <= 32:
        # cors-check-d/e: shadow digits are the same number
        # -- an explicit fullwidth/superscript/entity zero
        # read the 600 default; non-canonical spellings
        # (+600 / 0600 / 6_00) are not guessed.
        decoded = _decoded_copies(value)[-1]

        def _fold(ch: str) -> str:
            # cors-check-f: fraction characters (½/⅓) are
            # category No but have no digit value; the
            # unguarded digit() call crashed config load.
            if unicodedata.category(ch) in ("Nd", "No"):
                try:
                    return str(unicodedata.digit(ch))
                except ValueError:
                    return ch
            return ch

        text = "".join(_fold(ch) for ch in decoded).strip(
            " \t\r\n\x0b\x0c")
        # cors-check-f: explicit zero spellings (000/+0/
        # -0/00.0, invisible padding) are zero, never the
        # 600 default widening the preflight cache.
        # cors-check-g: scientific / radix / dot /
        # underscore zero spellings and explicit off
        # words are the same explicit zero, never the
        # 600 default widening the preflight cache.
        if text.casefold() in ("false", "off", "zero"):
            return 0
        if re.fullmatch(
                r"[+-]?(?:0[xX]0+|0[oO]0+|0[bB]0+"
                r"|0(?:_?0)*(?:\.(?:_?0)*)?"
                r"(?:[eE][+-]?[0-9]+)?"
                r"|\.0+(?:[eE][+-]?[0-9]+)?)",
                text.strip("\u200b\ufeff\u2060\u00ad")):
            return 0
        if re.fullmatch(r"(0|[1-9][0-9]{0,4})(\.0+)?", text):
            number = int(text.split(".")[0])
            return number if number <= 86400 else default
    return default


__all__ = [
    "CORS_KNOWN_KEYS",
    "MAX_CORS_HEADERS",
    "MAX_CORS_METHODS",
    "MAX_CORS_ORIGINS",
    "cors_config_entry",
    "cors_flag_or_default",
    "cors_shadow_key_present",
    "cors_unknown_key_present",
    "cors_max_age_or_default",
    "cors_origin_or_none",
    "normalize_cors_headers",
    "normalize_cors_methods",
    "normalize_cors_origins",
]
