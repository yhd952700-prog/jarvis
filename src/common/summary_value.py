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
           "summary_recorded_at", "summary_source", "summary_point",
           "judged_summary_space", "judged_summary_method",
           "judged_summary_params", "summary_error_parts",
           "summary_status_fact", "summary_stamp_fact",
           "summary_counts_or_none"]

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
    """Real mapping params, secret-named keys dropped; else None.

    Summary typed facts nest deeper than the generic log cleaner
    (project > goals > tasks/artifacts > entries) and list more
    than a thousand facts legitimately, so wider explicit bounds:
    the generic depth silently truncated entry dicts to None
    (summary-check-c probe). Secret keys still drop."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(
        value, max_depth=12, max_items=100000)


def summary_error_parts(
        error: Any, label: str = "daily summary") -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def _fact_text(value: Any) -> Optional[str]:
    """Exact bounded single-line text for a typed fact; else None."""
    if type(value) is not str or len(value) > _MAX_TEXT:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return value


def summary_status_fact(value: Any) -> dict:
    """Typed status fact; only a bounded exact status string
    crosses IPC, garbage reads other (summary-check-c: a huge or
    evil-subclass status rode whole)."""
    text = _fact_text(value)
    if text is not None:
        return {"kind": "str", "value": text}
    if value is None:
        return {"kind": "null", "value": None}
    return {"kind": "other", "value": None}


def summary_stamp_fact(value: Any) -> dict:
    """Typed updated_at fact preserving Python max() semantics.

    Exact types only; a huge int stamp overflowed float() and
    crashed the summary (summary-check-c), now it encodes as
    Infinity like an infinite float stamp already did."""
    if type(value) is bool:
        return {"kind": "bool", "py_type": "bool", "value": value}
    if type(value) in (int, float):
        try:
            number = float(value)
        except OverflowError:
            encoded: Any = "Infinity" if value > 0 else "-Infinity"
            return {"kind": "number",
                    "py_type": type(value).__name__, "value": encoded}
        encoded = number
        if math.isnan(number):
            encoded = "NaN"
        elif math.isinf(number):
            encoded = "Infinity" if number > 0 else "-Infinity"
        return {"kind": "number",
                "py_type": type(value).__name__, "value": encoded}
    text = _fact_text(value)
    if text is not None:
        return {"kind": "str", "py_type": "str", "value": text}
    if value is None:
        return {"kind": "null", "py_type": "NoneType", "value": None}
    return {"kind": "other", "py_type": type(value).__name__,
            "value": None}


def summary_counts_or_none(entries: Any) -> Optional[dict]:
    """Judged count entries -> counts dict; garbage reads None.

    A bare string char-split crashed, a container status crashed
    unhashable, and a garbage/negative/duplicate count rode into
    the summary (summary-check-c verdict backfill). Only exact
    bounded status keys (or the null bucket) with exact bounded
    non-negative counts, each once, are a real verdict shape."""
    if type(entries) not in (list, tuple) or len(entries) > 10000:
        return None
    counts: dict = {}
    for entry in entries:
        if not isinstance(entry, dict):
            return None
        kind = dict.get(entry, "kind")
        count = dict.get(entry, "count")
        if type(count) is not int or not 0 <= count <= 10 ** 9:
            return None
        if kind == "str":
            key = _fact_text(dict.get(entry, "value"))
            if key is None:
                return None
        elif kind in ("other", "null"):
            key = None
        else:
            return None
        if key in counts:
            return None
        counts[key] = count
    return counts
