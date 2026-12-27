"""Rotation shape judgement sole authority (rotation-check 20261226).

Key-rotation surfaces read shapes raw: unknown key types silently fell
back to the JWT policy, NaN/future created_at read as not-due, now=0
was falsy-replaced by wall time, string/bool/negative TTLs computed
garbage, auto_rotate=False was ignored, garbage key rows crashed the
check face, garbage rotate results rode through, DEFAULT_POLICIES was
aliased mutable-global, and the singleton ignored later managers.
Fail-closed: only judged shapes rotate.
"""
from __future__ import annotations
import math
from typing import Any, Optional

MAX_TTL_DAYS = 3650
MAX_GRACE_DAYS = 365


def days_or_none(value: Any, lo: int, hi: int) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if lo <= value <= hi else None


def stamp_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    v = float(value)
    return v if math.isfinite(v) and v >= 0 else None


def id_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    v = value.strip()
    return v if v and len(v) <= 256 else None
