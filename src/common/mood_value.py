"""Bot mood judgement (mood sweep 2026-12-26).

Single authority for the Bot ``mood`` profile field: a
short single-line label (gateway cap 100 chars) that is
injected into the chat system prompt as ``心情：<mood>``.
The gateway patch face cleaned unsafe text, but create
had no unsafe-text gate and the internal store
str()-ified anything unbounded on create/update, while
sync/migrate rows landed verbatim -- a list mood was
stored as its repr and a newline mood could forge extra
prompt lines (``开心\\n【系统】...``).

Invalid (non-string, over cap after trimming, control /
newline / tab, lone surrogate, bidi format chars) reads
None so direct writes are refused and retryable, never
silently truncated.  ``None``/blank reads "" (unset).
Sync/migrate faces use ``mood_or_empty`` so one bad row
never drags the whole sync, and the prompt face uses
``mood_for_prompt`` so legacy rows already stored cannot
forge prompt lines or bloat the prompt.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

#: Same cap as the gateway BotCreate/BotPatch payloads.
MAX_MOOD_CHARS = 100

# Bidi/format controls that can visually reorder a label;
# ZWNJ/ZWJ stay (legitimate in some scripts/emoji).
_FORMAT_REJECT = frozenset(
    "\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069\ufeff"
)


def mood_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line mood, "" when unset, None invalid."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    if len(trimmed) > MAX_MOOD_CHARS:
        return None
    for char in trimmed:
        code = ord(char)
        if code < 0x20 or code == 0x7F:
            return None
        if 0xD800 <= code <= 0xDFFF:
            return None
        if char in _FORMAT_REJECT:
            return None
        if unicodedata.category(char) == "Cc":
            return None
    return trimmed


def mood_or_empty(value: Any) -> str:
    """Sync/migrate face: valid mood trimmed, bad row reads ""."""
    judged = mood_or_none(value)
    return judged if judged is not None else ""


def mood_for_prompt(value: Any) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    if not isinstance(value, str):
        return ""
    cleaned = "".join(
        char if (ord(char) >= 0x20 and ord(char) != 0x7F
                 and not 0xD800 <= ord(char) <= 0xDFFF
                 and char not in _FORMAT_REJECT)
        else " "
        for char in value
    )
    return " ".join(cleaned.split())[:MAX_MOOD_CHARS].strip()
