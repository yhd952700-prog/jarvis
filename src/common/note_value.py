"""Persisted-note judgement (note check 2026-12-26).

Single authority for note/notes fields that land in a
database.  Gateway payloads already cap most of them
(knowledge note 2000, meeting notes 5000, expense note
500), but the internal callers behind them had no cap
and no type check: a list note crashed sqlite binding
or was str()-ified into the row, and an unbounded note
bloated the persisted record.  The permission-centre
decision note had no cap on either face.  Invalid
(non-string, or over the face cap after trimming) reads
None so the write is refused and retryable -- never
silently truncated, which would alter the human record.
Valid notes are trimmed; whitespace-only reads "".
"""
from __future__ import annotations

from typing import Any, Optional

#: Same caps as the gateway payloads for each face.
MAX_DECISION_NOTE_CHARS = 1000
MAX_KNOWLEDGE_NOTE_CHARS = 2000
MAX_MEETING_NOTES_CHARS = 5000
MAX_EXPENSE_NOTE_CHARS = 500


def note_or_none(value: Any, max_chars: int) -> Optional[str]:
    """Trimmed note within ``max_chars``, or None when invalid."""
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    if len(trimmed) > max_chars:
        return None
    return trimmed
