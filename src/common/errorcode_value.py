"""错误码形状判定唯一权威（errorcode-check 2026-12-27）。

根级 error_types（JarvisError/Provider*/classify_error）共用
本判定：message 只认有界文本并脱敏、code 委托
registry_value.error_code_or_none、status 委托
http_status_or_none、provider/backend/config_key 只认有界单行
标签、severity 只认四档、retry_after 只认有限正数、attempts
只认真 int。垃圾 fail-closed 读中性兜底，容器 repr（含
secret）永不进异常文本，异常属性/文本读取本身永不崩。
CodedError（error-check）、ErrorDefinition/registry 本体
（definition-check）已判定面不重做。
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.redaction import redact_text
from src.common.registry_value import (
    error_code_or_none, http_status_or_none, registry_name_or_none)

__all__ = [
    "attempts_count", "config_key_or_none", "error_code",
    "error_label", "error_severity", "error_status", "error_text",
    "exc_attr", "retry_after_seconds", "safe_exc_text",
]

_MAX_TEXT = 2000
_SEVERITIES = frozenset({"low", "medium", "high", "critical"})


def error_text(value: Any, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    if any((ord(c) < 0x20 and c not in "\n\t") or ord(c) == 0x7F
           for c in value):
        return fallback
    redacted = redact_text(value[:_MAX_TEXT])
    return redacted if redacted.strip() else fallback


def error_label(value: Any, fallback: str) -> str:
    judged = registry_name_or_none(value)
    return judged if judged is not None else fallback


def config_key_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return registry_name_or_none(value)


def error_code(value: Any, fallback: str) -> str:
    judged = error_code_or_none(value)
    return judged if judged is not None else fallback


def error_severity(value: Any) -> str:
    if isinstance(value, str) and value.strip().lower() in _SEVERITIES:
        return value.strip().lower()
    return "medium"


def error_status(value: Any) -> Optional[int]:
    return http_status_or_none(value)


def retry_after_seconds(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0 or number > 86400:
        return None
    return value if isinstance(value, int) else number


def attempts_count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 1
    return value if 1 <= value <= 1000 else 1


def exc_attr(exc: Any, name: str) -> Any:
    """Read an exception attribute; evil properties read None."""
    try:
        return getattr(exc, name, None)
    except Exception:
        return None


def safe_exc_text(exc: Any) -> str:
    """Bounded redacted exception text; evil __str__ reads empty."""
    try:
        text = str(exc)
    except Exception:
        return ""
    return error_text(text, "")
