"""Summary shape judgement sole authority (summary-check 20261227).

Health summary points are stored rows that may be tampered and
caller shapes that may be garbage: a container space/source/date
must never ride (repr) into the ledger or the summary, bool/NaN/
inf/string values must never be stored or averaged, a garbage
date must never become a summary day, and one poisoned stored
row must never crash the whole summary/export/delete.
"""
from __future__ import annotations

import math
import re
from datetime import date
from typing import Any, Mapping, Optional

__all__ = ["summary_space", "summary_metric", "summary_number",
           "summary_recorded_at", "summary_source", "summary_point"]

_MAX_TEXT = 200
_MAX_ABS_VALUE = 1e12
_TIME_TAIL = re.compile(
    r"^[T ]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?"
    r"(Z|[+-]\d{2}:?\d{2})?$")


def _text(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > _MAX_TEXT:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def summary_space(value: Any) -> Optional[str]:
    """Bounded real space id text only; containers read None."""
    return _text(value)


def summary_metric(value: Any, metrics: Mapping) -> Optional[str]:
    """Exact known metric name only; unhashable garbage reads None."""
    if isinstance(value, str) and value in metrics:
        return value
    return None


def summary_number(value: Any) -> Optional[float]:
    """Finite bounded real number; bool/str/container/NaN read None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number) or abs(number) > _MAX_ABS_VALUE:
        return None
    return number


def summary_recorded_at(value: Any) -> Optional[str]:
    """Real ISO date, optionally with a time tail; garbage None."""
    text = _text(value)
    if text is None or len(text) < 10:
        return None
    try:
        date.fromisoformat(text[:10])
    except ValueError:
        return None
    tail = text[10:]
    if tail and not _TIME_TAIL.match(tail):
        return None
    return text


def summary_source(value: Any) -> Optional[str]:
    """Bounded real source label only; containers read None."""
    return _text(value)


def summary_point(row: Any, metrics: Mapping) -> Optional[dict]:
    """Cleaned stored point or None; unit always from the metric
    table, never from the stored row."""
    if not isinstance(row, dict):
        return None
    space = summary_space(row.get("space_id"))
    metric = summary_metric(row.get("metric"), metrics)
    value = summary_number(row.get("value"))
    recorded = summary_recorded_at(row.get("recorded_at"))
    if space is None or metric is None or value is None \
            or recorded is None:
        return None
    return {
        "space_id": space,
        "metric": metric,
        "value": value,
        "unit": metrics[metric][0],
        "recorded_at": recorded,
        "source": summary_source(row.get("source")) or "manual",
    }


def judged_summary_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_summary_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_summary_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def summary_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "daily summary core refused"
    return parts
