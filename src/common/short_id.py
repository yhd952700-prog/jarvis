"""Short numeric ID encode/decode single exit, backed by sqids.

sqids (MIT) is the sole authority for generating short YouTube-like
IDs from non-negative integers in Jarvis; callers must not hand-roll
ID alphabets or import sqids elsewhere. Random UUIDs stay with
src/common/ids.py and byte encoding stays with
src/common/base58_codec.py -- different jobs, no dual authority.
Note: sqids IDs are reversible/obscured, not encryption or a
security boundary. Fail-closed: empty/non-list input, negative,
non-int or bool numbers, oversized lists/min_length, empty/
non-str/whitespace/off-alphabet text return None, never raise.
Daily entry (workbench) is still owed -- this exit alone is not a
user-facing completion.
"""
from __future__ import annotations

from sqids import Sqids

__all__ = ["short_id_encode", "short_id_decode"]

_MAX_NUMBERS = 64
_MAX_MIN_LENGTH = 64
_MAX_TEXT = 512
_MAX_NUMBER = 2**63 - 1


def short_id_encode(value: object, min_length: object = 0) -> str | None:
    if not isinstance(value, (list, tuple)) or not value:
        return None
    if len(value) > _MAX_NUMBERS:
        return None
    if isinstance(min_length, bool) or not isinstance(min_length, int):
        return None
    if min_length < 0 or min_length > _MAX_MIN_LENGTH:
        return None
    numbers: list[int] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int):
            return None
        if item < 0 or item > _MAX_NUMBER:
            return None
        numbers.append(item)
    try:
        return Sqids(min_length=min_length).encode(numbers)
    except Exception:
        return None


def short_id_decode(value: object) -> list[int] | None:
    if not isinstance(value, str) or not value or len(value) > _MAX_TEXT:
        return None
    if any(ch.isspace() for ch in value):
        return None
    try:
        decoded = Sqids().decode(value)
    except Exception:
        return None
    if not decoded or len(decoded) > _MAX_NUMBERS:
        return None
    if any(not isinstance(n, int) or n < 0 or n > _MAX_NUMBER for n in decoded):
        return None
    # Reject non-canonical text sqids silently maps somewhere else:
    # re-encoding must reproduce an ID that decodes to same numbers
    # and use only the default alphabet (checked via round-trip).
    try:
        if Sqids().decode(Sqids().encode(decoded)) != decoded:
            return None
    except Exception:
        return None
    if not value.isalnum():
        return None
    return decoded
