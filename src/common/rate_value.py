"""Rate boundary validation (rate-sweep 2026-12-26).

Single authority for "is this a usable rate" at input/config/storage
boundaries: actions per window, requests per minute/hour, samples
per second. The traps this kills: a NaN per-minute limit whose
``> 0`` check is False so throttling silently disables itself, an
Inf/NaN action cap whose ``len >= cap`` is never True, a negative
or zero rate window that prunes every attempt and makes the rate
unlimited, and a zero/negative/huge sample rate crashing division
or allocating an unbounded tail buffer. Invalid rates land on the
caller's shipped default, never on unlimited; explicit 0 stays an
opt-out only where the caller passes ``low=0`` because 0 already
meant "disabled" there. Rate-limit counting itself stays with
``rate_counting``; this only decides whether a submitted/stored
rate may enter, reusing the size authority's finite judgement.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from .size_value import bounded_size, clamped_size, size_or_default

#: Sample-rate band for voice surfaces: below 1kHz is not audio,
#: above 384kHz is malformed by construction for this product.
MIN_SAMPLE_RATE = 1000
MAX_SAMPLE_RATE = 384000
DEFAULT_SAMPLE_RATE = 16000


def bounded_rate(
    value: Any, *, low: int = 0, high: int = 1000000
) -> Optional[int]:
    """Int rate if finite and within ``[low, high]``, else None.

    Numeric strings convert (existing config/storage contract);
    bool is never a rate.
    """
    return bounded_size(value, low=low, high=high)


def rate_or_default(
    value: Any, default: int, *, low: int = 0, high: int = 1000000
) -> int:
    """Submitted/stored rate if usable, else the shipped ``default``.

    For limits where 0 means "disabled", an invalid value must land
    on the default cap, never silently on 0.
    """
    return size_or_default(value, default, low=low, high=high)


def clamped_rate(
    value: Any, *, default: int, low: int = 0, high: int = 1000000
) -> int:
    """Finite rates clamp into ``[low, high]``; invalid -> ``default``."""
    return clamped_size(value, default=default, low=low, high=high)


def rate_window_or_default(
    value: Any, default: float, *, low: float = 0.1, high: float = 86400.0
) -> float:
    """Rate window in seconds if finite and in range, else ``default``.

    A negative/zero window prunes every recorded attempt, which is
    an unlimited rate; NaN never prunes and wedges the limiter shut.
    Neither may enter.
    """
    if isinstance(value, bool) or value is None:
        return float(default)
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return float(default)
    if not math.isfinite(number) or number < low or number > high:
        return float(default)
    return number


def sample_rate_or_default(
    value: Any, default: int = DEFAULT_SAMPLE_RATE
) -> int:
    """Audio sample rate if usable, else the shipped default."""
    return rate_or_default(
        value, default, low=MIN_SAMPLE_RATE, high=MAX_SAMPLE_RATE)
