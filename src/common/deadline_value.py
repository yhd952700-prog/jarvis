"""Deadline judgement sole authority (deadline-check 2026-12-27).

Residual deadline surfaces took caller/stored values straight into
deadline arithmetic: workflow agent ``int(timeout_seconds)`` crashed
on NaN/inf and built an astronomical deadline from 1e308, gateway
``max(0.0, timeout)`` crashed on str/container and read inf as
wait-forever, RSS/IPC ``monotonic() + timeout`` likewise, and the
GDPR data-subject request crashed on container ``submitted_at``
while keeping container/``"false"``/inf ``deadline`` values that
never read overdue.  Shape only, delegated to timestamp_value /
clock_value: a usable wait is a true finite number in range,
anything else reads the caller's safe default; an epoch deadline
is a true finite positive epoch or None.
"""
from __future__ import annotations

import time
from typing import Any, Callable, Optional

from .clock_value import monotonic_reading, wall_reading
from .timestamp_value import judged_epoch, judged_finite_number

__all__ = [
    "derived_epoch_deadline",
    "epoch_deadline_or_none",
    "monotonic_deadline",
    "wait_seconds_or_default",
    "wall_deadline",
]

#: No single deadline wait in Jarvis legitimately exceeds a day.
MAX_WAIT_SECONDS = 86400.0


def wait_seconds_or_default(
    value: Any,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_WAIT_SECONDS,
) -> float:
    """Judged wait seconds in ``[low, high]``, else safe default."""
    number = judged_finite_number(value)
    if number is not None and low <= number <= high:
        return number
    fallback = judged_finite_number(default)
    if fallback is not None and low <= fallback <= high:
        return fallback
    return min(max(10.0, low), high)


def monotonic_deadline(
    value: Any,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_WAIT_SECONDS,
    clock: Callable[[], float] = time.monotonic,
) -> float:
    """Bounded monotonic deadline; garbage wait/clock never hangs."""
    return monotonic_reading(clock) + wait_seconds_or_default(
        value, default, low=low, high=high)


def wall_deadline(
    value: Any,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_WAIT_SECONDS,
    clock: Callable[[], float] = time.time,
) -> float:
    """Bounded wall-clock deadline; garbage wait/clock never hangs."""
    return wall_reading(clock) + wait_seconds_or_default(
        value, default, low=low, high=high)


def epoch_deadline_or_none(value: Any) -> Optional[float]:
    """True finite positive epoch deadline, else None (unset)."""
    return judged_epoch(value, minimum=0.0) if (
        judged_finite_number(value) or 0) > 0 else None


def derived_epoch_deadline(start: Any, window_seconds: Any) -> Optional[float]:
    """``start + window`` only when both are judged shapes."""
    epoch = epoch_deadline_or_none(start)
    window = judged_finite_number(window_seconds)
    if epoch is None or window is None or window <= 0:
        return None
    return judged_epoch(epoch + window, minimum=0.0)
