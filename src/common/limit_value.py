"""Upper-limit boundary validation (limit-sweep 2026-12-26).

Single authority for caps whose whole job is to bound something:
delegation depth, task counts, session/goal hot sets, in-flight
requests, concurrent executors, cache entries. A cap supplied as
inf/NaN/bool/huge used to crash ``int()`` or silently become
"unlimited" -- the exact failure the cap exists to prevent.
Finite values clamp into ``[low, high]``; invalid values land on
the shipped default, never on unlimited. Reuses the size
authority's finite-number judgement; this module only names the
limit semantics so call sites read as caps, not byte sizes.
"""
from __future__ import annotations

from typing import Any, Optional

from .size_value import bounded_size, clamped_size


def clamped_limit(value: Any, *, default: int, low: int = 1,
                  high: int = 10000) -> int:
    """Finite cap clamped to [low, high]; invalid -> default."""
    return clamped_size(value, default=default, low=low, high=high)


def bounded_limit(value: Any, *, low: int = 1,
                  high: int = 10000) -> Optional[int]:
    """Cap if finite and within [low, high], else None."""
    return bounded_size(value, low=low, high=high)
