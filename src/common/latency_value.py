"""Latency shape sole authority (latency-check 20261226).

Covers residual latency surfaces not judged by observability-check
(http_latency window), loadbalance/failover (endpoint average) or
provider/metrics checks: the deleted mlops monitoring face's prediction
latency, metric recording and SLA evaluation. The millisecond
judgement delegates to ``failover_value.latency_ms``; this module
adds observation/average, window, text, finite-number and SLA
direction judgements. Garbage latency is no observation (never
poisons or dilutes the average), latency-like SLA metrics are
lower-is-better, and tampered state reads finite. Judgement only:
storage/aggregation stay with callers.
"""
from __future__ import annotations

import math
import re
import uuid
from typing import Any, Optional

from .failover_value import latency_ms as _latency_ms

MAX_TEXT = 256
MAX_WINDOW = 100000
MAX_PERIOD = 366 * 86400
_LATENCY_TOKENS = frozenset({
    "latency", "duration", "elapsed", "ttfb", "roundtrip",
})
_LATENCY_PHRASES = ("response_time", "round_trip", "time_to_first")


def latency_ms_or_none(value: Any) -> Optional[float]:
    """Real observed latency only; garbage/negative/bool is no
    observation. An explicit 0 is a real (instant) observation."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return _latency_ms(number)


def finite_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    return number if math.isfinite(number) else None


def finite_or(value: Any, default: float = 0.0) -> float:
    judged = finite_or_none(value)
    return default if judged is None else judged


def count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return min(max(value, 0), 10 ** 12)


def window(value: Any, default: int = 1000) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return default
    return min(value, MAX_WINDOW)


def period(value: Any, default: int = 86400) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return default
    return min(value, MAX_PERIOD)


def text(value: Any, default: str = "") -> str:
    if not isinstance(value, str):
        return default
    cleaned = "".join(
        ch if ch.isprintable() else " " for ch in value).strip()
    return cleaned[:MAX_TEXT] or default


def identity(value: Any) -> str:
    """Real id only; garbage mints a fresh uuid, never rides repr."""
    return text(value) or str(uuid.uuid4())


def ratio(value: Any, default: float) -> float:
    judged = finite_or_none(value)
    if judged is None:
        return default
    return min(max(judged, 0.0), 1.0)


def threshold(value: Any, default: float) -> float:
    judged = finite_or_none(value)
    if judged is None or judged < 0:
        return default
    return judged


def avg_latency(total: Any, observations: Any) -> float:
    judged_total = finite_or_none(total)
    judged_count = count(observations)
    if judged_total is None or judged_total < 0 or judged_count == 0:
        return 0.0
    result = judged_total / judged_count
    return result if math.isfinite(result) else 0.0


def is_latency_metric(name: Any) -> bool:
    judged = text(name).lower()
    if any(phrase in judged for phrase in _LATENCY_PHRASES):
        return True
    tokens = set(re.split(r"[^a-z0-9]+", judged))
    return bool(tokens & _LATENCY_TOKENS)


def sla_status(metric: Any, current: float, target: float,
               warn: float) -> str:
    if is_latency_metric(metric):
        if current <= target:
            return "met"
        return "warning" if current <= max(warn, target) else "breached"
    if current >= target:
        return "met"
    return "warning" if current >= warn else "breached"


def sla_compliant(metric: Any, value: float, target: float) -> bool:
    return value <= target if is_latency_metric(metric) else value >= target


MAX_FUTURE_SKEW_SECONDS = 300
MAX_VIOLATIONS = 1000


def parse_timestamp(value: Any):
    """Real ISO timestamp only (naive read as UTC); garbage is None,
    never a fabricated time. Stored legacy rows with unparseable
    stamps stay readable by callers, new entries are judged."""
    from datetime import datetime, timezone

    judged = text(value)
    if not judged:
        return None
    candidate = judged[:-1] + "+00:00" if judged.endswith(("Z", "z")) \
        else judged
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)
