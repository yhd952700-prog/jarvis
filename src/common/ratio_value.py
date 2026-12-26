"""Ratio boundary validation (ratio-sweep 2026-12-26).

Single Python-side authority for "is this a usable ratio" at
input/storage boundaries. A unit ratio is finite and in
``[0, 1]``; a percent is finite and in ``[0, 100]``. Bool is
never a ratio, and percent-shaped values (``80`` meaning 80%)
are rejected where a unit ratio is required instead of silently
becoming a threshold that can never fire -- or, after clamping,
one that always does.

The clamp helper matters: the common idiom
``max(0.0, min(1.0, nan))`` returns ``1.0`` in Python, so a
NaN trust/confidence score used to clamp to *maximum* trust.
Here non-finite values fall back to the caller's safe default;
only finite out-of-range values clamp.

Judgement stays with the existing TS cores where they own it;
this only decides whether a submitted/stored ratio may enter.
"""
from __future__ import annotations

import math
from typing import Any, Optional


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


def bounded_ratio(
    value: Any, *, low: float = 0.0, high: float = 1.0
) -> Optional[float]:
    """Float ratio if finite and within ``[low, high]``, else None.

    Numeric strings convert (existing setter/storage contract).
    """
    number = _finite_number(value)
    if number is None or number < low or number > high:
        return None
    return number


def unit_ratio(value: Any) -> Optional[float]:
    """Unit ratio in ``[0, 1]`` or None (percent values rejected)."""
    return bounded_ratio(value, low=0.0, high=1.0)


def percent_value(value: Any) -> Optional[float]:
    """Percent in ``[0, 100]`` or None."""
    return bounded_ratio(value, low=0.0, high=100.0)


def ratio_or_default(
    value: Any, default: float, *, low: float = 0.0, high: float = 1.0
) -> float:
    """Stored ratio if usable, else the safe ``default``."""
    number = bounded_ratio(value, low=low, high=high)
    return default if number is None else number


def clamped_unit_ratio(value: Any, *, default: float = 0.0) -> float:
    """Finite values clamp into ``[0, 1]``; invalid -> ``default``.

    Unlike ``max(0.0, min(1.0, value))``, NaN/Inf/bool never
    become 1.0.
    """
    number = _finite_number(value)
    if number is None:
        return default
    return max(0.0, min(1.0, number))
