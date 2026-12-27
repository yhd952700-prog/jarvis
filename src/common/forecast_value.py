"""Forecast shape sole authority (forecast-check 20261227).

Residual series-forecast surfaces took tampered shapes straight
through: a container space stringified (secret included) into
the IPC envelope, unhashable/unknown method crashed or echoed,
bare/secret params rode, non-mapping response/error crashed
unwrap while container error reprs rode, transport/sidecar
exceptions echoed raw text, garbage envelopes touched the
sidecar, a non-mapping sidecar outcome crashed, the steps fact
repr()-rode container/string content into IPC, and the verdict
backfill char-split a bare-string projected, accepted NaN
confidence / inf slope / container trend / bool basis and
crashed on a non-mapping result. Judgement only: the TS core
stays the forecast authority; envelope judgement delegates
``failure_value`` and the verdict backfill only accepts the
shape the TS core really emits. Garbage fails closed, nothing
echoes.
"""
from __future__ import annotations

import math
from types import MappingProxyType
from typing import Any, Dict, Optional

__all__ = [
    "forecast_error_parts",
    "forecast_steps_fact",
    "forecast_verdict_or_none",
    "judged_forecast_method",
    "judged_forecast_params",
    "judged_forecast_space",
]

_SAFE_INT = 2**53 - 1
_MAX_PROJECTED = 1_000_000
_MAX_BASIS = 10_000_000
_TRENDS = frozenset({"increasing", "decreasing", "stable"})
_VERDICT_KEYS = frozenset({
    "projected", "historical_avg", "trend", "confidence",
    "basis_points", "slope"})


def judged_forecast_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_forecast_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_forecast_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks."""
    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    return failure_params_or_none(value)


def forecast_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "series forecast core refused"
    return parts


def forecast_steps_fact(steps: Any) -> Dict[str, Any]:
    """Steps fact for the TS core: content never crosses IPC.

    Bool/finite-float reprs are safe constants; a string or
    container steps sends only its type name (the refusal text
    names the type, never the content); an astronomical int
    sends bounded text instead of a 100k-digit string.
    """
    if type(steps) is bool:
        return {"t": "bool", "repr": repr(steps)}
    if type(steps) is int:
        if abs(steps) <= _SAFE_INT:
            return {"t": "int", "v": steps}
        if steps.bit_length() > 67:  # >20 digits: bounded
            return {"t": "other", "repr": "int"}
        return {"t": "bigint", "text": str(steps)}
    if type(steps) is float and math.isfinite(steps):
        return {"t": "other", "repr": repr(steps)}
    if type(steps) is float:
        return {"t": "other", "repr": repr(steps)}
    return {"t": "other", "repr": type(steps).__name__}


def _finite(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def forecast_verdict_or_none(
        value: Any, expected_steps: Any = None) -> Optional[dict]:
    """TS series-forecast verdict backfill: only the emitted
    shape; tampered projected/trend/confidence/basis/slope
    read None (fail closed, neutral)."""
    if type(value) is not dict or set(value) != _VERDICT_KEYS:
        return None
    projected_raw = value["projected"]
    if type(projected_raw) is not list \
            or len(projected_raw) > _MAX_PROJECTED:
        return None
    if type(expected_steps) is int and expected_steps >= 1 \
            and len(projected_raw) != expected_steps:
        return None
    projected = []
    for item in projected_raw:
        number = _finite(item)
        if number is None or number < 0:
            return None
        projected.append(number)
    historical = _finite(value["historical_avg"])
    slope = _finite(value["slope"])
    confidence = _finite(value["confidence"])
    trend = value["trend"]
    basis = value["basis_points"]
    if historical is None or slope is None or confidence is None:
        return None
    if not 0.0 <= confidence <= 1.0 or type(trend) is not str \
            or trend not in _TRENDS:
        return None
    if type(basis) is not int or not 0 <= basis <= _MAX_BASIS:
        return None
    # TS consistency: empty/single sample fabricates nothing.
    if basis == 0:
        if historical != 0 or slope != 0 or confidence != 0 \
                or trend != "stable" or any(projected):
            return None
    elif basis == 1:
        if slope != 0 or confidence != 0 or trend != "stable" \
                or any(p != max(historical, 0.0) for p in projected):
            return None
    else:
        if confidence > min(basis / 10, 1.0) + 0.0001:
            return None
        rel = slope / historical if historical != 0 else (
            0.0 if slope == 0 else math.copysign(1.0, slope))
        expected_trend = ("increasing" if rel > 0.01 else
                          "decreasing" if rel < -0.01 else "stable")
        if trend != expected_trend:
            return None
    return {"projected": projected, "historical_avg": historical,
            "trend": trend, "confidence": confidence,
            "basis_points": basis, "slope": slope}
