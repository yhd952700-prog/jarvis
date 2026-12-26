"""Money amount boundary validation (money-sweep 2026-12-26).

Single Python-side authority for "is this a usable money
amount" at input/storage boundaries: finite, non-negative,
never bool. NaN comparisons are all False, so a bare
``value < 0`` check lets NaN/Inf caps and prices through --
a NaN cap never triggers, an Inf price poisons every cost
total. Judgement (over/under limit) stays with the TS
budget/economy cores; this only decides whether a stored
or submitted amount may enter those cores at all.
"""
from __future__ import annotations

import math
from typing import Any, Optional


def finite_nonnegative(value: Any) -> Optional[float]:
    """Float amount if finite and >= 0, else None.

    Numeric strings convert (existing setter contract);
    bool is not money.
    """
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return number


def finite_positive(value: Any) -> Optional[float]:
    number = finite_nonnegative(value)
    if number is None or number <= 0:
        return None
    return number
