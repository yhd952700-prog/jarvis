"""Feedback score shape judgement sole authority (score-check 20261227).

Feedback model/service/repository previously stored any score
verbatim (NaN/inf/999/string/bool/container secret dicts),
accepted container ids and unbounded text, crashed on
unhashable ids and tampered store rows, echoed tampered rows,
silently overwrote duplicate repository ids, and handed out
live references callers could mutate to poison the store.
Dataset conversion (data_value) already judged its face; this
module judges the feedback face fail-closed, delegating text /
label / score / stamp limits to data_value so there is one
limit set, never a second copy. Stock bad rows are skipped on
read, never rewritten or deleted here.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.data_value import dataset_id_or_none, feedback_fields_or_none

__all__ = [
    "feedback_fields_judged", "feedback_id_or_none",
    "feedback_row_or_none", "feedback_uuid_or_none",
    "score_or_none",
]

MAX_ID_CHARS = 500
_FIELDS = ("feedback_id", "task_id", "workflow_id", "agent_id",
           "input_context", "ai_output", "human_label", "score",
           "created_at")


def _exact_text_or_none(value: Any, limit: int) -> Any:
    """None stays None; exact bounded single-line str, else False."""
    if value is None:
        return None
    if type(value) is not str or not value or len(value) > limit:
        return False
    if any(ord(ch) < 32 or 0x7F <= ord(ch) <= 0x9F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return False
    return value


def feedback_id_or_none(value: Any) -> Optional[str]:
    """Lookup id: exact bounded single-line text, else None."""
    judged = _exact_text_or_none(value, MAX_ID_CHARS)
    return judged if judged else None


def feedback_uuid_or_none(value: Any) -> Optional[str]:
    """Repository id: canonical non-zero UUID text (data_value)."""
    if type(value) is not str:
        return None
    return dataset_id_or_none(value)


def score_or_none(value: Any, allow_none: bool = True) -> Any:
    """Score in [0, 1] as float; None only when allowed.

    Returns False on garbage so a judged None stays distinct.
    Exact int/float only: bool/string/container/NaN/inf refuse.
    """
    if value is None:
        return None if allow_none else False
    if type(value) not in (int, float):
        return False
    score = float(value)
    if score != score or score in (float("inf"), float("-inf")) \
            or not 0.0 <= score <= 1.0:
        return False
    return score


def feedback_fields_judged(feedback_id: Any, task_id: Any,
                           workflow_id: Any, agent_id: Any,
                           input_context: Any, ai_output: Any,
                           human_label: Any, score: Any,
                           created_at: Any) -> Optional[dict]:
    """Judged feedback fields dict, or None on any garbage field."""
    fid = feedback_id_or_none(feedback_id)
    if fid is None:
        return None
    ids = {}
    for name, value in (("task_id", task_id),
                        ("workflow_id", workflow_id),
                        ("agent_id", agent_id)):
        judged = _exact_text_or_none(value, MAX_ID_CHARS)
        if judged is False:
            return None
        ids[name] = judged
    # Exact types before delegating: str/float subclasses with
    # hooks never reach data_value's isinstance checks.
    for value in (input_context, ai_output, human_label,
                  created_at):
        if value is not None and type(value) is not str:
            return None
    judged_score = score_or_none(score)
    if judged_score is False:
        return None
    converted = feedback_fields_or_none({
        "input_context": input_context, "ai_output": ai_output,
        "human_label": human_label, "score": judged_score,
        "created_at": created_at})
    if converted is None:
        return None
    return {
        "feedback_id": fid, **ids,
        "input_context": input_context, "ai_output": ai_output,
        "human_label": human_label, "score": judged_score,
        "created_at": converted["created_at"],
    }


def feedback_row_or_none(row: Any, cls: type) -> Optional[dict]:
    """Judged fields off a stored row; exact class, fields present.

    A deleted field is tampering, not None; evil properties and
    subclass rows refuse. Extra attributes never ride along:
    callers rebuild a clean copy from the judged dict.
    """
    if type(row) is not cls:
        return None
    try:
        stored = vars(row)
    except Exception:  # noqa: BLE001 - fail-closed
        return None
    if type(stored) is not dict:
        return None
    values = {}
    for name in _FIELDS:
        if name not in stored:
            return None
        values[name] = stored[name]
    return feedback_fields_judged(
        values["feedback_id"], values["task_id"],
        values["workflow_id"], values["agent_id"],
        values["input_context"], values["ai_output"],
        values["human_label"], values["score"],
        values["created_at"])
