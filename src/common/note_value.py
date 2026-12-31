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
    if not type(value) is str or type(max_chars) is not int:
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
    if type(capture_mode) is not str or capture_mode not in CAPTURE_MODES:
        return None
    if not type(participants_consented) is bool:
        return None
    for face in (storage, transcription, summary):
        if type(face) is not str or face not in CAPTURE_FACES:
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


# --- obsidian-skills audit 20261229 (queue 142): vault
# file-format write admission ---
# obsidianmd/obsidian-skills (MIT, Copyright (c) 2026 Steph
# Ango; design learned, no skill text copied) teaches agents
# Obsidian open formats: Markdown wikilinks/embeds/callouts/
# properties, .base views/filters/formulas, .canvas JSON
# nodes/edges. The proprietary Obsidian app and the
# UNLICENSED obsidian-headless package (paid Sync/Publish)
# are not taken. Jarvis sole authority here, stricter than
# instructions-only skills: a vault write is admitted only
# inside a named Space-bound vault, with link targets
# resolved, frontmatter properties preserved, canvas/bases
# structure checked, destructive ops owner-approved with a
# backup point, and external extracted content treated as
# data, never instructions. Garbage reads None, never
# writes. (vault_value.py is the secret-vault authority,
# a different face; no dual-write.)
VAULT_FORMATS = ("obsidian_markdown", "obsidian_bases",
                 "json_canvas")
VAULT_WRITE_OPS = ("create", "edit", "rename", "move",
                   "delete", "bulk_edit")
VAULT_DESTRUCTIVE_OPS = ("rename", "move", "delete",
                         "bulk_edit")
VAULT_BACKUP_OPS = ("delete", "bulk_edit")
VAULT_LINK_STATES = ("resolved", "dangling", "unchecked")
VAULT_SOURCE_KINDS = ("owner", "agent", "web_extract",
                      "template_render")


def judged_vault_file_write(
        space_bound: Any, format_kind: Any,
        link_integrity: Any, properties_preserved: Any,
        structure_checked: Any, op: Any,
        owner_approved: Any, backup_point: Any,
        source_kind: Any,
        external_as_data: Any) -> Optional[str]:
    if type(format_kind) is not str \
            or format_kind not in VAULT_FORMATS:
        return None
    if type(op) is not str or op not in VAULT_WRITE_OPS:
        return None
    if type(link_integrity) is not str \
            or link_integrity not in VAULT_LINK_STATES:
        return None
    if type(source_kind) is not str \
            or source_kind not in VAULT_SOURCE_KINDS:
        return None
    for flag in (space_bound, properties_preserved,
                 structure_checked, owner_approved,
                 backup_point, external_as_data):
        if not type(flag) is bool:
            return None
    if not space_bound:
        return "refuse_space_unbound"
    if link_integrity == "dangling":
        return "refuse_dangling_link"
    if link_integrity == "unchecked":
        return "refuse_links_unchecked"
    if not properties_preserved:
        return "refuse_property_loss"
    if not structure_checked:
        return "refuse_structure_unchecked"
    if source_kind in ("web_extract", "template_render") \
            and not external_as_data:
        return "refuse_external_content_as_instructions"
    if op in VAULT_DESTRUCTIVE_OPS and not owner_approved:
        return "refuse_destructive_needs_approval"
    if op in VAULT_BACKUP_OPS and not backup_point:
        return "refuse_no_backup_point"
    return "write_vault_file"


def vault_file_may_write(*args: Any, **kwargs: Any) -> bool:
    return judged_vault_file_write(
        *args, **kwargs) == "write_vault_file"
