"""Enum judgement: the single authority (enum-check 2026-12-27).

Enum faces were hand-judged per module with
``getattr(value, "value", value)``: any object with a ``value``
property forged an enum member (a fake ``.value == "admin"``
passed benchmark/github/confluence enum gates), evil ``str``
subclasses forged canonical words through ``strip()``/``lower()``
hooks, an evil candidate in the allowed table made membership
return the non-canonical input, and ``str`` subclasses rode
through as the judged value.

All enum raw extraction goes through here: only a real enum
member (identity-checked against its class, raw read from
``_value_`` so a ``value`` property hook never runs) or an exact
``str``/``int`` yields a raw value.  Membership returns the
canonical candidate from the allowed table, never the input.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Optional

#: An allowed table longer than this is garbage, not a vocabulary.
MAX_ENUM_ALLOWED = 1000
#: An enum word longer than this is garbage.
MAX_ENUM_TEXT = 1024


def enum_raw_or_none(value: Any) -> Any:
    """Raw enum value, or None.

    Exact ``str``/``int`` pass as themselves (bool never does);
    a real enum member yields its stored ``_value_`` when that
    is exact ``str``/``int``.  Anything else -- fake ``.value``
    objects, subclasses, tampered non-member instances -- None.
    """
    if type(value) in (str, int):
        return value
    if isinstance(value, Enum):
        cls = type(value)
        try:
            members = list(cls)
        except Exception:
            return None
        if len(members) > MAX_ENUM_ALLOWED:
            return None
        if not any(value is member for member in members):
            return None
        raw = object.__getattribute__(value, "_value_")
        if type(raw) in (str, int):
            return raw
        # StrEnum/IntEnum store plain values; a str/int subclass
        # raw is canonicalised to the exact type, never ridden.
        if isinstance(raw, str) and len(raw) <= MAX_ENUM_TEXT:
            return str.__str__(raw)
        if isinstance(raw, int) and not isinstance(raw, bool):
            return int(raw)
    return None


def canonical_enum_or_none(value: Any, allowed: Any,
                           *, strip: bool = False) -> Optional[str]:
    """Canonical allowed word for ``value``, or None.

    The allowed table must be an exact bounded list/tuple/set/
    frozenset of exact strings; the returned word is the table's
    own candidate, so evil-eq candidates or subclass inputs can
    never ride through as a non-canonical value.
    """
    raw = enum_raw_or_none(value)
    if type(raw) is not str or len(raw) > MAX_ENUM_TEXT:
        return None
    if type(allowed) not in (list, tuple, set, frozenset) \
            or len(allowed) > MAX_ENUM_ALLOWED:
        return None
    text = raw.strip() if strip else raw
    for candidate in allowed:
        if type(candidate) is str and candidate == text:
            return candidate
    return None


def canonical_enum_folded_or_none(value: Any, allowed: Any,
                                  *, upper: bool = False
                                  ) -> Optional[str]:
    """Canonical allowed word, case/whitespace-insensitive.

    Folding runs on the exact raw text only; subclass hooks
    never run.  Returns the table candidate verbatim.
    """
    raw = enum_raw_or_none(value)
    if type(raw) is not str or len(raw) > MAX_ENUM_TEXT:
        return None
    if type(allowed) not in (list, tuple, set, frozenset) \
            or len(allowed) > MAX_ENUM_ALLOWED:
        return None
    folded = raw.strip().upper() if upper else raw.strip().lower()
    for candidate in allowed:
        if type(candidate) is not str:
            continue
        cand = candidate.upper() if upper else candidate.lower()
        if cand == folded:
            return candidate
    return None
