"""Metrics shape sole authority (metrics-check 20261226).

Covers Prometheus label / flag / duration / count / status shapes for
``src.observability.metrics``. Garbage is never str()-ified into a
label (a dict provider must not become ``"{'token': ...}"`` in the
exposition, and unbounded garbage labels are a cardinality leak),
``"false"`` never reads as up/installed/failed/probe, and NaN/inf/
negative/string durations never poison a histogram or the alert
snapshot. Judgement only: counting/aggregation stays with callers.
"""
from __future__ import annotations

import math
from typing import Any, Optional

MAX_LABEL = 128
MAX_ENDPOINT = 256
MAX_DURATION = 7 * 24 * 3600.0
MAX_COUNT = 1e12


def label(value: Any, default: str = "unknown",
          max_len: int = MAX_LABEL) -> str:
    """Real single-line text only; container/control/surrogate/
    overlong garbage folds into one bounded ``default`` bucket."""
    if not isinstance(value, str):
        return default
    text = value.strip()
    if not text or len(text) > max_len:
        return default
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return default
    return text


def flag(value: Any) -> bool:
    """Only a real True counts; ``"false"``/1/containers read False."""
    return value is True


def _finite(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def duration_or_none(value: Any) -> Optional[float]:
    """Finite non-negative duration (capped); garbage reads as no
    observation, never a NaN histogram sample."""
    number = _finite(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_DURATION)


def count_or_zero(value: Any) -> float:
    """Finite non-negative count (tokens/sizes); garbage reads 0."""
    number = _finite(value)
    if number is None or number < 0:
        return 0.0
    return min(number, MAX_COUNT)


def gauge_or_none(value: Any) -> Optional[float]:
    """Finite non-negative gauge value; garbage reads as do-not-set."""
    number = _finite(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_COUNT)


def rate_or_none(value: Any) -> Optional[float]:
    """Success-rate percent clamped 0..100; garbage do-not-set."""
    number = _finite(value)
    if number is None:
        return None
    return max(0.0, min(100.0, number))


def status_code_or_none(value: Any) -> Optional[int]:
    """Only a real int HTTP status counts; ``"500"``/500.9/True
    never fabricate a 5xx."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100 <= value <= 599 else None


def audit_health(value: Any) -> tuple[float, float]:
    """(lag_seconds, failing) from an audit-health mapping; a
    non-dict/garbage age reads no-lag and only real True is failing."""
    if not isinstance(value, dict):
        return 0.0, 0.0
    age = duration_or_none(value.get("oldest_inflight_age_seconds"))
    return (age or 0.0), (1.0 if flag(value.get("failing")) else 0.0)
