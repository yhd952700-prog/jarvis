"""Dataset shape judgement sole authority (data-check 20261227).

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
from collections.abc import Mapping
from typing import Any, Optional
from uuid import UUID

__all__ = [
    "MAX_DATASET_BATCH", "MAX_DATASET_TEXT",
    "dataset_batch_or_none", "dataset_fields_or_none",
    "dataset_id_or_none", "feedback_fields_or_none",
]

MAX_DATASET_TEXT = 20000
MAX_DATASET_LABEL = 200
MAX_DATASET_STAMP = 64
MAX_DATASET_BATCH = 10000

_MISSING = object()


def dataset_id_or_none(value: Any) -> Optional[str]:
    """Sample id: UUID instance or canonical UUID text, else None."""
    if isinstance(value, UUID):
        return str(value)
    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        return str(UUID(value.strip()))
    except (ValueError, AttributeError, TypeError):
        return None


def _text_or_none(value: Any, limit: int,
                  single_line: bool = False) -> Any:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > limit:
        return _MISSING
    for ch in value:
        if ord(ch) < 32 and ch not in ("\n", "\t"):
            return _MISSING
        if single_line and ch in ("\n", "\t"):
            return _MISSING
    return value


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
        "created_at": _text_or_none(
            created_at, MAX_DATASET_STAMP, True),
    }
    if any(v is _MISSING for v in fields.values()):
        return None
    return fields


def _feedback_attr(feedback: Any, name: str) -> Any:
    if isinstance(feedback, Mapping):
        return feedback.get(name, _MISSING)
    return getattr(feedback, name, _MISSING)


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
