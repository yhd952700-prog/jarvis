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

from typing import Any
from src.common.policy_value import finite_number_or_none as _finite_number_or_none
_number = _finite_number_or_none  # sole authority: policy_value.finite_number_or_none (ci-other-cluster-a20)

__all__ = [
    "finite_or_none",
    "interval_ms_or_default",
    "interval_or_raise",
    "interval_seconds_or_default",
]

#: No poll/probe interval in Jarvis legitimately exceeds an hour;
#: beyond that the value is malformed (and overflows platform timers).
MAX_INTERVAL_SECONDS = 3600.0




def finite_or_none(value: Any) -> float | None:
    """True finite number as float, else None (bool/str/container
    and NaN/inf are not numbers here)."""
    return _number(value)


def interval_or_raise(
    value: Any, *, low: float = 0.0,
    high: float = MAX_INTERVAL_SECONDS,
) -> float:
    """Judged interval seconds or neutral ValueError (no echo).

    For caller-supplied waits/chain intervals where silently
    substituting a default would fake the requested cadence:
    garbage, bool, string, NaN/inf and out-of-bound values refuse
    before any sleep/schedule, instead of crashing ``float()`` /
    ``time.sleep`` or parking the chain effectively forever.
    """
    number = _number(value)
    lo = _number(low)
    hi = _number(high)
    if lo is None or hi is None:
        raise ValueError("interval_seconds bounds must be finite")
    if number is None or not lo <= number <= hi:
        raise ValueError("interval_seconds must be a finite number "
                         f"between {lo:g} and {hi:g}")
    return number


def interval_seconds_or_default(
    value: Any, default: float, *,
    low: float = 0.001, high: float = MAX_INTERVAL_SECONDS,
    allow_zero: bool = False,
) -> float:
    """Judged interval seconds, else the caller's safe ``default``."""
    lo = _number(low)
    hi = _number(high)
    fallback = _number(default)
    if lo is None or hi is None:
        return fallback if fallback is not None else 1.0
    number = _number(value)
    if number is not None:
        if allow_zero is True and number <= 0:
            return 0.0
        if lo <= number <= hi:
            return number
    if fallback is not None and lo <= fallback <= hi:
        return fallback
    return 1.0


def interval_ms_or_default(
    value: Any, default: int, *, low: int, high: int,
) -> int:
    """Judged interval milliseconds: valid numbers clamp into
    ``[low, high]`` (existing SSE contract), garbage reads default."""
    lo = _number(low)
    hi = _number(high)
    fallback = default if type(default) is int else 0
    if lo is None or hi is None:
        return fallback
    number = _number(value)
    if number is None or number <= 0:
        return fallback
    return int(min(max(number, lo), hi))
