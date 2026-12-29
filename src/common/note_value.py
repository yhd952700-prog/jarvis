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


# --- Anarlog audit 20261229: meeting-capture admission ---
# Anarlog (MIT community layer, enterprise/ commercial not
# taken; design learned, no code copied) is a bot-free
# local-first meeting notetaker: device audio, local SQLite,
# transcription and summary providers chosen separately.
# Jarvis sole authority here: capture needs participant
# consent, a bot joining the call is never the private mode,
# and a session may only be called local-private when
# storage, transcription and summary are all local; any
# cloud face is named capture_cloud_disclosed. Garbage
# reads None and never captures.
CAPTURE_MODES = ("device_audio", "bot_join")
CAPTURE_FACES = ("local", "cloud", "byok_cloud")


def judged_meeting_capture(
        capture_mode: Any, participants_consented: Any,
        storage: Any, transcription: Any,
        summary: Any) -> Optional[str]:
    if capture_mode not in CAPTURE_MODES:
        return None
    if not isinstance(participants_consented, bool):
        return None
    for face in (storage, transcription, summary):
        if face not in CAPTURE_FACES:
            return None
    if not participants_consented:
        return "refuse_no_consent"
    if capture_mode == "bot_join":
        return "refuse_bot_join"
    if "local" != storage or "local" != transcription \
            or "local" != summary:
        return "capture_cloud_disclosed"
    return "capture_local_private"


def meeting_capture_may_start(*args: Any, **kwargs: Any) -> bool:
    return judged_meeting_capture(*args, **kwargs) in (
        "capture_local_private", "capture_cloud_disclosed")
