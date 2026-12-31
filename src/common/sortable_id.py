"""Time-sortable ID single exit, backed by python-ulid.

python-ulid (MIT) is the sole authority for ULIDs -- 26-char
lexicographically sortable identifiers embedding a millisecond
timestamp -- in Jarvis; callers must not hand-roll Crockford
base32 alphabets or import ulid elsewhere. Random UUIDs stay
with src/common/ids.py and short numeric IDs stay with
src/common/short_id.py -- different jobs, no dual authority.
Note: a ULID reveals its creation time; it is not encryption
or a security boundary. Fail-closed: bool/non-number/negative/
non-finite/overflow timestamps and non-str/wrong-length/
non-canonical (lowercase, off-alphabet, overflow) text return
None, never raise. Daily entry (workbench) is still owed --
this exit alone is not a user-facing completion.
"""
from __future__ import annotations

import math

from ulid import ULID

__all__ = ["new_sortable_id", "sortable_id_timestamp"]

_MAX_TIMESTAMP = 281474976710.655  # 2**48-1 milliseconds


def new_sortable_id(timestamp: object = None) -> str | None:
    if timestamp is None:
        try:
            return str(ULID())
        except Exception:
            return None
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
        return None
    value = float(timestamp)
    if not math.isfinite(value) or value < 0 or value > _MAX_TIMESTAMP:
        return None
    try:
        return str(ULID.from_timestamp(value))
    except Exception:
        return None


def sortable_id_timestamp(value: object) -> float | None:
    if not isinstance(value, str) or len(value) != 26:
        return None
    if value != value.upper() or any(ch.isspace() for ch in value):
        return None
    try:
        parsed = ULID.from_str(value)
    except Exception:
        return None
    if str(parsed) != value:
        return None
    return parsed.timestamp
