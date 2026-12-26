"""Persisted-memo judgement (memo check 2026-12-26).

Single authority for the finance-ledger memo, the only
persisted ``memo`` field in the backend.  The old write
face silently truncated to 200 chars and str()-ified
non-strings (``True`` landed as ``"True"``, a list as its
repr), altering the financial record; control characters
including newlines landed verbatim and the Beancount
export only swapped quotes, so a memo newline injected
fake export lines.  Invalid (non-string other than the
legacy empty ``None``, over 200 chars after trimming, or
containing control characters) reads None so the write
is refused and retryable -- never silently truncated.
Valid memos are trimmed; whitespace-only and ``None``
read ``""`` (the existing empty-memo口径).
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

#: Same cap the old truncation applied, now a refusal bound.
MAX_MEMO_CHARS = 200


def memo_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line memo within cap, or None when invalid."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    if len(trimmed) > MAX_MEMO_CHARS:
        return None
    if any(unicodedata.category(ch) == "Cc" for ch in trimmed):
        return None
    return trimmed


def memo_for_export(value: Any) -> str:
    """One-line export form of a stored (possibly legacy) memo.

    Legacy rows may hold non-strings or control characters
    written before this authority; export must neither crash
    nor let a memo inject extra Beancount lines.  Control
    characters become spaces and quotes keep the existing
    single-quote substitution.
    """
    text = value if isinstance(value, str) else ""
    cleaned = "".join(
        " " if unicodedata.category(ch) == "Cc" else ch
        for ch in text)
    return cleaned.replace('"', "'").strip()
