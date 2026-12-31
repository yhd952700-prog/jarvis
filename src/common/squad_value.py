"""Squad task shape judgement (squad-check 2026-12-27).

Single authority for squad task/subtask/event shapes in
``src/team/store.py`` (member faces are ``member_value``).
Before this, container titles/owners/kinds/details crashed sqlite
binding (ProgrammingError, not a clean refusal), huge titles were
stored unbounded, bogus task/subtask statuses and progress
(``9999``/``"50"``/NaN) were stored or crashed, orphan
subtasks/events for nonexistent tasks were created, garbage
ids/limits crashed reads, and legacy garbage rows (unknown
status, blob title, inf/text epochs) rode back raw into gateway
JSON.  Text/owner/epoch judgement delegates to ``member_value``;
garbage writes are refused without echo, garbage reads are a
clean miss, legacy garbage rows are skipped or cleaned
fail-closed (never rewritten).
"""
from __future__ import annotations

import unicodedata
from typing import Any, Dict, Optional

from .member_value import (
    MEMBER_KIND_MAX,
    member_epoch,
    member_id_or_none,
    member_owner_or_none,
    member_text_or_none,
)
from src.common.policy_value import int_in_range_or_none

SQUAD_TITLE_MAX = 1000
SQUAD_DETAIL_MAX = 4000
SQUAD_MESSAGE_MAX = 2000
SQUAD_LIMIT_MAX = 200

#: Task statuses written by gateway/team + integrations/test_field.
SQUAD_TASK_STATUSES = (
    "running",
    "done",
    "failed",
    "partial",
    "waiting_decision",
    "waiting_capability",
)

#: Subtask statuses: queued -> running -> done; needs_decision when
#: Hughes must rule; approved_waiting when approved but the
#: capability is not wired yet; failed.
SQUAD_SUBTASK_STATUSES = (
    "queued",
    "running",
    "done",
    "needs_decision",
    "approved_waiting",
    "failed",
)


def squad_id_or_none(value: Any) -> Optional[str]:
    return member_id_or_none(value)


def squad_owner_or_none(value: Any) -> Optional[str]:
    return member_owner_or_none(value)


def squad_title_or_none(value: Any) -> Optional[str]:
    return member_text_or_none(value, SQUAD_TITLE_MAX)


def squad_kind_or_none(value: Any) -> Optional[str]:
    return member_text_or_none(value, MEMBER_KIND_MAX)


def squad_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Bounded detail/message text (newlines/tabs allowed)."""
    if type(cap) is not int or not isinstance(value, str):
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if len(text) > cap:
        return None
    for ch in text:
        if ch in "\n\t":
            continue
        if unicodedata.category(ch).startswith("C"):
            return None
    return text


def squad_optional_id(value: Any) -> Optional[str]:
    """Optional approval/run id: unset reads None, garbage reads
    the empty-string sentinel (callers refuse it on write)."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return member_id_or_none(value) or ""


def squad_status_or_none(value: Any, statuses) -> Optional[str]:
    if isinstance(value, str) and value in statuses:
        return value
    return None


def squad_progress_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 0, 100)


def squad_limit(value: Any, fallback: int = 20) -> int:
    if type(value) is not int:
        return fallback
    return max(1, min(SQUAD_LIMIT_MAX, value))


def squad_task_row_out(row: Any) -> Optional[Dict[str, Any]]:
    if not type(row) is dict:
        return None
    task_id = squad_id_or_none(row.get("task_id"))
    title = squad_title_or_none(row.get("title"))
    status = squad_status_or_none(row.get("status"), SQUAD_TASK_STATUSES)
    created_by = squad_owner_or_none(row.get("created_by"))
    if task_id is None or title is None or status is None \
            or created_by is None:
        return None
    return {
        "task_id": task_id, "title": title, "status": status,
        "created_by": created_by,
        "created_at": member_epoch(row.get("created_at")),
        "updated_at": member_epoch(row.get("updated_at")),
    }


def squad_subtask_row_out(row: Any) -> Optional[Dict[str, Any]]:
    if not type(row) is dict:
        return None
    subtask_id = squad_id_or_none(row.get("subtask_id"))
    task_id = squad_id_or_none(row.get("task_id"))
    kind = squad_kind_or_none(row.get("kind"))
    title = squad_title_or_none(row.get("title"))
    status = squad_status_or_none(
        row.get("status"), SQUAD_SUBTASK_STATUSES)
    if subtask_id is None or task_id is None or kind is None \
            or title is None or status is None:
        return None
    progress = squad_progress_or_none(row.get("progress"))
    detail = squad_text_or_none(row.get("detail"), SQUAD_DETAIL_MAX)
    approval_id = squad_optional_id(row.get("approval_id"))
    run_id = squad_optional_id(row.get("run_id"))
    return {
        "subtask_id": subtask_id, "task_id": task_id, "kind": kind,
        "title": title, "status": status,
        "progress": progress if progress is not None else 0,
        "detail": detail if detail is not None else "",
        "approval_id": approval_id or None,
        "run_id": run_id or None,
        "created_at": member_epoch(row.get("created_at")),
        "updated_at": member_epoch(row.get("updated_at")),
    }


def squad_event_row_out(row: Any) -> Optional[Dict[str, Any]]:
    if not type(row) is dict:
        return None
    event_id = squad_id_or_none(row.get("event_id"))
    task_id = squad_id_or_none(row.get("task_id"))
    kind = squad_kind_or_none(row.get("kind"))
    message = squad_text_or_none(row.get("message"), SQUAD_MESSAGE_MAX)
    if event_id is None or task_id is None or kind is None \
            or message is None:
        return None
    return {
        "event_id": event_id, "task_id": task_id, "kind": kind,
        "message": message,
        "created_at": member_epoch(row.get("created_at")),
    }
