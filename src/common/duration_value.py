"""Duration boundary validation (duration-sweep 2026-12-26).

Single Python-side authority for "is this a usable duration" at
input/storage/env boundaries. The trap this kills: NaN comparisons
are all False, so the common clamp idioms silently pick an endpoint
-- ``max(1.0, min(900.0, nan))`` is 900 (longest confirmation TTL),
``max(30.0, nan)`` is 30 (shortest audit retention, evidence purged
early), ``max(0.05, nan)`` is 0.05 (busiest poll). Inf is the other
endpoint: a lease/TTL that never expires, or a timedelta OverflowError.

Bool is never a duration. Numeric strings convert (existing
setter/storage contract). Judgement stays with TS cores where they
own it; this only decides whether a submitted/stored duration may
enter, and what safe value replaces one that may not.
"""
from __future__ import annotations

import math
from typing import Any, Optional

#: Hard ceiling for any single duration judgement: 10 years in
#: seconds. Beyond this a "duration" is malformed by construction
#: (timedelta/datetime overflow territory), not a real schedule.
MAX_DURATION_SECONDS = 10 * 365 * 86400.0


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number):
        return None
    return number


def bounded_duration(
    value: Any, *, low: float = 0.0, high: float = MAX_DURATION_SECONDS
) -> Optional[float]:
    """Float duration if finite and within ``[low, high]``, else None."""
    number = _finite_number(value)
    if number is None or number < low or number > high:
        return None
    return number


def duration_or_default(
    value: Any, default: float, *,
    low: float = 0.0, high: float = MAX_DURATION_SECONDS,
) -> float:
    """Stored/configured duration if usable, else the safe ``default``."""
    number = bounded_duration(value, low=low, high=high)
    return float(default) if number is None else number


def clamped_duration(
    value: Any, *, default: float,
    low: float = 0.0, high: float = MAX_DURATION_SECONDS,
) -> float:
    """Finite values clamp into ``[low, high]``; invalid -> ``default``.

    Unlike ``max(low, min(high, value))``, NaN/Inf/bool never
    silently become an endpoint.
    """
    number = _finite_number(value)
    if number is None:
        return float(default)
    return max(low, min(high, number))
