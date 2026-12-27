"""Cookie / 浏览器会话形状判定唯一权威（cookie-check 2026-12-27）。

此前 storage_state 保存把字符串字符数/字典键数当 cookie 数报
saved，非 dict/int cookies 写完文件才崩（半成功）；载入只查
顶层 dict，垃圾 cookie 形状（str/int/容器 name）直达 Playwright。
现保存前/载入后同一判定：只认 Playwright storage_state 形状
（cookies/origins 列表、条目字段有界真类型），未知键丢弃，
垃圾整体 fail-closed（None），不编计数、不留半成品文件。
设备 Cookie 解析仍归 relay_value，本模块不另立第二解析。
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

MAX_COOKIES = 10_000
MAX_ORIGINS = 10_000
MAX_LOCAL_STORAGE = 10_000
_SAME_SITE = {"Strict", "Lax", "None"}


def _text(value: Any, limit: int, *, allow_empty: bool = False
          ) -> Optional[str]:
    if not isinstance(value, str) or len(value) > limit:
        return None
    if not allow_empty and not value:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def _cookie(item: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(item, dict):
        return None
    name = _text(item.get("name"), 256)
    value = _text(item.get("value"), 8192, allow_empty=True)
    if name is None or value is None:
        return None
    out: Dict[str, Any] = {"name": name, "value": value}
    for key, limit in (("domain", 253), ("path", 2048)):
        if key in item:
            judged = _text(item[key], limit, allow_empty=True)
            if judged is None:
                return None
            out[key] = judged
    if "expires" in item:
        expires = item["expires"]
        if isinstance(expires, bool) or not isinstance(
                expires, (int, float)) or not math.isfinite(expires):
            return None
        out["expires"] = expires
    for key in ("httpOnly", "secure"):
        if key in item:
            if not isinstance(item[key], bool):
                return None
            out[key] = item[key]
    if "sameSite" in item:
        if item["sameSite"] not in _SAME_SITE:
            return None
        out["sameSite"] = item["sameSite"]
    return out


def _origin(item: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(item, dict):
        return None
    origin = _text(item.get("origin"), 2048)
    if origin is None:
        return None
    out: Dict[str, Any] = {"origin": origin}
    if "localStorage" in item:
        entries = item["localStorage"]
        if not isinstance(entries, list) \
                or len(entries) > MAX_LOCAL_STORAGE:
            return None
        judged_entries: List[Dict[str, Any]] = []
        for entry in entries:
            if not isinstance(entry, dict):
                return None
            name = _text(entry.get("name"), 1024)
            value = _text(entry.get("value"), 65536, allow_empty=True)
            if name is None or value is None:
                return None
            judged_entries.append({"name": name, "value": value})
        out["localStorage"] = judged_entries
    return out


def judged_storage_state(state: Any) -> Optional[Dict[str, Any]]:
    """Playwright storage_state 判定；垃圾读 None（fail-closed）。"""
    if not isinstance(state, dict):
        return None
    cookies = state.get("cookies", [])
    origins = state.get("origins", [])
    if not isinstance(cookies, list) or len(cookies) > MAX_COOKIES:
        return None
    if not isinstance(origins, list) or len(origins) > MAX_ORIGINS:
        return None
    judged_cookies = []
    for item in cookies:
        judged = _cookie(item)
        if judged is None:
            return None
        judged_cookies.append(judged)
    judged_origins = []
    for item in origins:
        judged = _origin(item)
        if judged is None:
            return None
        judged_origins.append(judged)
    return {"cookies": judged_cookies, "origins": judged_origins}
