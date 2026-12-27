"""Space wall judgement (wall check 2026-12-26).

Single authority for what a task-wall / intro-wall item is:
the JSON payload shape inside ``space_records`` rows
(``space_task`` / ``space_intro``), judged on write and
cleaned on read.  The store row itself stays judged by
``record_value``; this module judges the wall item inside it.

Before this, the adapter judged nothing: one stored non-dict
JSON payload (``[1,2]``) crashed the whole Space view with
AttributeError; list titles/assignees were ``str()``-ified
into reprs on the wall, a list ``created_by`` landed raw,
newline titles and 100k intros landed unbounded, and stored
garbage fields (string timestamps, unknown status, foreign
``space_id``, extra keys) rode into the view and the ledger
sync verbatim.  Duplicate ``item_id`` rows showed as two
tasks while the ledger could only project one.

Write faces refuse (None): title one bounded single line,
status in the wall vocabulary, person bounded single line,
intro bounded text.  Read faces clean stored rows: non-dict
or id-less rows are not wall tasks, unknown keys drop,
``space_id`` is the row's own Space, bad fields read empty /
``todo`` / 0.0; rows are never rewritten.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, Optional

WALL_TITLE_MAX_CHARS = 500
WALL_PERSON_MAX_CHARS = 128
WALL_INTRO_MAX_CHARS = 2000
WALL_ITEM_ID_MAX_CHARS = 128
WALL_STATUSES = ("todo", "doing", "done")

_FORMAT_KEEP = frozenset("\u200c\u200d")


def _unsafe(char: str, *, body: bool) -> bool:
    code = ord(char)
    if 0xD800 <= code <= 0xDFFF:
        return True
    if body and char in "\n\t\r":
        return False
    category = unicodedata.category(char)
    if category == "Cc":
        return True
    return category == "Cf" and char not in _FORMAT_KEEP


def _single_line(value: Any, max_chars: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = str.__str__(value).strip()
    if len(text) > max_chars:
        return None
    if any(_unsafe(char, body=False) for char in text):
        return None
    return text


def wall_title_or_none(value: Any) -> Optional[str]:
    """Bounded single-line non-empty title, None invalid."""
    title = _single_line(value, WALL_TITLE_MAX_CHARS)
    return title or None


def wall_person_or_none(value: Any) -> Optional[str]:
    """Bounded single-line person; "" reads unassigned."""
    return _single_line(value, WALL_PERSON_MAX_CHARS)


def wall_status_or_none(value: Any) -> Optional[str]:
    """Wall status vocabulary, case/space normalised."""
    if not isinstance(value, str):
        return None
    status = str.__str__(value).strip().casefold()
    return status if status in WALL_STATUSES else None


def wall_intro_or_none(value: Any) -> Optional[str]:
    """Bounded intro text; "" reads no intro."""
    if not isinstance(value, str):
        return None
    intro = str.__str__(value).strip()
    if len(intro) > WALL_INTRO_MAX_CHARS:
        return None
    if any(_unsafe(char, body=True) for char in intro):
        return None
    return intro


def wall_intro_out(value: Any) -> str:
    """Stored intro -> bounded view text, never crash."""
    if not isinstance(value, str):
        return ""
    intro = "".join(char for char in str.__str__(value).strip()
                    if not _unsafe(char, body=True))
    return intro[:WALL_INTRO_MAX_CHARS]


def _epoch_or_zero(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else 0.0


def wall_task_out(item: Any, *, space_id: str,
                  record_id: str) -> Optional[Dict[str, Any]]:
    """Stored payload -> wall task shape; None is not a task."""
    if not isinstance(item, dict):
        return None
    item_id = _single_line(item.get("item_id"), WALL_ITEM_ID_MAX_CHARS)
    if not item_id or any(char.isspace() for char in item_id):
        return None
    title = _single_line(item.get("title"), WALL_TITLE_MAX_CHARS)
    if title is None and isinstance(item.get("title"), str):
        # Stored over-long / multiline title: keep a bounded
        # single-line reading instead of dropping the task.
        raw = " ".join(item["title"].split())
        title = "".join(char for char in raw
                        if not _unsafe(char, body=False))
        title = title[:WALL_TITLE_MAX_CHARS]
    return {
        "item_id": item_id,
        "space_id": space_id,
        "title": title or "",
        "status": wall_status_or_none(item.get("status")) or "todo",
        "assignee": wall_person_or_none(item.get("assignee")) or "",
        "created_by": wall_person_or_none(item.get("created_by")) or "",
        "created_at": _epoch_or_zero(item.get("created_at")),
        "updated_at": _epoch_or_zero(item.get("updated_at")),
        "_record_id": record_id,
    }
