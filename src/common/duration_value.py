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
from typing import Any, Optional

#: Hard ceiling for any single duration judgement: 10 years in
#: seconds. Beyond this a "duration" is malformed by construction
#: (timedelta/datetime overflow territory), not a real schedule.
MAX_DURATION_SECONDS = 10 * 365 * 86400.0


def _fact(value: Any):
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _judge(method: str, value: Any, **extra: Any) -> Optional[float]:
    low = extra.get("low", 0.0)
    high = extra.get("high", MAX_DURATION_SECONDS)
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
    try:
        lo, hi = float(low), float(high)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return None
    if lo <= value <= hi:
        return value
    default = extra.get("default")
    try:
        if default is not None and value == float(default):  # type: ignore[arg-type]
            return value
    except (TypeError, ValueError, OverflowError):
        pass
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
    return float(default) if duration is None else duration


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
    return float(default) if duration is None else duration


# --- duration-check 2026-12-27: contract envelope shapes ---
# Judged in this sole authority, delegating failure_value;
# no second copy. Garbage never rides IPC / errors.


def judged_duration_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_duration_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_duration_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def duration_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts
