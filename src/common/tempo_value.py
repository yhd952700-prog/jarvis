"""Tempo boundary validation (tempo-sweep 2026-12-26).

Single authority for "is this a tempo" at product boundaries:
an SMF set-tempo value is microseconds per quarter note, a
strict int in ``[1, 0xFFFFFF]`` (the 3-byte meta payload).
Zero is infinite BPM and never a tempo; bool, floats (even
integral, NaN, Inf), numeric strings and junk refuse as
``None`` so callers fail closed instead of guessing. The
duration judgement itself stays in the TS midi core, which
refuses malformed set-tempo events the same way.
"""
from __future__ import annotations
from src.common.policy_value import NUMPY_BOOL_TYPE_NAMES

from typing import Any, Optional

DEFAULT_TEMPO_US = 500_000  # 120 BPM, SMF default
TEMPO_US_LOW = 1
TEMPO_US_HIGH = 0xFF_FFFF


def tempo_us_or_none(value: Any) -> Optional[int]:
    """Set-tempo microseconds if a strict int in range."""
    if type(value) is not int:
        return None
    if type(value).__name__ in NUMPY_BOOL_TYPE_NAMES:
        return None
    if value < TEMPO_US_LOW or value > TEMPO_US_HIGH:
        return None
    return value
