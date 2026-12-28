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
import unicodedata
from typing import Any, Optional

MAX_LABEL = 128
MAX_ENDPOINT = 256
MAX_DURATION = 7 * 24 * 3600.0
MAX_COUNT = 1e12
MAX_GROUPS = 1000
MAX_ROWS = 100000
MAX_TEXT = 1000000


def label(value: Any, default: str = "unknown",
          max_len: int = MAX_LABEL) -> str:
    """Exact single-line text only; evil-subclass hooks never run,
    secret-shaped/bidi/format/container/overlong garbage folds
    into one bounded ``default`` bucket (never exposition)."""
    if type(default) is not str or len(default) > 256:
        default = "unknown"
    if type(max_len) is not int or not 1 <= max_len <= 4096:
        max_len = MAX_LABEL
    if type(value) is not str or len(value) > max_len + 64:
        return default
    text = value.strip()
    if not text or len(text) > max_len:
        return default
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs")
           for ch in text):
        return default
    from src.common.redaction import contains_secret
    if contains_secret(text):
        return default
    return text


def flag(value: Any) -> bool:
    """Only a real True counts; ``"false"``/1/containers read False."""
    return value is True


def _finite(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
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
    if type(value) is not int:
        return None
    return value if 100 <= value <= 599 else None


def audit_health(value: Any) -> tuple[float, float]:
    """(lag_seconds, failing) from an audit-health mapping; a
    non-dict/garbage age reads no-lag and only real True is failing."""
    if type(value) is not dict:
        return 0.0, 0.0
    age = duration_or_none(
        dict.get(value, "oldest_inflight_age_seconds"))
    return (age or 0.0), (1.0 if flag(dict.get(value, "failing"))
                           else 0.0)


def text_or_empty(value: Any) -> str:
    """Real text only; container/None/number garbage reads empty,
    never str()-ified into a metric input."""
    if type(value) is not str or len(value) > MAX_TEXT:
        return ""
    return value


def groups_or_empty(value: Any) -> list[str]:
    """Group-name list judgement: exact types only, a bare string
    is ONE group (never char-split), scan capped, secret-shaped
    items drop."""
    if type(value) is str:
        judged = label(value, default="")
        return [judged] if judged else []
    if type(value) not in (list, tuple):
        return []
    return [judged for item in value[:MAX_GROUPS]
            if (judged := label(item, default=""))]


def rows_or_raise(value: Any, name: str) -> list[dict]:
    """Ledger-row sequence judgement: list/tuple of dict rows only.
    A bare string/dict/None container is a neutral ValueError (never
    char/keys iteration); non-dict rows drop, never crash a table."""
    if type(value) not in (list, tuple) or len(value) > MAX_ROWS:
        raise ValueError(f"{name} must be a list of row dicts")
    return [row for row in value if type(row) is dict]


def counter_or_zero(value: Any) -> int:
    """Real non-negative int counter; tampered str/container/NaN/
    negative state reads 0, never crashes a snapshot sum."""
    if type(value) is not int:
        return 0
    return value if 0 <= value <= 10**15 else 0


def audit_count_or_none(value: Any) -> Optional[int]:
    """Audit-store count judgement: real int in [0, 10**15] only.
    Astronomical tampered counts read garbage (None), never an
    OverflowError crashing the scrape into a false missing."""
    if type(value) is not int:
        return None
    return value if 0 <= value <= 10**15 else None


def verdict_action_label(value: Any) -> str:
    """Verdict action for error text: judged label only, a container
    action never repr()-rides (secrets included) into the error."""
    return label(value, default="unknown", max_len=64)


def mapping_or_empty(value: Any) -> dict:
    """Exact dict only, bounded cleaned copy (never a live alias):
    sensitive keys/secret-shaped values stripped via the
    experiment bounded-clean authority."""
    if type(value) is not dict:
        return {}
    from src.common.experiment_value import bounded_clean
    cleaned = bounded_clean(value)
    return cleaned if type(cleaned) is dict else {}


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
    # presentation-check-b: failure text judgement does not
    # screen secret-shaped/bidi text, so a plain-string
    # secret message/reason rode the raised error verbatim.
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    name = _presentation_text(parts.get("name"), cap=128)
    message = _presentation_text(parts.get("message"))
    reason = _presentation_text(parts.get("reason"), cap=128)
    return {
        "name": name if name and name.strip() else "Error",
        "message": message if message and message.strip()
        and message != "model failure core refused"
        else "forecast presentation core refused",
        "reason": reason if reason and reason.strip() else None,
        "params": parts.get("params") or {},
    }


def presentation_refill_text(value: Any, cap: int = 2000) -> str:
    """Local label/trend refill: exact bounded secret/bidi-free
    text only; garbage (incl. evil-len subclasses) reads ""."""
    text = _presentation_text(value, cap=cap)
    return text if text is not None else ""


def presentation_name_or(value: Any, default: str) -> str:
    """Dotted identifier name (type/module) for IPC facts:
    exact bounded identifier segments only, secret-shaped
    class/module names read the neutral default."""
    import re
    if type(value) is not str or len(value) > 256:
        return default
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*"
                        r"(\.[A-Za-z_][A-Za-z0-9_]*)*", value):
        return default
    from src.common.redaction import contains_secret
    return default if contains_secret(value) else value


def _presentation_count(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if 0 <= value <= 10**15 else None


def _presentation_decimal(value: Any) -> Optional[float]:
    """Canonical roundDecimal text (incl. nan/inf) or None
    marker handled by caller; garbage reads None here and
    the caller distinguishes via _presentation_decimal_ok."""
    import re
    if type(value) is not str or len(value) > 64:
        return None
    if value in ("nan", "inf", "-inf"):
        return float(value)
    if not re.fullmatch(r"-?\d+(\.\d+)?([eE][+-]?\d+)?", value):
        return None
    try:
        decoded = float(value)
    except ValueError:
        return None
    # presentation-check-b: finite text overflowing to inf
    # ("1e999") is not canonical roundDecimal output (that
    # emits "inf"); garbage reads None, fail closed.
    return decoded if math.isfinite(decoded) else None


def _presentation_text(value: Any, cap: int = 2000) -> Optional[str]:
    if type(value) is not str or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 and ch not in "\n\t" or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF
           or unicodedata.category(ch) == "Cf" for ch in value):
        return None
    from src.common.redaction import contains_secret
    if contains_secret(value):
        return None
    return value


def presentation_verdict_or_none(value: Any) -> Optional[dict]:
    """TS forecast-presentation verdict backfill: only the
    emitted shape; tampered sample/status/projected/
    interval/note/trend/basis read None (fail closed)."""
    if type(value) is not dict:
        return None
    error = dict.get(value, "error")
    if error is not None:
        if type(error) is not str \
                or error not in _PRESENTATION_ERRORS:
            return None
        message = _presentation_text(dict.get(value, "message", ""))
        if message is None:
            return None
        return {"error": error, "message": message}
    status = dict.get(value, "status")
    sample = _presentation_count(dict.get(value, "sample"))
    if type(status) is not str \
            or status not in _PRESENTATION_STATUSES \
            or sample is None:
        return None
    # presentation-check-b: sample/status consistency the TS
    # core really emits (MIN_FORECAST_SAMPLE=4); a tampered
    # ok verdict on 0 samples is a fake presentation.
    if status == "ok" and sample < 4:
        return None
    if status in ("insufficient_sample", "unavailable"):
        note = _presentation_text(dict.get(value, "note"))
        if note is None or not note.strip():
            return None
        cleaned = {"error": None, "status": status,
                   "sample": sample, "note": note}
        if status == "insufficient_sample":
            required = _presentation_count(
                dict.get(value, "required_sample"))
            if sample >= 4 or required != 4:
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
    if type(proceed) is not bool or sample is None:
        return None
    if proceed and sample < 4:
        return None
    if proceed:
        return {"error": None, "proceed": True, "sample": sample}
    verdict = presentation_verdict_or_none(value)
    if verdict is None or verdict.get("status") != \
            "insufficient_sample":
        return None
    return {**verdict, "proceed": False}


# -- metrics-check-d 20261227: verdict backfill --
# Agreement/evaluation consumers float()-ed tampered verdicts
# ("0.5"/999/NaN/True accepted, container/non-dict crashed,
# majority code 999 IndexError / -5 fake None / confidence
# 2/inf accepted); system clamped="false" read clamped and
# raise source container secret echoed. Only the shape the
# TS cores really emit; garbage reads None, fail closed.

def _exact_number(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    return _finite(value)


def metric_value_verdict_or_none(
        value: Any, low: Optional[float],
        high: Optional[float]) -> Optional[float]:
    """{value: finite number in [low, high]} exactly."""
    if type(value) is not dict or set(value) != {"value"}:
        return None
    number = _exact_number(value["value"])
    if number is None:
        return None
    if low is not None and number < low:
        return None
    if high is not None and number > high:
        return None
    return number


def majority_verdict_or_none(
        value: Any, label_count: int) -> Optional[tuple[int, float]]:
    """{code, confidence}: code -1 (empty, confidence 0) or a
    real label index; confidence finite in [0, 1]."""
    if type(value) is not dict or set(value) != {"code", "confidence"}:
        return None
    code = value["code"]
    confidence = _exact_number(value["confidence"])
    if type(code) is not int or confidence is None:
        return None
    if not 0.0 <= confidence <= 1.0:
        return None
    if code == -1:
        return (code, confidence) if confidence == 0.0 else None
    if not 0 <= code < label_count:
        return None
    return code, confidence


def prf_verdict_or_none(value: Any) -> Optional[dict]:
    """{precision, recall, f1} each finite in [0, 1] exactly."""
    if type(value) is not dict or set(value) != {
            "precision", "recall", "f1"}:
        return None
    cleaned = {}
    for key in ("precision", "recall", "f1"):
        number = _exact_number(value[key])
        if number is None or not 0.0 <= number <= 1.0:
            return None
        cleaned[key] = number
    return cleaned


_SYSTEM_ACTIONS = {
    "interval": {"none", "raise_interval_type",
                 "raise_interval_range", "ok"},
    "pid": {"none", "raise_pid_type", "raise_pid_positive", "ok"},
    "percent": {"raise_not_numeric", "raise_invalid", "ok"},
    "rss": {"raise_rss_invalid", "raise_rss_not_integer",
            "raise_rss_negative", "ok"},
    "rss_total": {"raise_pair_invalid", "raise_pair_not_integer",
                  "raise_pair_sign", "raise_pair_overflow", "ok"},
    "sample": {"raise_sample", "continue"},
}
_SAMPLE_LABELS = {"cpu_percent", "cpu_memory", "rss",
                  "process_memory"}


def system_verdict_or_none(
        value: Any, phase: Any) -> Optional[dict]:
    """System-metrics verdict for one phase: exact action set
    and keys; clamped exact bool, value_text a bounded
    percent number, raise source a bounded label."""
    if type(value) is not dict or type(phase) is not str:
        return None
    action = value.get("action")
    if type(action) is not str:
        return None
    if action == "raise":
        source = value.get("source")
        if set(value) != {"action", "source"}:
            return None
        if label(source, default="") != source or not source:
            return None
        return {"action": action, "source": source}
    if action not in _SYSTEM_ACTIONS.get(phase, set()):
        return None
    if phase == "percent" and action == "ok":
        if set(value) != {"action", "clamped"}:
            return None
        if type(value["clamped"]) is not bool:
            return None
        return {"action": action, "clamped": value["clamped"]}
    if phase == "rss_total" and action == "ok":
        if set(value) != {"action", "value_text"}:
            return None
        text = value["value_text"]
        if type(text) is not str or len(text) > 32:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
        if not math.isfinite(number) or not 0.0 <= number <= 100.0:
            return None
        if text.strip() != text or text.lower() in (
                "nan", "inf", "-inf", "+inf"):
            return None
        return {"action": action, "value_text": text,
                "value": number}
    if phase == "sample" and action == "raise_sample":
        if set(value) != {"action", "source", "label"}:
            return None
        source = value["source"]
        if label(source, default="") != source or not source:
            return None
        if value["label"] not in _SAMPLE_LABELS:
            return None
        return {"action": action, "source": source,
                "label": value["label"]}
    if set(value) != {"action"}:
        return None
    return {"action": action}
