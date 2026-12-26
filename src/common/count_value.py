"""Count boundary validation (count-sweep 2026-12-26).

Single Python-side authority for "is this a usable count" at
external/storage boundaries: a count is a finite, non-negative
integer, never bool. Bare ``int(value or 0)`` lets negative
token/task counts through (poisoning totals and success
rates), counts ``True`` as 1, and raises OverflowError on
``inf`` from a malformed provider/checkpoint payload.
"""
from __future__ import annotations

import math
from typing import Any

#: SQLite INTEGER ceiling; a larger "count" cannot be stored
#: or summed downstream and is malformed by construction.
MAX_COUNT = 2**63 - 1


def nonneg_int(value: Any, default: int = 0) -> int:
    """Count as int if finite and >= 0, else ``default``.

    Numeric strings convert (existing usage-field contract);
    float counts truncate toward zero as ``int()`` did.
    """
    if isinstance(value, bool) or value is None:
        return default
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number) or number < 0:
        return default
    return min(int(number), MAX_COUNT)
