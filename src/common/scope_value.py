"""作用域形状判定唯一权威（scope-check 2026-12-27）。

此前 admin-scope 拒绝闩收不可哈希/巨型/容器 route（崩或 secret
骑行闩表）、篡改 expiry 崩或 inf 永闩、status 403.0 冒充真 403、
恶意 property 崩判定并回吐；terminal require_scope 把垃圾
space_id repr（含 secret）拼进错误。现 route/status/message/
expiry/闩表同一判定 fail-closed，垃圾不闩、不回吐、不崩。
runtime Space/agent/principal 判定仍归 session_value/owner_value，
本模块不另立第二套。
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional

ROUTE_KEY_MAX_CHARS = 2048
REFUSAL_MESSAGE_MAX_CHARS = 4096
MAX_LATCHED_ROUTES = 128


def route_key_or_none(value: Any) -> Optional[str]:
    """Bounded single-line latch route key, or None."""
    if not isinstance(value, str):
        return None
    key = value.strip()
    if not key or len(key) > ROUTE_KEY_MAX_CHARS:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in key):
        return None
    return key


def refusal_fields_match(status: Any, message: Any) -> bool:
    """Admin-scope refusal: real int 403 + bounded phrase message."""
    return (
        type(status) is int
        and status == 403
        and isinstance(message, str)
        and len(message) <= REFUSAL_MESSAGE_MAX_CHARS
        and "lacks the admin scope" in message
    )


def latch_expiry_or_none(value: Any) -> Optional[float]:
    """Stored latch expiry: finite real number, never inf/nan/bool."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    expiry = float(value)
    return expiry if math.isfinite(expiry) else None


def clean_latch_table(raw: Any) -> Dict[str, float]:
    """Judged latch entries only; garbage route/expiry dropped."""
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, float] = {}
    try:
        items = list(raw.items())
    except Exception:  # noqa: BLE001 - tampered mapping fail-closed
        return {}
    for route, expiry in items[:MAX_LATCHED_ROUTES * 4]:
        key = route_key_or_none(route)
        judged = latch_expiry_or_none(expiry)
        if key is None or judged is None:
            continue
        out[key] = judged
        if len(out) >= MAX_LATCHED_ROUTES:
            break
    return out
