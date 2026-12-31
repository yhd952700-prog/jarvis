"""Evaluation-feedback shape judgement sole authority.

Feedback-check 20261227: the evaluation kernel's feedback loop
stored container goal/task/correlation ids verbatim, embedded
expected/actual values (secret dicts included) into feedback
messages, counted bool as a numeric pass, ran evil __eq__/str
hooks, returned the whole history for limit=0, filtered on
unapplied_only="false", handed out live entries callers could
poison, crashed stats/apply on tampered rows, accepted garbage
FeedbackEntry fields, and grew feedback/replan history without
bound. This module judges those shapes fail-closed; stock bad
rows are skipped on read, never rewritten or deleted here.
"""
from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Optional
from src.common.policy_value import int_in_range_or_none

__all__ = [
    "entry_fields_judged", "entry_row_or_none", "exact_id_or_none",
    "history_limit_or_none", "replan_fields_judged",
    "replan_row_or_none", "safe_value_summary",
]

MAX_ID_CHARS = 500
MAX_MESSAGE_CHARS = 4000
MAX_ACTIONS = 20
MAX_PRIORITY = 100
REPLAN_STATUSES = ("pending", "approved", "rejected", "executed")


def _exact_text(value: Any, limit: int, *, allow_empty: bool) -> Any:
    if type(value) is not str or len(value) > limit:
        return False
    if allow_empty is not True and not value:
        return False
    if any(ord(ch) < 32 and ch not in "\n\t"
           or 0x7F <= ord(ch) <= 0x9F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return False
    return value


def exact_id_or_none(value: Any) -> Optional[str]:
    """Lookup id: exact bounded single-line text, else None."""
    judged = _exact_text(value, MAX_ID_CHARS, allow_empty=False)
    if judged is False or "\n" in judged or "\t" in judged:
        return None
    return judged


def history_limit_or_none(value: Any) -> Optional[int]:
    """History limit: exact int in [0, 10000], else None (empty)."""
    return int_in_range_or_none(value, 0, 10000)


def safe_value_summary(value: Any) -> str:
    """Bounded summary for messages: scalars only, else type name.

    Containers and objects never repr into feedback text, so a
    secret dict expected/actual cannot ride into history/logs.
    """
    if value is None or type(value) is bool:
        return repr(value)
    if type(value) is int:
        return repr(value) if abs(value) < 10 ** 18 else "int"
    if type(value) is float:
        return repr(value) if math.isfinite(value) else "float"
    if type(value) is str:
        text = value[:80]
        return repr(text + "..." if len(value) > 80 else text)
    return type(value).__name__


def _actions_or_none(value: Any) -> Optional[list]:
    if type(value) not in (list, tuple) or len(value) > MAX_ACTIONS:
        return None
    actions = []
    for item in value:
        judged = _exact_text(item, MAX_MESSAGE_CHARS,
                             allow_empty=False)
        if judged is False:
            return None
        actions.append(judged)
    return actions


def _stamp_or_false(value: Any, *, allow_none: bool) -> Any:
    if value is None:
        return None if allow_none is True else False
    return value if type(value) is datetime else False


def entry_fields_judged(values: dict, feedback_type_cls: type
                        ) -> Optional[dict]:
    """Judged FeedbackEntry fields, or None on any garbage."""
    out = {}
    for name in ("id", "evaluation_id", "goal_id"):
        judged = _exact_text(values.get(name), MAX_ID_CHARS,
                             allow_empty=True)
        if judged is False or "\n" in judged:
            return None
        out[name] = judged
    task_id = values.get("task_id")
    if task_id is not None:
        task_id = exact_id_or_none(task_id)
        if task_id is None:
            return None
    out["task_id"] = task_id
    ftype = values.get("feedback_type")
    if type(ftype) is str:
        try:
            ftype = feedback_type_cls(ftype)
        except ValueError:
            return None
    if type(ftype) is not feedback_type_cls:
        return None
    out["feedback_type"] = ftype
    message = _exact_text(values.get("message"), MAX_MESSAGE_CHARS,
                          allow_empty=True)
    if message is False:
        return None
    out["message"] = message
    actions = _actions_or_none(values.get("suggested_actions"))
    if actions is None:
        return None
    out["suggested_actions"] = actions
    priority = values.get("priority")
    if type(priority) is not int \
            or not 0 <= priority <= MAX_PRIORITY:
        return None
    out["priority"] = priority
    if type(values.get("applied")) is not bool:
        return None
    out["applied"] = values["applied"]
    applied_at = _stamp_or_false(values.get("applied_at"),
                                 allow_none=True)
    created_at = _stamp_or_false(values.get("created_at"),
                                 allow_none=False)
    if applied_at is False or created_at is False:
        return None
    out["applied_at"] = applied_at
    out["created_at"] = created_at
    return out


def replan_fields_judged(values: dict) -> Optional[dict]:
    """Judged ReplanRequest fields, or None on any garbage."""
    if type(values) is not dict:
        return None
    out = {}
    for name in ("id", "evaluation_id", "goal_id"):
        judged = _exact_text(values.get(name), MAX_ID_CHARS,
                             allow_empty=True)
        if judged is False or "\n" in judged:
            return None
        out[name] = judged
    reason = _exact_text(values.get("reason"), MAX_MESSAGE_CHARS,
                         allow_empty=True)
    if reason is False:
        return None
    out["reason"] = reason
    for name in ("failed_criteria", "suggested_changes"):
        items = _actions_or_none(values.get(name))
        if items is None:
            return None
        out[name] = items
    priority = values.get("priority")
    if type(priority) is not int \
            or not 0 <= priority <= MAX_PRIORITY:
        return None
    out["priority"] = priority
    if values.get("status") not in REPLAN_STATUSES \
            or type(values.get("status")) is not str:
        return None
    out["status"] = values["status"]
    created_at = _stamp_or_false(values.get("created_at"),
                                 allow_none=False)
    executed_at = _stamp_or_false(values.get("executed_at"),
                                  allow_none=True)
    if created_at is False or executed_at is False:
        return None
    out["created_at"] = created_at
    out["executed_at"] = executed_at
    return out


_ENTRY_FIELDS = ("id", "evaluation_id", "goal_id", "task_id",
                 "feedback_type", "message", "suggested_actions",
                 "priority", "applied", "applied_at", "created_at")
_REPLAN_FIELDS = ("id", "evaluation_id", "goal_id", "reason",
                  "failed_criteria", "suggested_changes", "priority",
                  "status", "created_at", "executed_at")


def _row_values(row: Any, cls: type, fields: tuple
                ) -> Optional[dict]:
    if type(row) is not cls:
        return None
    try:
        stored = vars(row)
    except Exception:  # noqa: BLE001 - fail-closed
        return None
    if type(stored) is not dict:
        return None
    values = {}
    for name in fields:
        if name not in stored:
            return None
        values[name] = stored[name]
    return values


def entry_row_or_none(row: Any, cls: type,
                      feedback_type_cls: type) -> Optional[dict]:
    """Judged fields off a stored entry; tampered rows read None."""
    values = _row_values(row, cls, _ENTRY_FIELDS)
    if values is None:
        return None
    return entry_fields_judged(values, feedback_type_cls)


def replan_row_or_none(row: Any, cls: type) -> Optional[dict]:
    """Judged fields off a stored replan; tampered rows read None."""
    values = _row_values(row, cls, _REPLAN_FIELDS)
    if values is None:
        return None
    return replan_fields_judged(values)
