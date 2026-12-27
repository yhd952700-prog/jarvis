"""Monitor shape sole authority (monitor-check 20261226).

Covers residual monitor surfaces not judged by observability /
metrics / tracing / latency / sla checks: ``src.ai.opinion_monitor``
(space identity, stored watch rules, surge counts, entry evidence)
and ``src.mlops.monitoring`` (drift statistics, baseline samples,
drift/alert result shapes, anomaly/alert reads), plus (续批 b
20261227) ``src.health.health_check`` (check/result/aggregate/
registry/history shapes). Text/finite/count
judgements delegate to ``latency_value``; detail/metadata maps
delegate to ``tracing_value.attributes`` (sensitive values redacted,
containers never repr). TS opinion judgement (space gate, rule
truncation counts, sentiment, surge verdict) is untouched: this
module only judges the Python probe/entry shapes feeding it.
Garbage is fail-closed or neutral, never str()-ified into a space
identity, a baseline, or an alert. Judgement only.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from . import latency_value as _lv
from .tracing_value import attributes as _attributes

MAX_KEYWORD = 200
MAX_SAMPLES = 100000


def clean_text_or_none(value: Any, limit: int = 256) -> Optional[str]:
    """Real bounded single-line text only; container/surrogate/
    control garbage is None, never repr."""
    if not isinstance(value, str):
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    cleaned = "".join(
        ch if ch.isprintable() else " " for ch in value).strip()
    return cleaned[:limit] or None


def text(value: Any, default: str = "") -> str:
    return clean_text_or_none(value) or default


def keyword(value: Any) -> Optional[str]:
    return clean_text_or_none(value, MAX_KEYWORD)


def finite_or_none(value: Any) -> Optional[float]:
    return _lv.finite_or_none(value)


def finite_or(value: Any, default: float = 0.0) -> float:
    return _lv.finite_or(value, default)


def count(value: Any) -> int:
    return _lv.count(value)


def samples(value: Any) -> list:
    """Finite real samples only; bare string/container/bool/NaN
    entries are no observation, never char-split or poison."""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in list(value)[:MAX_SAMPLES]:
        judged = _lv.finite_or_none(item)
        if judged is not None:
            out.append(judged)
    return out


def nonneg_samples(value: Any) -> Optional[list]:
    """Count samples: every entry must be a finite non-negative
    real number, else the whole input is garbage (None)."""
    if not isinstance(value, (list, tuple)) or not value:
        return None
    out = []
    for item in list(value)[:MAX_SAMPLES]:
        judged = _lv.finite_or_none(item)
        if judged is None or judged < 0:
            return None
        out.append(judged)
    return out


def surge_count_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 10 ** 12 else None


def surge_factor_or_none(value: Any) -> Optional[float]:
    judged = _lv.finite_or_none(value)
    if judged is None or judged <= 0:
        return None
    return judged


def details(value: Any) -> dict:
    return _attributes(value)


def enum_or(value: Any, enum_cls: Any, default: Any) -> Any:
    """Enum member or its exact value only; garbage reads default,
    a truthy string like "false" never poses as a severity."""
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        for member in enum_cls:
            if member.value == value:
                return member
    return default


def ratio_or_none(value: Any) -> Optional[float]:
    judged = _lv.finite_or_none(value)
    if judged is None:
        return None
    return min(max(judged, 0.0), 1.0)


def threshold_or(value: Any, default: float) -> float:
    judged = _lv.finite_or_none(value)
    if judged is None or judged < 0 or not math.isfinite(judged):
        return default
    return judged


# --- health monitoring shapes (monitor-check 续批 b 20261227) ---
# src.health.health_check residual surface: check/result/aggregate/
# registry shapes. Same sole authority; garbage is fail-closed or
# neutral, never str()-ified into a name/message, never a crash.

MAX_HISTORY = 10000


def health_name(value: Any) -> str:
    return clean_text_or_none(value) or "unknown"


def health_message(value: Any) -> str:
    return clean_text_or_none(value, 2048) or ""


def judged_bool(value: Any, default: bool) -> bool:
    """Real bool only; garbage (incl. "false") reads the default."""
    return value if isinstance(value, bool) else default


def health_timeout(value: Any, default: float = 5.0) -> float:
    judged = _lv.finite_or_none(value)
    if judged is None or judged <= 0:
        return default
    return min(judged, 3600.0)


def nonneg_finite(value: Any) -> float:
    judged = _lv.finite_or_none(value)
    if judged is None or judged < 0:
        return 0.0
    return judged


def history_size(value: Any, default: int = 100) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    if value < 0:
        return default
    return min(value, MAX_HISTORY)


def limit_or(value: Any, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    if value < 0:
        return default
    return min(value, MAX_HISTORY)
