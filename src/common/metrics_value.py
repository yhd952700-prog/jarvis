"""Metrics shape sole authority (metrics-check 20261226).

Covers Prometheus label / flag / duration / count / status shapes for
``src.observability.metrics``. Garbage is never str()-ified into a
label (a dict provider must not become ``"{'token': ...}"`` in the
exposition, and unbounded garbage labels are a cardinality leak),
``"false"`` never reads as up/installed/failed/probe, and NaN/inf/
negative/string durations never poison a histogram or the alert
snapshot. Judgement only: counting/aggregation stays with callers.
"""
from __future__ import annotations

import math
from typing import Any, Optional

MAX_LABEL = 128
MAX_ENDPOINT = 256
MAX_DURATION = 7 * 24 * 3600.0
MAX_COUNT = 1e12


def label(value: Any, default: str = "unknown",
          max_len: int = MAX_LABEL) -> str:
    """Real single-line text only; container/control/surrogate/
    overlong garbage folds into one bounded ``default`` bucket."""
    if not isinstance(value, str):
        return default
    text = value.strip()
    if not text or len(text) > max_len:
        return default
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return default
    return text


def flag(value: Any) -> bool:
    """Only a real True counts; ``"false"``/1/containers read False."""
    return value is True


def _finite(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:  # astronomical int: garbage, never crash
        return None
    return number if math.isfinite(number) else None


def finite_or_none(value: Any) -> Optional[float]:
    """Finite real number (signed); garbage/NaN/inf reads None."""
    return _finite(value)


def duration_or_none(value: Any) -> Optional[float]:
    """Finite non-negative duration (capped); garbage reads as no
    observation, never a NaN histogram sample."""
    number = _finite(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_DURATION)


def count_or_zero(value: Any) -> float:
    """Finite non-negative count (tokens/sizes); garbage reads 0."""
    number = _finite(value)
    if number is None or number < 0:
        return 0.0
    return min(number, MAX_COUNT)


def gauge_or_none(value: Any) -> Optional[float]:
    """Finite non-negative gauge value; garbage reads as do-not-set."""
    number = _finite(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_COUNT)


def rate_or_none(value: Any) -> Optional[float]:
    """Success-rate percent clamped 0..100; garbage do-not-set."""
    number = _finite(value)
    if number is None:
        return None
    return max(0.0, min(100.0, number))


def status_code_or_none(value: Any) -> Optional[int]:
    """Only a real int HTTP status counts; ``"500"``/500.9/True
    never fabricate a 5xx."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100 <= value <= 599 else None


def audit_health(value: Any) -> tuple[float, float]:
    """(lag_seconds, failing) from an audit-health mapping; a
    non-dict/garbage age reads no-lag and only real True is failing."""
    if not isinstance(value, dict):
        return 0.0, 0.0
    age = duration_or_none(value.get("oldest_inflight_age_seconds"))
    return (age or 0.0), (1.0 if flag(value.get("failing")) else 0.0)


def text_or_empty(value: Any) -> str:
    """Real text only; container/None/number garbage reads empty,
    never str()-ified into a metric input."""
    return value if isinstance(value, str) else ""


def groups_or_empty(value: Any) -> list[str]:
    """Group-name list judgement: a bare string is ONE group (never
    char-split), container items drop, non-iterable reads empty."""
    if isinstance(value, str):
        judged = label(value, default="")
        return [judged] if judged else []
    if not isinstance(value, (list, tuple)):
        return []
    return [judged for item in value
            if (judged := label(item, default=""))]


def rows_or_raise(value: Any, name: str) -> list[dict]:
    """Ledger-row sequence judgement: list/tuple of dict rows only.
    A bare string/dict/None container is a neutral ValueError (never
    char/keys iteration); non-dict rows drop, never crash a table."""
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{name} must be a list of row dicts")
    return [row for row in value if isinstance(row, dict)]


def counter_or_zero(value: Any) -> int:
    """Real non-negative int counter; tampered str/container/NaN/
    negative state reads 0, never crashes a snapshot sum."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= 10**15 else 0


def audit_count_or_none(value: Any) -> Optional[int]:
    """Audit-store count judgement: real int in [0, 10**15] only.
    Astronomical tampered counts read garbage (None), never an
    OverflowError crashing the scrape into a false missing."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 10**15 else None


def verdict_action_label(value: Any) -> str:
    """Verdict action for error text: judged label only, a container
    action never repr()-rides (secrets included) into the error."""
    return label(value, default="unknown", max_len=64)


def mapping_or_empty(value: Any) -> dict:
    """Real dict only; garbage details/metadata reads empty."""
    return value if isinstance(value, dict) else {}


# -- metric-check-c 20261227: dual-engine metric contracts --
# Residual faces: agreement/evaluation/system envelope/build/
# unwrap/transport echoed container reprs (secrets included),
# crashed on unhashable method / bare params / non-mapping
# response, error or sidecar outcome, and echoed transport/
# sidecar exception raw text. Judgement delegates to
# failure_value; no second copy.

def judged_metric_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_metric_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_metric_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def metric_error_parts(error: Any, refused: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = refused
    return parts


# -- presentation-check 20261227: forecast presentation --
# Residual dual-engine forecast-presentation adapter echoed
# container space/method/error reprs (secrets included),
# crashed on unhashable method / bare params / non-mapping
# response, error, verdict or sidecar outcome, rode secret
# params, echoed transport/sidecar exception raw text,
# touched the sidecar on a garbage envelope, char-split a
# bare-string projected, rode container sample/note/trend/
# label, accepted unknown status, ran the injected
# forecaster on proceed="false", and captured secret-bearing
# error/steps reprs into IPC facts. Envelope judgement
# delegates failure_value; verdict backfill only accepts
# the shape the TS core really emits.

_PRESENTATION_STATUSES = frozenset(
    {"ok", "insufficient_sample", "unavailable"})
_PRESENTATION_ERRORS = frozenset({
    "ValueError", "TypeError", "OverflowError",
    "AttributeError", "ZeroDivisionError", "IndexError",
    "KeyError"})
_MAX_PRESENTATION_ITEMS = 100000


def judged_presentation_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_presentation_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_presentation_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def presentation_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "forecast presentation core refused"
    return parts


def _presentation_count(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 10**15 else None


def _presentation_decimal(value: Any) -> Optional[float]:
    """Canonical roundDecimal text (incl. nan/inf) or None
    marker handled by caller; garbage reads None here and
    the caller distinguishes via _presentation_decimal_ok."""
    import re
    if not isinstance(value, str) or len(value) > 64:
        return None
    if value in ("nan", "inf", "-inf"):
        return float(value)
    if not re.fullmatch(r"-?\d+(\.\d+)?([eE][+-]?\d+)?", value):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _presentation_text(value: Any, cap: int = 2000) -> Optional[str]:
    if not isinstance(value, str) or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 and ch not in "\n\t" or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    return value


def presentation_verdict_or_none(value: Any) -> Optional[dict]:
    """TS forecast-presentation verdict backfill: only the
    emitted shape; tampered sample/status/projected/
    interval/note/trend/basis read None (fail closed)."""
    if type(value) is not dict:
        return None
    error = value.get("error")
    if error is not None:
        if error not in _PRESENTATION_ERRORS:
            return None
        message = _presentation_text(value.get("message", ""))
        if message is None:
            return None
        return {"error": error, "message": message}
    status = value.get("status")
    sample = _presentation_count(value.get("sample"))
    if status not in _PRESENTATION_STATUSES or sample is None:
        return None
    if status in ("insufficient_sample", "unavailable"):
        note = _presentation_text(value.get("note"))
        if note is None or not note.strip():
            return None
        cleaned = {"error": None, "status": status,
                   "sample": sample, "note": note}
        if status == "insufficient_sample":
            required = _presentation_count(
                value.get("required_sample"))
            if required is None or required < 1:
                return None
            cleaned["required_sample"] = required
        return cleaned
    trend = value.get("trend")
    if trend is not None:
        trend = _presentation_text(trend, cap=128)
        if trend is None or not trend.strip():
            return None
    confidence_raw = value.get("confidence")
    confidence = (None if confidence_raw is None
                  else _presentation_decimal(confidence_raw))
    if confidence_raw is not None and confidence is None:
        return None
    historical = _presentation_decimal(value.get("historical_avg"))
    if historical is None:
        return None
    projected_raw = value.get("projected")
    interval_raw = value.get("interval")
    if (type(projected_raw) is not list
            or type(interval_raw) is not list
            or len(projected_raw) > _MAX_PRESENTATION_ITEMS
            or len(interval_raw) != len(projected_raw)):
        return None
    projected = []
    for item in projected_raw:
        if item is None:
            projected.append(None)
            continue
        decoded = _presentation_decimal(item)
        if decoded is None:
            return None
        projected.append(decoded)
    interval = []
    for index, point in enumerate(interval_raw):
        if type(point) is not dict:
            return None
        step = _presentation_count(point.get("step"))
        low = _presentation_decimal(point.get("low"))
        high = _presentation_decimal(point.get("high"))
        point_projected_raw = point.get("projected")
        point_projected = (
            None if point_projected_raw is None
            else _presentation_decimal(point_projected_raw))
        if (step != index + 1 or low is None or high is None
                or (point_projected_raw is not None
                    and point_projected is None)):
            return None
        interval.append({"step": step,
                         "projected": point_projected,
                         "low": low, "high": high})
    basis = _presentation_text(value.get("basis"))
    if basis is None or not basis.strip():
        return None
    return {"error": None, "status": status, "sample": sample,
            "trend": trend, "confidence": confidence,
            "historical_avg": historical,
            "projected": projected, "interval": interval,
            "basis": basis}


def presentation_gate_or_none(value: Any) -> Optional[dict]:
    """Gate verdict: proceed is an exact bool; "false" never
    runs the injected forecaster."""
    if type(value) is not dict:
        return None
    if value.get("error") is not None:
        return presentation_verdict_or_none(value)
    proceed = value.get("proceed")
    sample = _presentation_count(value.get("sample"))
    if not isinstance(proceed, bool) or sample is None:
        return None
    if proceed:
        return {"error": None, "proceed": True, "sample": sample}
    verdict = presentation_verdict_or_none(value)
    if verdict is None or verdict.get("status") != \
            "insufficient_sample":
        return None
    return {**verdict, "proceed": False}
