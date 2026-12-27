"""载荷形状判定唯一权威（payload-check 20261226）。

input_guard 只做闸口编排；标签清洗、危险字符、严格 JSON、
回显脱敏、界限判定在此一处，禁止各调用面再写一份。
"""

from __future__ import annotations
import math
import re
from typing import Any

_BIDI = frozenset(range(0x202A, 0x202F)) | frozenset(range(0x2066, 0x206A)) | {0xFEFF}
_SECRET_KEY = re.compile(
    r"(token|secret|password|passwd|api[_-]?key|authorization|cookie|approval[_-]?id|credential|private[_-]?key)",
    re.I,
)
_SECRET_TEXT = re.compile(
    r"(token|secret|password|passwd|api[_-]?key|authorization|cookie|approval[_-]?id)\s*[:=]", re.I
)


def clean_label(value: Any, fallback: str = "该字段") -> str:
    if isinstance(value, str) and value.strip() and not is_unsafe_text(value):
        return value.strip()[:64]
    return fallback


def is_unsafe_text(value: Any) -> bool:
    if not isinstance(value, str):
        return True
    for char in value:
        code = ord(char)
        if code < 0x20 and char not in "\n\r\t":
            return True
        if 0x7F <= code <= 0x9F or 0xD800 <= code <= 0xDFFF or code in _BIDI:
            return True
    return False


def valid_bound(value: Any, *, allow_none: bool = False) -> bool:
    if value is None:
        return allow_none
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def strict_json_ok(value: Any, _seen: set[int] | None = None) -> bool:
    """严格 JSON：键须文本（int/True 键会碰撞丢数据）、浮点须有限。"""
    if value is None or isinstance(value, (str, bool, int)) and not isinstance(value, float):
        return not (isinstance(value, str) and is_unsafe_text(value))
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            return False
        seen.add(id(value))
        try:
            return all(
                isinstance(k, str) and not is_unsafe_text(k) and strict_json_ok(v, seen)
                for k, v in value.items()
            )
        finally:
            seen.discard(id(value))
    if isinstance(value, (list, tuple)):
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            return False
        seen.add(id(value))
        try:
            return all(strict_json_ok(v, seen) for v in value)
        finally:
            seen.discard(id(value))
    return False


def secret_key(key: Any) -> bool:
    return isinstance(key, str) and bool(_SECRET_KEY.search(key))


def secret_text(value: Any) -> bool:
    return isinstance(value, str) and bool(_SECRET_TEXT.search(value))
