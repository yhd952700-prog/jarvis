"""Human-decision wait shape judgement sole authority.

Human-check 20261227: a2b human waits let a viewer with
``is_root="false"`` (truthy string) bypass the person gate and
read another person's question/context, spread tampered stock
rows verbatim (secret keys riding), crashed status/list on
non-dict rows, stringified container task/question/context/
person/owner/bot into the approval and state, and accepted
unbounded question/context. This module judges those shapes
fail-closed; stock bad rows are skipped on read, never rewritten
or deleted here.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "clean_wait_record", "judged_context", "judged_id",
    "judged_optional_id", "judged_question", "viewer_is_root",
    "viewer_principal",
]

MAX_ID = 256
MAX_QUESTION = 4000
MAX_CONTEXT = 20000


def _bad(value: Any, limit: int, *, multiline: bool = False) -> bool:
    if type(value) is not str or len(value) > limit:
        return True
    return any(
        (ord(c) < 32 and not (multiline and c in "\n\t"))
        or 0x7F <= ord(c) <= 0x9F or 0xD800 <= ord(c) <= 0xDFFF
        for c in value)


def judged_id(value: Any) -> Optional[str]:
    """Exact bounded single-line non-blank id, else None."""
    if _bad(value, MAX_ID) or not value.strip():
        return None
    return value.strip()


def judged_optional_id(value: Any) -> Optional[str]:
    """None/blank reads empty; exact bounded id; garbage None."""
    if value is None:
        return ""
    if _bad(value, MAX_ID):
        return None
    return value.strip()


def judged_question(value: Any) -> Optional[str]:
    if _bad(value, MAX_QUESTION, multiline=True) or not value.strip():
        return None
    return value.strip()


def judged_context(value: Any) -> Optional[str]:
    if value is None:
        return ""
    if _bad(value, MAX_CONTEXT, multiline=True):
        return None
    return value


def viewer_is_root(viewer: Any) -> bool:
    """Only a real True is root; "false"/1/containers are not."""
    return getattr(viewer, "is_root", None) is True


def viewer_principal(viewer: Any) -> str:
    principal = judged_optional_id(getattr(viewer, "principal", None))
    return principal or ""


def clean_wait_record(record: Any, task_id: str) -> Optional[dict]:
    """Whitelist a stock wait row; garbage reads missing.

    The row must belong to ``task_id`` and carry a judged
    question/person; extra keys (secret shapes included) never
    ride out. Approval/run ids and timestamps are kept only
    when exact bounded text.
    """
    if type(record) is not dict:
        return None
    if judged_id(record.get("task_id")) != task_id:
        return None
    question = judged_question(record.get("question"))
    context = judged_context(record.get("context", ""))
    person = judged_optional_id(record.get("person", ""))
    if question is None or context is None or person is None:
        return None
    clean = {"task_id": task_id, "question": question,
             "context": context, "person": person}
    for key in ("approval_id", "run_id", "created_at"):
        value = judged_optional_id(record.get(key, ""))
        if value:
            clean[key] = value
    clean["status"] = "等你确认"
    return clean
