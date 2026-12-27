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
           "summary_counts_or_none", "project_verdict_or_none"]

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


def _exact_count(value: Any) -> Optional[int]:
    if type(value) is int and 0 <= value <= 10 ** 9:
        return value
    return None


def project_verdict_or_none(plan: Any, shape: Any) -> Optional[dict]:
    """Judged project-summary verdict or None (project-check).

    The TS core is the sole judgement authority; this only
    refuses a verdict shape it never emits before Python
    refills names/paths/owners by index: order was a
    -1/duplicate/bool wrap, artifact/output indices wrapped
    to another goal's files, counts and outputs_capped
    ("false") rode fake, and a container last_activity
    value rode secret into the response. ``shape`` is the
    local fact list [{preview, artifact_counts:[...]}]
    the verdict must line up with; judgement itself
    (which artifacts, which owner, sort) stays in TS."""
    if type(plan) is not dict or type(shape) is not list:
        return None
    if set(dict.keys(plan)) != {"entries", "order"}:
        return None
    entries = dict.get(plan, "entries")
    order = dict.get(plan, "order")
    if type(entries) is not list or len(entries) != len(shape):
        return None
    if type(order) is not list or len(order) != len(shape) \
            or any(type(i) is not int for i in order) \
            or sorted(order) != list(range(len(shape))):
        return None
    clean_entries = []
    for entry, fact in zip(entries, shape):
        if type(entry) is not dict or type(fact) is not dict:
            return None
        if set(dict.keys(entry)) != {
                "goal_count", "last_activity", "output_count",
                "outputs", "outputs_capped", "goals"}:
            return None
        artifact_counts = dict.get(fact, "artifact_counts")
        preview = dict.get(fact, "preview")
        if type(artifact_counts) is not list \
                or type(preview) is not bool:
            return None
        goals = dict.get(entry, "goals")
        if type(goals) is not list \
                or len(goals) != len(artifact_counts) \
                or dict.get(entry, "goal_count") != len(goals) \
                or type(dict.get(entry, "goal_count")) is not int:
            return None
        clean_goals = []
        total_indices = 0
        for goal, artifact_count in zip(goals, artifact_counts):
            if type(goal) is not dict or set(dict.keys(goal)) != {
                    "task_count", "completed_tasks", "failed_tasks",
                    "artifact_indices", "owners_is_dict"}:
                return None
            counts = [_exact_count(dict.get(goal, key)) for key in
                      ("task_count", "completed_tasks", "failed_tasks")]
            indices = dict.get(goal, "artifact_indices")
            if any(c is None for c in counts) \
                    or counts[1] + counts[2] > counts[0] \
                    or type(indices) is not list \
                    or type(dict.get(goal, "owners_is_dict")) is not bool \
                    or any(type(i) is not int
                           or not 0 <= i < artifact_count
                           for i in indices) \
                    or indices != sorted(set(indices)):
                return None
            total_indices += len(indices)
            clean_goals.append({
                "task_count": counts[0],
                "completed_tasks": counts[1],
                "failed_tasks": counts[2],
                "artifact_indices": list(indices),
                "owners_is_dict": dict.get(goal, "owners_is_dict"),
            })
        last = dict.get(entry, "last_activity")
        if type(last) is not dict:
            return None
        if dict.get(last, "kind") == "none" \
                and set(dict.keys(last)) == {"kind"}:
            clean_last: dict = {"kind": "none"}
        elif dict.get(last, "kind") == "float" \
                and set(dict.keys(last)) == {"kind", "value"}:
            value = dict.get(last, "value")
            if value in ("inf", "-inf", "nan") and type(value) is str:
                clean_last = {"kind": "float", "value": value}
            elif type(value) in (int, float) \
                    and math.isfinite(float(value)):
                clean_last = {"kind": "float", "value": value}
            else:
                return None
        else:
            return None
        outputs = dict.get(entry, "outputs")
        output_count = _exact_count(dict.get(entry, "output_count"))
        capped = dict.get(entry, "outputs_capped")
        if type(outputs) is not list or output_count is None \
                or type(capped) is not bool \
                or output_count > total_indices \
                or output_count < len(outputs):
            return None
        if preview:
            if len(outputs) != min(20, output_count) \
                    or capped != (output_count > 20):
                return None
        elif len(outputs) != output_count or capped is not False:
            return None
        clean_outputs = []
        previous = None
        for output in outputs:
            if type(output) is not dict \
                    or set(dict.keys(output)) != {
                        "goal", "artifact", "owner"}:
                return None
            goal_i = dict.get(output, "goal")
            artifact_i = dict.get(output, "artifact")
            owner = dict.get(output, "owner")
            if type(goal_i) is not int \
                    or not 0 <= goal_i < len(clean_goals) \
                    or type(artifact_i) is not int \
                    or artifact_i not in clean_goals[goal_i][
                        "artifact_indices"] \
                    or owner not in ("artifact", "goal", "default"):
                return None
            pair = (goal_i, artifact_i)
            if previous is not None and pair <= previous:
                return None
            previous = pair
            clean_outputs.append({"goal": goal_i,
                                  "artifact": artifact_i,
                                  "owner": owner})
        clean_entries.append({
            "goal_count": len(clean_goals),
            "last_activity": clean_last,
            "output_count": output_count,
            "outputs": clean_outputs,
            "outputs_capped": capped,
            "goals": clean_goals,
        })
    return {"entries": clean_entries, "order": list(order)}
