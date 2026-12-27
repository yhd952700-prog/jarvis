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
