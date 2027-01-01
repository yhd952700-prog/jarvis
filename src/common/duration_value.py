"""Duration boundary validation.

Single authority for "is this a usable duration" at
input/storage/env boundaries is the TS core
``duration.value``
(sidecar/src/duration-value-judgement.ts,
dual-engine 327 batch A): a usable duration is
finite and within ``[low, high]`` (default ceiling
10 years in seconds). Bool is never a duration.
The trap this kills: NaN comparisons are all
False, so clamp idioms silently pick an endpoint
-- longest confirmation TTL, shortest audit
retention (evidence purged early), busiest poll;
Inf is a lease/TTL that never expires. Non-finite
values fall back to the caller's safe default,
only finite out-of-range values clamp.

This module keeps probes only (value kind plus
float() conversion to repr strings for value,
bounds and default, so exact IEEE doubles cross
IPC as text; originals never cross). Core
unavailable reads fail closed: None for bounded,
the caller's safe default otherwise, never a
fabricated duration. Former Python judgement
deleted.
"""
from __future__ import annotations

import math
import re
from decimal import Decimal
from typing import Any, Optional
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
judged_duration_space = _failure_space_or_none
judged_duration_method = _failure_method_or_none
judged_duration_params = _failure_params_judged
duration_error_parts = _fallback_error_parts

#: Hard ceiling for any single duration judgement: 10 years in
#: seconds. Beyond this a "duration" is malformed by construction
#: (timedelta/datetime overflow territory), not a real schedule.
MAX_DURATION_SECONDS = 10 * 365 * 86400.0


# duration-check 2026-12-28: only canonical decimal text is a
# duration spelling. float() silently accepted fullwidth/Arabic
# digits, underscores, signs, leading zeros and exponents as
# second spellings, and evil subclass/object __float__ hooks
# forged durations on every direct caller that bypassed the
# TTL shape gate. Exact int/float/Decimal and padded canonical
# text keep the shipped setter contract (" 60 ", Decimal).
_CANONICAL_DURATION_TEXT = re.compile(
    r"^-?(0|[1-9]\d*)(\.\d+)?$")


def judged_duration_number(value: Any) -> Optional[float]:
    """Exact finite number or canonical text as float, else None."""
    if type(value) is int:
        if value.bit_length() > 1023:
            return None
        return float(value)
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is Decimal:
        if not value.is_finite() or abs(value.adjusted()) > 308:
            return None
        return float(value)
    if type(value) is str:
        text = value.strip(" \t")
        if len(text) <= 32 and _CANONICAL_DURATION_TEXT.match(text):
            return float(text)
    return None


def judged_duration_window(
        low: Any, high: Any, *, floor: float = -MAX_DURATION_SECONDS
) -> tuple:
    """Judged [low, high]; garbage reads the shipped bounds.

    duration-check 2026-12-28: inf/NaN/str/bool bounds and
    low>high rode into the TS facts and the verdict check, so a
    garbage window could widen or void the judgement.
    """
    floor_n = judged_duration_number(floor)
    if floor_n is None:
        floor_n = -MAX_DURATION_SECONDS
    judged_low = judged_duration_number(low)
    if judged_low is None or not floor_n <= judged_low \
            <= MAX_DURATION_SECONDS:
        judged_low = max(floor_n, 0.0)
    judged_high = judged_duration_number(high)
    if judged_high is None or not judged_low <= judged_high \
            <= MAX_DURATION_SECONDS:
        judged_high = MAX_DURATION_SECONDS
    return judged_low, judged_high


def judged_duration_default(
        default: Any, low: float, high: float) -> float:
    """Judged caller default clamped into the window.

    duration-check 2026-12-28: inf/NaN/huge/bool/str defaults
    rode straight out of or_default/clamped on garbage input
    (a permanent or crashing duration); garbage reads ``low``.
    """
    if judged_duration_number(low) is None \
            or judged_duration_number(high) is None:
        judged = judged_duration_number(default)
        return judged if judged is not None else 0.0
    judged = judged_duration_number(default)
    if judged is None:
        return float(low)
    return min(max(judged, low), high)


def judged_days(value: Any) -> Optional[int]:
    """Whole days within 100 years, else None.

    duration-check 2026-12-28 (2026-12-27 residual): builtin
    add_days fed caller days straight to timedelta -- bool read
    1, float shifted hours, str/huge/inf crashed, evil hooks
    forged. Exact int / integral exact float only.
    """
    if type(value) is int:
        return value if abs(value) <= 36500 else None
    if type(value) is float and math.isfinite(value) \
            and value.is_integer() and abs(value) <= 36500:
        return int(value)
    return None


def _fact(value: Any):
    """Probe: kind + judged number repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    judged = judged_duration_number(value)
    if judged is None:
        return {"kind": "invalid", "value": None}
    return {"kind": "value", "value": repr(judged)}


def _judge(method: str, value: Any, **extra: Any) -> Optional[float]:
    low, high = judged_duration_window(
        extra.get("low", 0.0), extra.get("high", MAX_DURATION_SECONDS))
    extra["low"], extra["high"] = low, high
    if "default" in extra:
        extra["default"] = judged_duration_default(
            extra["default"], low, high)
    from src.dual_engine.duration_value_judgement import judge

    params = {"value": _fact(value)}
    params.update({k: _fact(v) for k, v in extra.items()})
    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    duration = verdict.get("duration") if isinstance(
        verdict, dict) else None
    if not isinstance(duration, str):
        return None
    try:
        value = float(duration)
    except (ValueError, OverflowError):
        return None
    # Tampered verdicts fail closed: a real duration is finite
    # and inside the judged bounds (or the caller's own safe
    # default, which or_default/clamped may return as-is).
    if not math.isfinite(value):
        return None
    if low <= value <= high:
        return value
    default = extra.get("default")
    if default is not None and value == default:
        return value
    return None


def bounded_duration(
    value: Any, *, low: float = 0.0, high: float = MAX_DURATION_SECONDS
) -> Optional[float]:
    """Float duration if finite and within ``[low, high]``, else None.

    Numeric strings convert (existing setter/storage contract).
    """
    return _judge("bounded", value, low=low, high=high)


def duration_or_default(
    value: Any, default: float, *,
    low: float = 0.0, high: float = MAX_DURATION_SECONDS,
) -> float:
    """Stored/configured duration if usable, else the safe ``default``."""
    duration = _judge(
        "or_default", value, low=low, high=high, default=default)
    if duration is not None:
        return duration
    judged_low, judged_high = judged_duration_window(low, high)
    return judged_duration_default(default, judged_low, judged_high)


def clamped_duration(
    value: Any, *, default: float,
    low: float = 0.0, high: float = MAX_DURATION_SECONDS,
) -> float:
    """Finite values clamp into ``[low, high]``; invalid -> ``default``.

    Unlike ``max(low, min(high, value))``, NaN/Inf/bool never
    silently become an endpoint.
    """
    duration = _judge(
        "clamped", value, low=low, high=high, default=default)
    if duration is not None:
        return duration
    judged_low, judged_high = judged_duration_window(low, high)
    return judged_duration_default(default, judged_low, judged_high)


# --- duration-check 2026-12-27: contract envelope shapes ---
# Judged in this sole authority, delegating failure_value;
# no second copy. Garbage never rides IPC / errors.
