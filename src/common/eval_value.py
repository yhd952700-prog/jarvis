"""Evaluation residual shape judgement sole authority (eval-check).

Judges the Python-side shapes around the TS evaluation cores:
llm-eval ledger scope/fields and stored summary rows, metric
aggregator inputs, benchmark sizing counts, mlops experiment
identity. Before this, a bare-string visible_space_ids widened the
summary to single-character spaces, container space/dataset values
were ``str()``-ified and their reprs became ledger identity/fields,
the aggregator accepted NaN/string/bool values and container
metadata, sizing counts accepted bool and crashed on string/float,
and a container experiment_id rode into mlops results. TS cores
keep all evaluation judgement; this module only judges shapes,
fail-closed. Identity/score judgement delegates to quality_value.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.quality_value import identity_text, score_or_raise

MAX_SCOPE_IDS = 1000
MAX_BENCH_EVENTS = 1_000_000


def field_text(value: Any) -> str:
    """Ledger field text: real str only, containers never repr-ride.

    Surrogate text reads empty (cannot be stored safely); other
    real text passes through for the TS record_fields cuts.
    """
    if not isinstance(value, str):
        return ""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    return value


def scope_ids(value: Any) -> Optional[list]:
    """Judged visible-space ids; None stays None (no member view).

    A bare string is ONE space (never widened to its characters);
    container/blank/control entries are dropped, deduped, capped.
    An explicitly supplied scope with no judged ids reads [] so
    the caller returns zero rows instead of widening to all.
    """
    if value is None:
        return None
    if isinstance(value, str):
        raw = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        raw = list(value)
    else:
        return []
    ids = []
    for item in raw:
        text = identity_text(item)
        if text and text not in ids:
            ids.append(text)
        if len(ids) >= MAX_SCOPE_IDS:
            break
    return ids


def summary_row(row: Any) -> Optional[dict]:
    """One stored llm-eval summary group, judged, or None to skip.

    Tampered groups (blank/container metric, non-finite or
    non-numeric aggregates) never crash or ride into the summary.
    """
    try:
        metric = identity_text(row["metric"])
        count = row["n"]
        avg = float(row["avg_value"])
        low = float(row["min_value"])
        high = float(row["max_value"])
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if not metric or isinstance(count, bool) \
            or not isinstance(count, int) or count <= 0:
        return None
    if not all(math.isfinite(v) for v in (avg, low, high)):
        return None
    return {"metric": metric, "count": count,
            "avg": round(avg, 6), "min": low, "max": high}


def aggregator_entry(name: Any, value: Any,
                     metadata: Any) -> tuple:
    """Judged (name, value, metadata) or raise fail-closed."""
    text = identity_text(name)
    if not text:
        raise ValueError("metric name must be real text")
    number = score_or_raise(value)
    if metadata is not None and not isinstance(metadata, dict):
        raise TypeError("metadata must be a dict or None")
    return text, number, metadata


def bench_count(value: Any, name: str) -> int:
    """Real int benchmark count in [1, MAX_BENCH_EVENTS]."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if value < 1 or value > MAX_BENCH_EVENTS:
        raise ValueError(
            f"{name} must be in [1, {MAX_BENCH_EVENTS}]")
    return value


def experiment_id(value: Any) -> str:
    """Real experiment identity or raise; containers never echo."""
    text = identity_text(value)
    if not text:
        raise ValueError("experiment_id must be real text")
    return text


def judged_eval_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_eval_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_eval_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def eval_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "llm eval core refused"
    return parts
