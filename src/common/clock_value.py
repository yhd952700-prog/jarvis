"""Injected-clock judgement sole authority (clock-check 2026-12-27).

Probes before fix: garbage injected clocks crashed confirmation
issue (sqlite IntegrityError / TypeError) or issued already-expired
tickets (bool/negative wall clock); a NaN monotonic clock bypassed
the observation rate limit forever (NaN comparisons prune every
event); warmup idle wait looped forever on NaN clock/params; a NaN
TTL-cache clock kept stale entries forever; lease ``_now_ms``
crashed on NaN.

Shape only, delegated to timestamp_value: bool/str/container/
NaN/inf/huge readings are never a clock.  Callers pick the failure
mode explicitly: security surfaces use ``*_or_none`` and fail
closed; availability surfaces use the fallback variants so a
garbage injected clock can neither crash nor disable enforcement
(rate limit / TTL / idle wait keep running on the real clock).
"""
from __future__ import annotations

import time
from typing import Any, Callable, Optional

from .timestamp_value import judged_epoch, judged_finite_number

__all__ = [
    "monotonic_or_none",
    "monotonic_reading",
    "wall_or_none",
    "wall_reading",
    "wall_reading_or_none",
]


def monotonic_or_none(value: Any) -> Optional[float]:
    """Finite non-negative monotonic reading or None."""
    number = judged_finite_number(value)
    return number if number is not None and number >= 0 else None


def wall_or_none(value: Any) -> Optional[float]:
    """Finite wall epoch (>= 0, renderable) or None."""
    return judged_epoch(value, minimum=0.0)


def _read(clock: Any) -> Any:
    if not callable(clock):
        return None
    try:
        return clock()
    except Exception:  # noqa: BLE001 - garbage clock reads as no clock
        return None


def monotonic_reading(
    clock: Any,
    fallback: Callable[[], float] = time.monotonic,
) -> float:
    """Judged monotonic reading; garbage clock uses the real one."""
    judged = monotonic_or_none(_read(clock))
    if judged is not None:
        return judged
    judged = monotonic_or_none(_read(fallback))
    return judged if judged is not None else 0.0


def wall_reading_or_none(clock: Any) -> Optional[float]:
    """Judged wall reading or None (security surfaces fail closed)."""
    return wall_or_none(_read(clock))


def wall_reading(
    clock: Any,
    fallback: Callable[[], float] = time.time,
) -> float:
    """Judged wall reading; garbage clock uses the real one."""
    judged = wall_reading_or_none(clock)
    if judged is not None:
        return judged
    judged = wall_reading_or_none(fallback)
    return judged if judged is not None else 0.0
