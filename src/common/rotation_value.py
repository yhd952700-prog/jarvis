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
from src.common.policy_value import finite_number_or_none
from typing import Any, Optional
from src.common.policy_value import int_in_range_or_none

MAX_TTL_DAYS = 3650
MAX_GRACE_DAYS = 365


days_or_none = int_in_range_or_none


def stamp_or_none(value: Any) -> Optional[float]:
    v = finite_number_or_none(value)
    return v if v is not None and v >= 0 else None


def id_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    v = value.strip()
    return v if v and len(v) <= 256 else None
