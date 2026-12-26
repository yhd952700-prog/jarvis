"""Size boundary validation (size-sweep 2026-12-26).

Single Python-side authority for "is this a usable size" at
input/config/storage boundaries: a size is a finite,
non-negative integer number of bytes (or entries/dimension),
never bool. The traps this kills: ``max(0, int(-1))`` turning a
negative body limit into 0 = "unlimited" (fail-open), NaN caps
whose comparisons are all False so eviction never runs, inf
crashing ``int()``, and a zero/negative entry cap spinning an
eviction loop forever. Judgement stays with TS cores where they
own it; this only decides whether a submitted/stored size may
enter, and what safe value replaces one that may not.
"""
from __future__ import annotations

import math
from typing import Any, Optional

#: SQLite INTEGER ceiling; a larger "size" cannot be stored or
#: summed downstream and is malformed by construction.
MAX_SIZE = 2**63 - 1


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


def bounded_size(
    value: Any, *, low: int = 0, high: int = MAX_SIZE
) -> Optional[int]:
    """Int size if finite and within ``[low, high]``, else None.

    Numeric strings convert (existing config/storage contract);
    float sizes truncate toward zero as ``int()`` did.
    """
    number = _finite_number(value)
    if number is None or number < low or number > high:
        return None
    return int(number)


def size_or_default(
    value: Any, default: int, *,
    low: int = 0, high: int = MAX_SIZE,
) -> int:
    """Submitted/stored size if usable, else the safe ``default``.

    For limits where 0 means "unlimited", an invalid value must
    land on the default cap, never on 0.
    """
    size = bounded_size(value, low=low, high=high)
    return int(default) if size is None else size


def clamped_size(
    value: Any, *, default: int,
    low: int = 0, high: int = MAX_SIZE,
) -> int:
    """Finite values clamp into ``[low, high]``; invalid -> ``default``.

    Unlike ``max(low, min(high, value))``, NaN/Inf/bool never
    silently become an endpoint or disable eviction.
    """
    number = _finite_number(value)
    if number is None:
        return int(default)
    return max(low, min(high, int(number)))
