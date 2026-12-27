"""Dataset shape judgement sole authority (data-check/dataset-check 20261227).

DatasetSample / DatasetService / DatasetBuilder previously
stored container fields verbatim (secret dicts included),
accepted NaN/bool/string quality scores and unbounded text,
crashed on non-UUID ids, silently overwrote duplicate ids,
iterated bare-string feedback character by character and
crashed on tampered sample tables. This module judges every
dataset shape fail-closed; callers raise neutral ValueError
without echoing garbage. Stock bad rows are skipped on read,
never rewritten or deleted here.
"""
from __future__ import annotations

import math
from datetime import date, datetime
from collections.abc import Mapping
from typing import Any, Optional
from uuid import UUID

__all__ = [
    "MAX_DATASET_BATCH", "MAX_DATASET_TEXT",
    "dataset_batch_or_none", "dataset_fields_or_none",
    "dataset_id_or_none", "feedback_fields_or_none",
    "sample_batch_or_none", "sample_fields_or_none",
]

MAX_DATASET_TEXT = 20000
MAX_DATASET_LABEL = 200
MAX_DATASET_STAMP = 64
MAX_DATASET_BATCH = 10000

_MISSING = object()


def dataset_id_or_none(value: Any) -> Optional[str]:
    """Sample id: UUID instance or canonical UUID text, else None."""
    if isinstance(value, UUID):
        return None if value.int == 0 else str(value)
    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        parsed = UUID(value.strip())
    except (ValueError, AttributeError, TypeError):
        return None
    return None if parsed.int == 0 else str(parsed)


def _text_or_none(value: Any, limit: int,
                  single_line: bool = False) -> Any:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > limit:
        return _MISSING
    for ch in value:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF or 0x7F <= code <= 0x9F:
            return _MISSING
        if code < 32 and ch not in ("\n", "\t"):
            return _MISSING
        if single_line and ch in ("\n", "\t"):
            return _MISSING
    return value


def _stamp_or_none(value: Any) -> Any:
    """created_at: None or a real ISO date/datetime, else missing."""
    text = _text_or_none(value, MAX_DATASET_STAMP, True)
    if text is None or text is _MISSING:
        return text
    candidate = text.strip()
    if not candidate:
        return _MISSING
    try:
        if "T" in candidate or " " in candidate:
            datetime.fromisoformat(
                candidate[:-1] + "+00:00"
                if candidate.endswith(("Z", "z")) else candidate)
        else:
            date.fromisoformat(candidate)
    except ValueError:
        return _MISSING
    return candidate


def _quality_or_none(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(
            value, (int, float)):
        return _MISSING
    score = float(value)
    if not math.isfinite(score) or not 0.0 <= score <= 1.0:
        return _MISSING
    return score


def dataset_fields_or_none(sample_id: Any, input_: Any,
                           context: Any, output: Any,
                           label: Any, quality: Any,
                           created_at: Any) -> Optional[dict]:
    """Judged sample fields dict, or None on any garbage field."""
    sid = dataset_id_or_none(sample_id)
    if sid is None:
        return None
    fields = {
        "sample_id": sid,
        "input": _text_or_none(input_, MAX_DATASET_TEXT),
        "context": _text_or_none(context, MAX_DATASET_TEXT),
        "output": _text_or_none(output, MAX_DATASET_TEXT),
        "label": _text_or_none(label, MAX_DATASET_LABEL, True),
        "quality_score": _quality_or_none(quality),
        "created_at": _stamp_or_none(created_at),
    }
    if any(v is _MISSING for v in fields.values()):
        return None
    return fields


def _feedback_attr(feedback: Any, name: str) -> Any:
    # Evil property / mapping get must fail closed, never echo.
    try:
        if isinstance(feedback, Mapping):
            return feedback.get(name, _MISSING)
        return getattr(feedback, name, _MISSING)
    except Exception:  # noqa: BLE001 - judgement is fail-closed
        return _MISSING


def sample_fields_or_none(sample: Any) -> Optional[dict]:
    """Judged fields off a sample object; missing/evil attrs refuse.

    A deleted field is tampering, not None: the sentinel keeps
    missing distinct from an explicit None value.
    """
    try:
        stored = vars(sample)
    except Exception:  # noqa: BLE001 - fail-closed
        return None
    if not isinstance(stored, dict):
        return None
    values = {}
    for name in ("sample_id", "input", "context", "output",
                 "label", "quality_score", "created_at"):
        # Dataclass defaults live on the class: a deleted field
        # would silently read the default, so require the field
        # in the instance dict itself.
        if name not in stored:
            return None
        try:
            value = getattr(sample, name, _MISSING)
        except Exception:  # noqa: BLE001 - fail-closed
            return None
        if value is _MISSING:
            return None
        values[name] = value
    return dataset_fields_or_none(
        values["sample_id"], values["input"], values["context"],
        values["output"], values["label"], values["quality_score"],
        values["created_at"])


def feedback_fields_or_none(feedback: Any) -> Optional[dict]:
    """Feedback record -> judged sample fields (no id), or None.

    One conversion authority shared by builder and service;
    missing attributes and container/secret fields refuse.
    """
    values = {}
    for name in ("input_context", "ai_output", "human_label",
                 "score", "created_at"):
        value = _feedback_attr(feedback, name)
        if value is _MISSING:
            # created_at is optional on older feedback records
            if name != "created_at":
                return None
            value = None
        values[name] = value
    fields = dataset_fields_or_none(
        "00000000-0000-0000-0000-000000000001",
        values["input_context"], values["ai_output"],
        values["ai_output"], values["human_label"],
        values["score"], values["created_at"])
    if fields is None:
        return None
    del fields["sample_id"]
    return fields


def dataset_batch_or_none(value: Any) -> Optional[list]:
    """Feedback batch: list/tuple within cap, never bare text."""
    if not isinstance(value, (list, tuple)):
        return None
    if len(value) > MAX_DATASET_BATCH:
        return None
    return list(value)


def sample_batch_or_none(value: Any) -> Optional[list]:
    """Sample batch: same bounded list/tuple judgement.

    add_many previously accepted unbounded batches while the
    feedback path capped at MAX_DATASET_BATCH (sample-check).
    """
    return dataset_batch_or_none(value)
