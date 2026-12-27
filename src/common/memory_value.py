"""记忆形状判定唯一权威（memory-check b 20261226）。

情景/元记忆：容器 goal/claim 绝不崩/repr、裸串 lessons/tags/sources
绝不逐字拆、banana outcome/confidence 绝不照存、"false" 旗标绝不
真值读、NaN importance/confidence 绝不破坏排序、垃圾 id/limit 读面
绝不崩、context/data 敏感键绝不骑行。通用旗标委托 upgrade_value。
"""
from __future__ import annotations
import math
from typing import Any, Optional
from src.common.upgrade_value import judged_flag

__all__ = [
    "clean_context",
    "judged_access_count",
    "judged_bytes",
    "judged_embedding",
    "judged_metadata",
    "judged_char_limit",
    "judged_count",
    "judged_duration_ms",
    "judged_enum",
    "judged_flag",
    "judged_id",
    "judged_identity",
    "judged_interval",
    "judged_limit",
    "judged_score",
    "judged_str_list",
    "judged_text",
    "judged_text_or_none",
    "judged_timestamp",
    "judged_memory_method",
    "judged_memory_params",
    "judged_memory_space",
    "memory_error_parts",
]
_SENSITIVE = {
    "token",
    "approval_id",
    "password",
    "secret",
    "api_key",
    "apikey",
    "authorization",
    "credential",
    "credentials",
    "private_key",
    "access_token",
    "refresh_token",
}


def _has_surrogate(value: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in value)


def judged_text(value: Any, what: str, cap: int = 10000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > cap or _has_surrogate(value):
        raise ValueError(f"invalid memory {what}")
    return value.strip()


def judged_text_or_none(value: Any, cap: int = 100000) -> Optional[str]:
    if not isinstance(value, str) or _has_surrogate(value) or len(value) > cap:
        return None
    text = value.strip()
    return text or None


def judged_identity(value: Any) -> Optional[str]:
    """Space/employee/project identity: true text, no whitespace/control."""
    text = judged_text_or_none(value, cap=256)
    if text is None or any(ch.isspace() or ord(ch) < 32 for ch in text):
        return None
    return text


def judged_char_limit(value: Any, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return value if 1 <= value <= 1000000 else default


def judged_bytes(value: Any, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        return default
    return min(int(number), 1 << 62)


def judged_interval(value: Any, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    return number if math.isfinite(number) and 0 < number <= 86400 else default


def judged_id(value: Any) -> Optional[str]:
    if not isinstance(value, str) or _has_surrogate(value):
        return None
    return value.strip() or None


def judged_str_list(value: Any, cap: int = 200) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if isinstance(value, (set, frozenset)):
        value = sorted(value, key=lambda v: v if isinstance(v, str) else "")
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value[:cap]:
        text = judged_text_or_none(item)
        if text:
            out.append(text)
    return out


def judged_limit(value: Any, default: int = 10, cap: int = 10000) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return min(cap, max(0, value))


def judged_count(value: Any, default: int, lo: int = 1, hi: int = 100000) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return min(hi, max(lo, value))


def judged_score(value: Any, default: float = 0.5) -> float:
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return min(1.0, max(0.0, number))


def judged_enum(value: Any, enum_cls: Any, what: str) -> Any:
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value.strip())
        except ValueError:
            pass
    raise ValueError(f"invalid memory {what}")


def judged_timestamp(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else default


def judged_duration_ms(value: Any) -> float:
    if isinstance(value, bool):
        return 0.0
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return min(86400000.0, max(0.0, number))


def _sensitive_key(key: Any) -> bool:
    return isinstance(key, str) and key.strip().lower().replace("-", "_") in _SENSITIVE


def _clean(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return None
    if isinstance(value, dict):
        return {
            k: _clean(v, depth + 1)
            for k, v in value.items()
            if isinstance(k, str) and not _sensitive_key(k)
        }
    if isinstance(value, (list, tuple)):
        return [_clean(v, depth + 1) for v in value[:100]]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return None


def clean_context(value: Any) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("invalid memory context")
    return _clean(value)


def judged_metadata(value: Any) -> dict:
    """Memory metadata: mapping only, sensitive keys never ride along."""
    return clean_context(value)


def judged_access_count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return min(value, 10**9)


def judged_embedding(value: Any) -> Optional[list]:
    """Embedding vector: finite numbers only, bounded; garbage -> None."""
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) > 8192:
        return None
    out = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None
        number = float(item)
        if not math.isfinite(number):
            return None
        out.append(number)
    return out


# ── memory-check-b 20261227: dual-engine memory contracts ──
# Residual faces: memory tool/cli/sleep + working-memory
# envelope/build/unwrap/transport echoed container reprs
# (secrets included), crashed on unhashable method / bare
# params / non-mapping response, error or sidecar outcome,
# and echoed transport/sidecar exception raw text.
# Judgement delegates to failure_value; no second copy.

def judged_memory_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_memory_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_memory_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def memory_error_parts(error: Any, refused: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = refused
    return parts
