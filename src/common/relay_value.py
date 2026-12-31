"""局域网中继判定唯一权威（relay-check 2026-12-26）。

lan_relay 本体此前手写判定：非 ASCII 秘密使 compare_digest
崩面且配对失败不计数；手机大小写变体身份/鉴权头与中继写入
头双发、转发身份头透传；编码/双斜杠/点段路径绕过封锁；
设备表/会话垃圾行崩面。身份头名单委托 http_headers 既有
权威（RELAY_IDENTITY_HEADERS / FORWARDED_IDENTITY_HEADERS），
本模块只判中继专属形状，不另起第二名单。
"""
from __future__ import annotations

import ipaddress
import json
import math
import unicodedata
import re
import secrets
import time
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import unquote

from src.common.http_headers import (
    FORWARDED_IDENTITY_HEADERS,
    RELAY_IDENTITY_HEADERS,
)
from src.common.policy_value import EMPTY_OR_DOT_SEGMENTS, int_in_range_or_default
from src.common.policy_value import has_surrogate as _has_surrogate
from src.common.policy_value import FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES

MAX_BODY_BYTES = 256 * 1024 * 1024
MAX_FORM_BYTES = 4096
MAX_HEADER_COUNT = 100
MAX_HEADER_VALUE = 8192

_HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate",
    "proxy-authorization", "te", "trailers", "transfer-encoding",
    "upgrade", "host", "origin", "referer", "cookie", "content-length",
}
# 手机自带一律不转发：中继身份/转发身份（中继自己写入真值）、
# 鉴权（中继代持会话令牌）、内部证明/签名/冒充面。
_STRIP_EXACT = _HOP_BY_HOP | set(RELAY_IDENTITY_HEADERS) | set(
    FORWARDED_IDENTITY_HEADERS) | {
    "forwarded", "authorization", "x-jarvis-token", "referrer",
    "x-jarvis-view-as", "x-jarvis-local-proof", "x-jarvis-reset-proof",
    "x-jarvis-load-shed", "x-jarvis-metrics-token", "x-jarvis-signature",
    "x-jarvis-signer-fingerprint", "x-jarvis-sync-nonce",
    "x-jarvis-sync-proof", "x-jarvis-sync-pub", "x-jarvis-sync-ts",
    "x-jarvis-delivery", "x-jarvis-frame-sha",
}
_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_HEADER_VALUE_BAD_RE = re.compile(r"[\x00-\x08\x0a-\x1f\x7f]")
_DIGITS_RE = re.compile(r"^[0-9]+$")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def secret_equal(supplied: Any, expected: Any) -> bool:
    """秘密等值：非字符串/空/非 ASCII 一律 False，永不崩。"""
    if type(supplied) is not str or type(expected) is not str:
        return False
    if not supplied or not expected:
        return False
    if _has_surrogate(supplied) or _has_surrogate(expected):
        return False
    if len(supplied) > 4096 or len(expected) > 4096:
        return False
    return secrets.compare_digest(
        supplied.encode("utf-8"), expected.encode("utf-8"))


def safe_header(name: Any, value: Any) -> bool:
    return (
        type(name) is str and type(value) is str
        and len(value) <= MAX_HEADER_VALUE
        and bool(_HEADER_NAME_RE.match(name))
        and not _HEADER_VALUE_BAD_RE.search(value))


def connection_tokens(values: Iterable[Any]) -> set:
    """Connection 头点名的 hop-by-hop 头名（小写集合）。"""
    out = set()
    if type(values) not in (list, tuple):
        return out
    for value in list(values)[:16]:
        if type(value) is not str or len(value) > 8192:
            continue
        for token in value.split(",")[:100]:
            token = token.strip().lower()
            if token and _HEADER_NAME_RE.match(token):
                out.add(token)
    return out


def _header_judgement(name: str) -> str:
    """头名判定拼写：分隔符影子同判（relay-check-d）。

    ``x_jarvis_token``/``x.jarvis.token`` 与中继自己写入的
    ``X-Jarvis-Token`` 并发给网关，下游若按分隔符归一读头
    就是第二枚身份头；判定折 ``_``/``.`` 为 ``-`` 并剥
    两端空白，存储/转发名不改写。普通自定义头
    （``x_custom_header``）折后不在剥离名单，照常转发。
    """
    return name.strip(" \t").lower().replace("_", "-").replace(".", "-")


def strip_upstream_header(name: Any, conn_tokens: Iterable[str] = ()) -> bool:
    if type(name) is not str:
        return True
    lowered = _header_judgement(name)
    tokens = {_header_judgement(t)
              for t in list(conn_tokens)[:1000] if type(t) is str} \
        if type(conn_tokens) in (list, tuple, set, frozenset) else set()
    if lowered in _STRIP_EXACT or lowered in tokens:
        return True
    # x-forwarded-* 全族（for/host/proto/port/server 等）手机自报不采信。
    # x-jarvis-* 全族同理：中继自己写入真值，未知内部头不透传给
    # 带共享密钥的网关请求（relay-check-c）；唯一例外是前端选
    # 空间的 x-jarvis-space-id（网关侧仍须核成员资格），且只认
    # 规范拼写，分隔符影子 ``x_jarvis_space_id`` 照剥。
    if lowered == "x-jarvis-space-id" \
            and "_" not in name and "." not in name:
        return False
    return lowered.startswith(("x-forwarded-", "x-jarvis-"))


def strip_response_header(name: Any, value: Any,
                          conn_tokens: Iterable[str] = (),
                          relay_cookie_name: str = "") -> bool:
    if type(name) is not str:
        return True
    lowered = _header_judgement(name)
    tokens = {_header_judgement(t)
              for t in list(conn_tokens)[:1000] if type(t) is str} \
        if type(conn_tokens) in (list, tuple, set, frozenset) else set()
    if lowered in _HOP_BY_HOP or lowered in tokens:
        return True
    # 响应面内部头全族不下发手机（relay-check-d）：此前只剥
    # relay/token 两枚，local-proof/signature/metrics-token
    # 等内部证明头照样泄漏到局域网手机。
    if lowered.startswith("x-jarvis-"):
        return True
    if lowered == "set-cookie" and relay_cookie_name and type(value) is str:
        cookie_name = value.split("=", 1)[0].strip()
        # 大小写影子名同判：第二枚影子 Cookie 不下发。
        if type(relay_cookie_name) is str \
                and cookie_name.casefold() == relay_cookie_name.casefold():
            return True
    return False


def normalized_path(path: Any) -> Optional[str]:
    """封锁判定用规范路径：解码、反斜杠、双斜杠、点段归一。

    垃圾（非字符串/控制字符/坏编码/超长）读 None，调用方
    fail-closed 拒绝。转发仍用原路径（只剥绝对形与 fragment），
    规范形只作判定，保守口径：%2f 读作分隔符。
    """
    if type(path) is not str or not path or len(path) > 8192:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in path):
        return None
    try:
        decoded = unquote(path, encoding="utf-8", errors="strict")
    except (ValueError, UnicodeDecodeError):
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in decoded):
        return None
    decoded = decoded.replace("\\", "/")
    parts: List[str] = []
    for segment in decoded.split("/"):
        if segment in EMPTY_OR_DOT_SEGMENTS:
            continue
        if segment == "..":
            if parts:
                parts.pop()
            continue
        parts.append(segment)
    return "/" + "/".join(parts)


def path_at_or_under(path: Any, prefix: str) -> bool:
    """规范路径是否等于 prefix 或在其下（段边界，非子串）。"""
    normalized = normalized_path(path)
    if normalized is None:
        return True  # 垃圾路径 fail-closed 按封锁读
    base = normalized_path(prefix)
    return normalized == base or normalized.startswith((base or "") + "/")


def content_length_or_none(values: Any) -> Optional[int]:
    """Content-Length 判定：缺失读 0，垃圾/冲突/超限读 None。

    ``values`` 为同名头值列表（重复冲突 fail-closed）；只认
    纯 ASCII 数字（int() 会照收 5_0/Unicode 数字/负数）。
    """
    if values is None:
        return 0
    if type(values) is str:
        values = [values]
    if type(values) not in (list, tuple) or len(values) > 16:
        return None
    items = list(values)
    if not items:
        return 0
    cleaned = []
    for item in items:
        if type(item) is not str:
            return None
        text = item.strip()
        if not _DIGITS_RE.match(text) or len(text) > 12:
            return None
        cleaned.append(int(text))
    if len(set(cleaned)) != 1:
        return None
    length = cleaned[0]
    return length if length <= MAX_BODY_BYTES else None


def _single_line(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    # 控制/代理/Cf（bidi 覆盖等）一律拒绝：代理字符进 json.dumps
    # 后 .encode("utf-8") 直接崩面，bidi 展示名可冒充（relay-check-c）。
    # 私用/未分配/包围标记/行段分隔同拒（relay-check-d）：
    # 影子字形展示名与真名并存冒充；行首组合标记无基字同拒。
    # café/中文/emoji 照常保留。
    if unicodedata.category(text[0]).startswith("M"):
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f
           or unicodedata.category(ch)
           in FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES
           or 0x20D0 <= ord(ch) <= 0x20F0
           or 0xFE20 <= ord(ch) <= 0xFE2F
           for ch in text):
        return None
    return text


def _display_line(value: Any, limit: int) -> Optional[str]:
    """展示字段：secret 形不骑行进状态/日志/bootstrap。"""
    text = _single_line(value, limit)
    if text is None:
        return None
    from src.common.audit_value import _split_secret
    from src.common.redaction import contains_secret
    # 分隔拆分 secret（s.k-<token>）与原形同判（relay-check-d），
    # 判定委托 audit 既有权威，不另立副本。
    compact = "".join(ch for ch in text if ch not in ".|:_/")
    if contains_secret(text) or _split_secret(text) \
            or (compact != text and _split_secret(compact)):
        return None
    return text


def _finite_number(value: Any) -> Optional[float]:
    # exact 真数字 + 有界：巨 int 不 OverflowError，evil 子类钩子不跑。
    if type(value) not in (int, float):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if not -253402300799 <= value <= 253402300799:
        return None
    # -0.0 归一正零（relay-check-d）：非规范零不进状态面。
    return float(value) + 0.0


def clean_token(value: Any) -> Optional[str]:
    text = _single_line(value, 4096)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def clean_session(value: Any) -> Optional[Dict[str, Any]]:
    """缓存会话清洗：令牌形状、过期、is_root 只认真 True。"""
    if type(value) is not dict:
        return None
    token = clean_token(value.get("access_token"))
    if token is None:
        return None
    expires = _finite_number(
        value.get("expires_at", value.get("expiresAt")))
    permissions = value.get("permissions")
    cleaned_permissions = []
    if type(permissions) in (list, tuple):
        from src.common.principal_names import shadow_fold_text
        seen_permissions = set()
        for item in list(permissions)[:200]:
            text = _display_line(item, 200)
            # 影子拼写权限与原形同一条，只留首形（relay-check-d）。
            if text and shadow_fold_text(text) not in seen_permissions:
                seen_permissions.add(shadow_fold_text(text))
                cleaned_permissions.append(text)
    principal = value.get("principal")
    cleaned_principal = None
    if type(principal) is dict:
        from src.common.principal_names import shadow_fold_text
        cleaned_principal = {}
        seen_principal_keys = set()
        for key in list(dict.keys(principal))[:50]:
            # 敏感键名（api_key/token/secret/password 等）整项丢弃，
            # 键本身 secret/bidi/代理形同样不骑行（relay-check-c）。
            segments = set(re.split(r"[^a-z0-9]+", key.lower())) \
                if type(key) is str else set()
            if _display_line(key, 100) is None or segments & {
                    "apikey", "token", "secret", "password", "passwd",
                    "credential", "credentials", "auth", "key",
                    # cookie/jwt/session/bearer 同为凭证键
                    # （relay-check-d），此前照骑 principal 面。
                    "cookie", "jwt", "session", "bearer",
                    "authorization"}:
                continue
            # 影子重复键（name + 全角 name）只留首形，
            # 第二拼写不冒充同一字段（relay-check-d）。
            folded_key = shadow_fold_text(key)
            if folded_key in seen_principal_keys:
                continue
            seen_principal_keys.add(folded_key)
            item = dict.get(principal, key)
            if type(item) in (str, int, float, bool) or item is None:
                if type(item) is str and (
                        len(item) > 500
                        or (item and _display_line(item, 500) is None)):
                    continue
                if type(item) is int and abs(item) > 10 ** 12:
                    continue
                if type(item) is float and (
                        not math.isfinite(item) or abs(item) > 10 ** 12):
                    continue
                if type(item) is float:
                    item = item + 0.0  # -0.0 归一正零
                cleaned_principal[key] = item
    return {
        "access_token": token,
        "principal": cleaned_principal,
        "display_name": _display_line(
            value.get("display_name", value.get("displayName")), 200),
        "scope": _display_line(value.get("scope"), 200),
        "permissions": cleaned_permissions,
        "expires_at": expires,
        "is_root": value.get("is_root", value.get("isRoot")) is True,
        "can_rotate_recovery": (
            value.get("can_rotate_recovery")
            if isinstance(value.get("can_rotate_recovery"), bool) else None),
    }


def session_fresh(session: Any, now: Optional[float] = None) -> bool:
    cleaned = clean_session(session)
    if cleaned is None:
        return False
    expires = cleaned.get("expires_at")
    if expires is None:
        return True
    judged_now = _finite_number(now)
    return expires > (time.time() if judged_now is None else judged_now) + 30


def clean_device_record(key: Any, value: Any) -> Optional[Dict[str, Any]]:
    """设备表行清洗：垃圾行读 None（不崩整表、不冒充设备）。"""
    if clean_device_id(key) is None:
        return None
    if type(value) is not dict:
        return None
    secret = clean_token(value.get("secret"))
    if secret is None:
        return None
    tokens: List[str] = []
    raw_tokens = value.get("tokens")
    if type(raw_tokens) in (list, tuple):
        for item in list(raw_tokens)[:1000]:
            token = clean_token(item)
            if token and token not in tokens:
                tokens.append(token)
    raw_ip = _single_line(value.get("ip"), 100)
    try:
        judged_ip = str(ipaddress.ip_address(raw_ip)) if raw_ip else ""
    except ValueError:
        judged_ip = ""
    return {
        "id": key,
        "secret": secret,
        "name": _display_line(value.get("name"), 100) or "手机",
        "ip": judged_ip,
        "paired_at": _finite_number(value.get("paired_at")) or 0.0,
        "last_seen_at": _finite_number(value.get("last_seen_at")) or 0.0,
        "tokens": tokens[-10:],
        "session": clean_session(value.get("session")),
    }


def clean_device_id(value: Any) -> Optional[str]:
    """设备身份判定：保留/Windows 别名/命名空间分隔形拒绝。

    ``null``/``global_legacy`` 占位、``CON``/``con.txt``/
    ``progra~1`` 别名、尾点、``device.alice``/``agent.alice``
    分隔命名空间此前照作设备身份与真设备并存（relay-check-d）；
    保留判定委托 principal 权威、别名茎委托 path 权威。
    ``console``/``auxiliary``/``mary-ann`` 照常保留。
    """
    if type(value) is not str or not _ID_RE.match(value):
        return None
    if value.endswith("."):
        return None
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import reserved_principal_identity
    from src.common.catalog_value import _leet_reserved_refused
    if _windows_alias_stem(value) \
            or reserved_principal_identity(value) \
            or _leet_reserved_refused(value):
        return None
    return value


def revoked_ids_or_empty(payload: Any) -> set:
    """网关撤销名单清洗：裸串不逐字拆，垃圾条目跳过，封顶。"""
    if type(payload) is not dict:
        return set()
    raw = dict.get(payload, "revoked_relay_device_ids")
    if type(raw) not in (list, tuple):
        return set()
    out = set()
    for item in list(raw)[:10000]:
        judged = clean_device_id(item)
        if judged is not None:
            out.add(judged)
    return out


def judged_epoch(value: Any) -> Optional[float]:
    """篡改的过期/锁定时刻：有限真数字才算，容器/串/NaN 读 None。"""
    return _finite_number(value)


def judged_count(value: Any) -> Optional[int]:
    """篡改的失败计数：真非负整数才算，bool/容器/串读 None。"""
    if type(value) is not int or value < 0:
        return None
    return min(value, 10 ** 12)


def port_or_none(value: Any, *, allow_zero: bool = False) -> Optional[int]:
    if type(value) is not int:
        return None
    low = 0 if allow_zero is True else 1
    return value if low <= value <= 65535 else None


def judged_upstream_status(value: Any) -> Optional[int]:
    """上游状态判定：真整数 200..599 才转发，1xx/垃圾读 None。

    中继不支持协议升级（101 WebSocket 无隧道实现），此前把 101
    当普通响应分块写回，手机以为升级成功实则假转发。
    """
    return int_in_range_or_default(value, 200, 599, None)


def judged_json_loads(text: Any):
    """网关响应 JSON：重复键整份拒绝，NaN/Infinity 读 None。

    重复 access_token/status 键 last-wins 换值不采信；非有限
    时间戳由 clean_* 读 None，不拖垮整份健康面（lan-check-b）。
    返回 (ok, value)。"""
    if type(text) is not str or len(text) > 1024 * 1024:
        return (False, None)

    from src.common.json_codec import strict_object_pairs as _no_duplicates, finite_parse_float_or_none

    try:
        return (True, json.loads(
            text, object_pairs_hook=_no_duplicates,
            parse_constant=lambda _name: None,
            parse_float=finite_parse_float_or_none))
    except (ValueError, RecursionError):
        return (False, None)


def clean_health(payload: Any, upstream_status: Any):
    """健康面清洗：上游非 200 不假报 200，时间戳只认有限数。

    返回 (relay_status, minimal)；payload 非映射读 None。
    """
    if type(payload) is not dict:
        return None
    status = judged_upstream_status(upstream_status)
    if status is None:
        status = 502
    minimal = {
        "status": _display_line(dict.get(payload, "status"), 50),
        "timestamp": _finite_number(dict.get(payload, "timestamp")),
    }
    return status, minimal


def parse_device_cookie(values: Any, cookie_name: str):
    """设备 Cookie 判定：精确名、只认一条，重复歧义 fail-closed。

    返回 (had_cookie, device_id, secret)；无/垃圾/重复时后两项
    读 None。had_cookie 只认精确名（此前子串匹配把
    xjarvis_relay_device 也算带了 Cookie，误计失败限流）。
    此前重复 Cookie 先错后对也放行，歧义不该靠逐条试。
    """
    had = False
    found = []
    if type(values) is str:
        values = [values]
    if type(values) not in (list, tuple) or len(values) > 16:
        return False, None, None
    items = list(values)
    if any(type(v) is not str for v in items):
        return False, None, None
    raw = "; ".join(items)
    if len(raw) > 8192:
        # 超长不截断判定：截断后藏着的重复 Cookie 此前被放行。
        return cookie_name in raw[:8192], None, None
    for part in raw.split(";"):
        name, sep, value = part.strip().partition("=")
        if name != cookie_name or not sep:
            continue
        had = True
        found.append(value)
    if len(found) != 1:
        return had, None, None
    device_id, sep, secret = found[0].partition(":")
    if not sep or len(device_id) > 128 or len(secret) > 4096:
        return had, None, None
    if clean_device_id(device_id) is None or not secret:
        return had, None, None
    return had, device_id, secret


def _one_header(values: Any) -> Optional[str]:
    if type(values) is str:
        values = [values]
    if type(values) not in (list, tuple) or len(values) > 16:
        return None
    items = list(values)
    if len(items) != 1 or type(items[0]) is not str \
            or len(items[0]) > MAX_HEADER_VALUE:
        return None
    # referer-check: 只剥 OWS，NBSP 等影子空不读缺席。
    return items[0].strip(" \t")


def origin_is_own(origin_values: Any, host_values: Any,
                  sec_fetch_site_values: Any = (),
                  referer_values: Any = (),
                  referrer_values: Any = ()) -> bool:
    """跨站写判定：Origin/Referer/Sec-Fetch-Site 任一说跨站即拒。

    此前无 Origin 一律放行：跨站表单/请求只要不带 Origin，
    哪怕 Sec-Fetch-Site: cross-site 或 Referer 是外站也照写。
    csrf-check-b：``referrer`` 拼写同判（网关/WS/旧服务
    referer-check 已修，中继漏读且照转发上游；配对 POST
    是中继本地面、没有网关兜底）。
    """
    for _values in (origin_values, host_values,
                    sec_fetch_site_values, referer_values,
                    referrer_values):
        if _values is not None and type(_values) not in (str, list, tuple):
            return False
    fetch_site = _one_header(sec_fetch_site_values) \
        if sec_fetch_site_values else ""
    if fetch_site is None:
        return False
    # referer-check: Sec-Fetch 判定归 csrf_value 唯一权威
    # （影子拼写/影子空同判），不再手写 lower 等值。
    from src.common.csrf_value import sec_fetch_cross_site
    if fetch_site and sec_fetch_cross_site(fetch_site):
        return False
    host = _one_header(host_values)
    if not host:
        return False
    # origin-check-b: Origin/Referer 同源判定归 origin_value
    # 唯一权威，不再手写字符串等值比 authority（无效端口/
    # 垃圾同串曾读自家，默认端口/尾点/IPv6 规范形曾误拒）。
    from src.common.origin_value import http_same_origin_as_host

    for values, allow_path in ((origin_values, False),
                               (referer_values, True),
                               (referrer_values, True)):
        if not values:
            continue
        text = _one_header(values)
        if text is None:
            return False
        if not text:
            continue
        if not http_same_origin_as_host(
                text, host, allow_path=allow_path):
            return False
    return True
