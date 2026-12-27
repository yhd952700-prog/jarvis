"""局域网中继判定唯一权威（relay-check 2026-12-26）。

lan_relay 本体此前手写判定：非 ASCII 秘密使 compare_digest
崩面且配对失败不计数；手机大小写变体身份/鉴权头与中继写入
头双发、转发身份头透传；编码/双斜杠/点段路径绕过封锁；
设备表/会话垃圾行崩面。身份头名单委托 http_headers 既有
权威（RELAY_IDENTITY_HEADERS / FORWARDED_IDENTITY_HEADERS），
本模块只判中继专属形状，不另起第二名单。
"""
from __future__ import annotations

import math
import re
import secrets
import time
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import unquote

from src.common.http_headers import (
    FORWARDED_IDENTITY_HEADERS,
    RELAY_IDENTITY_HEADERS,
)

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
    "forwarded", "authorization", "x-jarvis-token",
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
    if not isinstance(supplied, str) or not isinstance(expected, str):
        return False
    if not supplied or not expected:
        return False
    if len(supplied) > 4096 or len(expected) > 4096:
        return False
    return secrets.compare_digest(
        supplied.encode("utf-8"), expected.encode("utf-8"))


def safe_header(name: Any, value: Any) -> bool:
    return (
        isinstance(name, str) and isinstance(value, str)
        and len(value) <= MAX_HEADER_VALUE
        and bool(_HEADER_NAME_RE.match(name))
        and not _HEADER_VALUE_BAD_RE.search(value))


def connection_tokens(values: Iterable[Any]) -> set:
    """Connection 头点名的 hop-by-hop 头名（小写集合）。"""
    out = set()
    for value in values or ():
        if not isinstance(value, str):
            continue
        for token in value.split(","):
            token = token.strip().lower()
            if token and _HEADER_NAME_RE.match(token):
                out.add(token)
    return out


def strip_upstream_header(name: Any, conn_tokens: Iterable[str] = ()) -> bool:
    if not isinstance(name, str):
        return True
    lowered = name.lower()
    if lowered in _STRIP_EXACT or lowered in set(conn_tokens or ()):
        return True
    # x-forwarded-* 全族（for/host/proto/port/server 等）手机自报不采信。
    return lowered.startswith("x-forwarded-")


def strip_response_header(name: Any, value: Any,
                          conn_tokens: Iterable[str] = (),
                          relay_cookie_name: str = "") -> bool:
    if not isinstance(name, str):
        return True
    lowered = name.lower()
    if lowered in _HOP_BY_HOP or lowered in set(conn_tokens or ()):
        return True
    if lowered in ("x-jarvis-relay", "x-jarvis-token"):
        return True
    if lowered == "set-cookie" and relay_cookie_name and isinstance(value, str):
        cookie_name = value.split("=", 1)[0].strip()
        if cookie_name == relay_cookie_name:
            return True
    return False


def normalized_path(path: Any) -> Optional[str]:
    """封锁判定用规范路径：解码、反斜杠、双斜杠、点段归一。

    垃圾（非字符串/控制字符/坏编码/超长）读 None，调用方
    fail-closed 拒绝。转发仍用原路径（只剥绝对形与 fragment），
    规范形只作判定，保守口径：%2f 读作分隔符。
    """
    if not isinstance(path, str) or not path or len(path) > 8192:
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
        if segment in ("", "."):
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
    if isinstance(values, str):
        values = [values]
    try:
        items = list(values)
    except TypeError:
        return None
    if not items:
        return 0
    cleaned = []
    for item in items:
        if not isinstance(item, str):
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
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in text):
        return None
    return text


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def clean_token(value: Any) -> Optional[str]:
    text = _single_line(value, 4096)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def clean_session(value: Any) -> Optional[Dict[str, Any]]:
    """缓存会话清洗：令牌形状、过期、is_root 只认真 True。"""
    if not isinstance(value, dict):
        return None
    token = clean_token(value.get("access_token"))
    if token is None:
        return None
    expires = _finite_number(
        value.get("expires_at", value.get("expiresAt")))
    permissions = value.get("permissions")
    cleaned_permissions = []
    if isinstance(permissions, (list, tuple)):
        for item in permissions[:200]:
            text = _single_line(item, 200)
            if text:
                cleaned_permissions.append(text)
    principal = value.get("principal")
    cleaned_principal = None
    if isinstance(principal, dict):
        cleaned_principal = {}
        for key, item in list(principal.items())[:50]:
            if not isinstance(key, str):
                continue
            if isinstance(item, (str, int, float, bool)) or item is None:
                if isinstance(item, str) and len(item) > 500:
                    continue
                if isinstance(item, float) and not math.isfinite(item):
                    continue
                cleaned_principal[key[:100]] = item
    return {
        "access_token": token,
        "principal": cleaned_principal,
        "display_name": _single_line(
            value.get("display_name", value.get("displayName")), 200),
        "scope": _single_line(value.get("scope"), 200),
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
    return expires > (time.time() if now is None else now) + 30


def clean_device_record(key: Any, value: Any) -> Optional[Dict[str, Any]]:
    """设备表行清洗：垃圾行读 None（不崩整表、不冒充设备）。"""
    if not isinstance(key, str) or not _ID_RE.match(key):
        return None
    if not isinstance(value, dict):
        return None
    secret = clean_token(value.get("secret"))
    if secret is None:
        return None
    tokens: List[str] = []
    raw_tokens = value.get("tokens")
    if isinstance(raw_tokens, (list, tuple)):
        for item in raw_tokens:
            token = clean_token(item)
            if token and token not in tokens:
                tokens.append(token)
    return {
        "id": key,
        "secret": secret,
        "name": _single_line(value.get("name"), 100) or "手机",
        "ip": _single_line(value.get("ip"), 100) or "",
        "paired_at": _finite_number(value.get("paired_at")) or 0.0,
        "last_seen_at": _finite_number(value.get("last_seen_at")) or 0.0,
        "tokens": tokens[-10:],
        "session": clean_session(value.get("session")),
    }


def clean_device_id(value: Any) -> Optional[str]:
    return value if isinstance(value, str) and _ID_RE.match(value) else None


def revoked_ids_or_empty(payload: Any) -> set:
    """网关撤销名单清洗：裸串不逐字拆，垃圾条目跳过，封顶。"""
    if not isinstance(payload, dict):
        return set()
    raw = payload.get("revoked_relay_device_ids")
    if not isinstance(raw, (list, tuple)):
        return set()
    out = set()
    for item in raw[:10000]:
        if isinstance(item, str) and _ID_RE.match(item):
            out.add(item)
    return out


def judged_epoch(value: Any) -> Optional[float]:
    """篡改的过期/锁定时刻：有限真数字才算，容器/串/NaN 读 None。"""
    return _finite_number(value)


def judged_count(value: Any) -> Optional[int]:
    """篡改的失败计数：真非负整数才算，bool/容器/串读 None。"""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return min(value, 10 ** 12)


def port_or_none(value: Any, *, allow_zero: bool = False) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    low = 0 if allow_zero else 1
    return value if low <= value <= 65535 else None


def judged_upstream_status(value: Any) -> Optional[int]:
    """上游状态判定：真整数 200..599 才转发，1xx/垃圾读 None。

    中继不支持协议升级（101 WebSocket 无隧道实现），此前把 101
    当普通响应分块写回，手机以为升级成功实则假转发。
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 200 <= value <= 599 else None


def clean_health(payload: Any, upstream_status: Any):
    """健康面清洗：上游非 200 不假报 200，时间戳只认有限数。

    返回 (relay_status, minimal)；payload 非映射读 None。
    """
    if not isinstance(payload, dict):
        return None
    status = judged_upstream_status(upstream_status)
    if status is None:
        status = 502
    minimal = {
        "status": _single_line(payload.get("status"), 50),
        "timestamp": _finite_number(payload.get("timestamp")),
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
    if isinstance(values, str):
        values = [values]
    try:
        items = list(values or ())
    except TypeError:
        return False, None, None
    raw = "; ".join(v for v in items if isinstance(v, str))[:8192]
    for part in raw.split(";"):
        name, sep, value = part.strip().partition("=")
        if name != cookie_name or not sep:
            continue
        had = True
        if value:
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
    if isinstance(values, str):
        values = [values]
    try:
        items = list(values or ())
    except TypeError:
        return None
    if len(items) != 1 or not isinstance(items[0], str):
        return None
    return items[0].strip()


def origin_is_own(origin_values: Any, host_values: Any,
                  sec_fetch_site_values: Any = (),
                  referer_values: Any = ()) -> bool:
    """跨站写判定：Origin/Referer/Sec-Fetch-Site 任一说跨站即拒。

    此前无 Origin 一律放行：跨站表单/请求只要不带 Origin，
    哪怕 Sec-Fetch-Site: cross-site 或 Referer 是外站也照写。
    """
    fetch_site = _one_header(sec_fetch_site_values) \
        if sec_fetch_site_values else ""
    if fetch_site is None:
        return False
    if fetch_site and fetch_site.lower() not in ("same-origin", "none"):
        return False
    host = _one_header(host_values)
    if host is None:
        return False
    host = host.lower()
    if not host or any(ch in host for ch in " \t\r\n/@"):
        return False
    for values in (origin_values, referer_values):
        if not values:
            continue
        text = _one_header(values)
        if text is None:
            return False
        if not text:
            continue
        # Origin 形如 scheme://host；Referer 带路径，只核 scheme+host。
        scheme, sep, rest = text.partition("://")
        if not sep or scheme.lower() != "http":
            return False
        authority = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
        if "@" in authority or authority.lower() != host:
            return False
        if values is origin_values:
            tail = rest[len(authority):]
            if tail not in ("", "/"):
                return False
    return True
