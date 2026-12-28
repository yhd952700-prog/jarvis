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
    "convergence_threshold_or_default", "critique_fields_judged",
    "critique_text_list_or_none", "critique_text_or_none",
    "feedback_fields_judged", "feedback_id_or_none",
    "feedback_row_or_none", "feedback_uuid_or_none",
    "score_or_none", "target_score_or_default",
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
    # Range-check ints before float(): 10**400 crashed the sole
    # authority with OverflowError (score-check-b).
    if type(value) is int and not 0 <= value <= 1:
        return False
    score = float(value)
    if score != score or score in (float("inf"), float("-inf")) \
            or not 0.0 <= score <= 1.0:
        return False
    return score + 0.0  # -0.0 normalizes to positive zero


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


# --- Reflection critique face (score-check-b 20261228) -------------
# Critique scores were unjudged beside the feedback face: overall
# 999 passed/converged, NaN became final_score, string/evil-float
# scores crashed formatting, duplicate dimensions coexisted, and
# secret text rode summary/feedback.  Same authority, same [0, 1]
# judgement; secret shape delegates to session_value.

MAX_CRITIQUE_TEXT = 4096
MAX_CRITIQUE_ITEMS = 256
MAX_CRITIQUE_SCORES = 64


def critique_text_or_none(value: Any, allow_empty: bool = True):
    """Exact bounded critique text, else None.

    Newlines/tabs stay (feedback prose); other controls, bidi
    controls, surrogates, private-use/unassigned/noncharacter
    glyphs, a leading combining mark, and secret-shaped text
    refuse.  Chinese/cafe text stays.
    """
    import unicodedata

    if type(value) is not str or len(value) > MAX_CRITIQUE_TEXT:
        return None
    if not value:
        return value if allow_empty else None
    if unicodedata.combining(value[0]):
        return None
    for ch in value:
        code = ord(ch)
        if ch in "\n\t":
            continue
        if code < 32 or 0x7F <= code <= 0x9F \
                or 0xD800 <= code <= 0xDFFF \
                or code in (0x200E, 0x200F, 0x202A, 0x202B, 0x202C,
                            0x202D, 0x202E, 0x2066, 0x2067, 0x2068,
                            0x2069, 0xFEFF):
            return None
        if unicodedata.category(ch) in ("Co", "Cn", "Cs"):
            return None
    from src.common.session_value import secret_shaped_text

    if secret_shaped_text(value):
        return None
    return value


def critique_text_list_or_none(value: Any):
    """Exact bounded list/tuple of non-empty critique text."""
    if type(value) not in (list, tuple) \
            or len(value) > MAX_CRITIQUE_ITEMS:
        return None
    judged = []
    for item in value:
        text = critique_text_or_none(item, allow_empty=False)
        if text is None:
            return None
        judged.append(text)
    return judged


def critique_fields_judged(overall_score: Any, scores: Any,
                           summary: Any, strengths: Any,
                           weaknesses: Any, suggestions: Any,
                           dimension_values: Any):
    """Judged critique fields dict, or None on any garbage.

    ``scores`` is a sequence of (dimension_value, score, feedback)
    triples already extracted by the consumer; dimension values
    must be known and unique (duplicates were two verdicts for
    one dimension).  Overall must itself be a judged [0, 1]
    score: 999/NaN/bool/string never pass or converge.
    """
    overall = score_or_none(overall_score, allow_none=False)
    if overall is False:
        return None
    if type(scores) not in (list, tuple) \
            or len(scores) > MAX_CRITIQUE_SCORES:
        return None
    if type(dimension_values) not in (set, frozenset, tuple, list):
        return None
    known = set()
    for dim in dimension_values:
        if type(dim) is not str:
            return None
        known.add(dim)
    judged_scores = []
    seen = set()
    for entry in scores:
        if type(entry) not in (list, tuple) or len(entry) != 3:
            return None
        dim, raw_score, feedback = entry
        if type(dim) is not str or dim not in known or dim in seen:
            return None
        seen.add(dim)
        score = score_or_none(raw_score, allow_none=False)
        text = critique_text_or_none(feedback)
        if score is False or text is None:
            return None
        judged_scores.append((dim, score, text))
    judged_summary = critique_text_or_none(summary)
    judged_lists = [critique_text_list_or_none(v) for v in
                    (strengths, weaknesses, suggestions)]
    if judged_summary is None or any(v is None for v in judged_lists):
        return None
    return {"overall_score": overall, "scores": judged_scores,
            "summary": judged_summary, "strengths": judged_lists[0],
            "weaknesses": judged_lists[1],
            "suggestions": judged_lists[2]}


def target_score_or_default(value: Any, default: float = 0.8) -> float:
    """Judged [0, 1] target; garbage reads the default, never a
    NaN/inf/string target that never/always converges or crashes."""
    judged = score_or_none(value, allow_none=False)
    return default if judged is False else judged


def convergence_threshold_or_default(value: Any,
                                     default: float = 0.05) -> float:
    """Judged [0, 1] threshold; garbage reads the default."""
    judged = score_or_none(value, allow_none=False)
    return default if judged is False else judged
