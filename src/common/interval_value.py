"""Interval judgement (interval-check).

Residual interval surfaces took caller/config values straight into
``time.sleep`` / ``psutil.wait`` / stream-coalesce windows: garbage
crashed (str/container), NaN/inf slept or coalesced forever, bool
read as 1 second, and a garbage parent-watch interval killed the
watch thread silently so the gateway became an orphan. This module
is the single authority: a usable interval is a true finite number
within the caller's bounds; anything else reads the caller's safe
default. A finite non-positive value reads 0 only where the caller
documents it as "disabled".
"""
from __future__ import annotations

import math
from typing import Any

__all__ = ["interval_ms_or_default", "interval_seconds_or_default"]

#: No poll/probe interval in Jarvis legitimately exceeds an hour;
#: beyond that the value is malformed (and overflows platform timers).
MAX_INTERVAL_SECONDS = 3600.0


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def interval_seconds_or_default(
    value: Any, default: float, *,
    low: float = 0.001, high: float = MAX_INTERVAL_SECONDS,
    allow_zero: bool = False,
) -> float:
    """Judged interval seconds, else the caller's safe ``default``."""
    number = _number(value)
    if number is not None:
        if allow_zero and number <= 0:
            return 0.0
        if low <= number <= high:
            return number
    fallback = _number(default)
    if fallback is not None and low <= fallback <= high:
        return fallback
    return 1.0


def interval_ms_or_default(
    value: Any, default: int, *, low: int, high: int,
) -> int:
    """Judged interval milliseconds: valid numbers clamp into
    ``[low, high]`` (existing SSE contract), garbage reads default."""
    number = _number(value)
    if number is None or number <= 0:
        return int(default)
    return int(min(max(number, low), high))
