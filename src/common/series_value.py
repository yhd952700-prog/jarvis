"""Series shape sole authority (series-check 20261227).

Descriptive-stats series surfaces took tampered shapes straight
through: evil int subclass reprs (secret included) rode IPC,
a giant int crashed str() conversion, an evil/unbounded
iterable propagated its raw error or hung, a container space
stringified into the envelope, unhashable method crashed,
secret params rode, non-mapping response/error crashed unwrap
while container reprs rode, transport/sidecar exceptions
echoed raw text, garbage envelopes touched the sidecar, and
the verdict backfill float()/int()-converted NaN mean,
negative std, bool/999 count and -1/999/bool outlier indices.
Judgement only: the TS core stays the statistics authority;
envelope judgement delegates ``failure_value`` and verdict
backfills only accept shapes the TS core really emits,
reconciled with the staged sample count. Garbage fails
closed, nothing echoes.
"""
from __future__ import annotations

import math
from types import MappingProxyType
from typing import Any, Dict, Optional

__all__ = [
    "judged_series_method",
    "judged_series_params",
    "judged_series_space",
    "series_element_fact",
    "series_error_parts",
    "series_indices_verdict_or_none",
    "series_mean_std_verdict_or_none",
    "series_summary_verdict_or_none",
    "series_values_facts_or_none",
]

_SAFE_INT = 2**53 - 1
_MAX_SAMPLES = 1_000_000
_SUMMARY_KEYS = frozenset({
    "count", "mean", "median", "std", "min", "max", "sum"})


def judged_series_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_series_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_series_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks."""
    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    return failure_params_or_none(value)


def series_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "descriptive stats core refused"
    return parts


def series_element_fact(
        value: Any, *, include_repr: bool = True) -> Dict[str, Any]:
    """Exact-type sample fact; subclass hooks never run and
    content never crosses. A beyond-float-range int reads
    overflow (TS refusal text), never a str() crash."""
    kind = type(value)
    if kind is bool:
        return {"t": "bool"}
    if kind is int:
        if abs(value) <= _SAFE_INT:
            fact: Dict[str, Any] = {"t": "number", "v": value}
        elif value.bit_length() > 1024:
            return {"t": "overflow"}
        else:
            fact = {"t": "bigint", "text": str(value)}
        if include_repr:
            fact["repr"] = repr(value)
        return fact
    if kind is float:
        if math.isfinite(value):
            fact = {"t": "number", "v": value}
        else:
            fact = {"t": "nonfinite"}
        if include_repr or not math.isfinite(value):
            fact["repr"] = repr(value)
        return fact
    if value is None:
        return {"t": "none"}
    if kind is str:
        return {"t": "str"}
    if kind is list:
        return {"t": "list"}
    if kind is dict:
        return {"t": "dict"}
    return {"t": "other", "type": kind.__name__}


def series_values_facts_or_none(
        values: Any, *, include_repr: bool = True
) -> Optional[Dict[str, Any]]:
    """Bounded sample walk; over-cap / evil shapes read None
    and the caller refuses neutrally. Non-sequence kinds keep
    the TS refusal text."""
    if values is None:
        return {"values_kind": "none"}
    kind = type(values)
    if kind is str:
        return {"values_kind": "str"}
    if kind is bytes:
        return {"values_kind": "bytes"}
    if kind is dict:
        return {"values_kind": "dict"}
    if isinstance(values, (str, bytes, dict)):
        return {"values_kind": "other",
                "values_type": kind.__name__}
    samples = []
    try:
        for value in values:
            if len(samples) >= _MAX_SAMPLES:
                return None
            samples.append(
                series_element_fact(value, include_repr=include_repr))
    except Exception:
        return None
    return {"values_kind": "sequence", "values": samples}


def _finite(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _expected(expected: Any) -> Optional[int]:
    if type(expected) is int and 0 <= expected <= _MAX_SAMPLES:
        return expected
    return None


def series_summary_verdict_or_none(
        value: Any, expected_count: Any = None) -> Optional[dict]:
    """Only the TS-emitted summary shape, reconciled with the
    staged sample count; tampered shapes read None."""
    if type(value) is not dict or set(value) != _SUMMARY_KEYS:
        return None
    count = value["count"]
    if type(count) is not int or not 0 <= count <= _MAX_SAMPLES:
        return None
    expected = _expected(expected_count)
    if expected is not None and count != expected:
        return None
    nums = {k: _finite(value[k]) for k in _SUMMARY_KEYS - {"count"}}
    if any(v is None for v in nums.values()) or nums["std"] < 0:
        return None
    if count == 0:
        if any(nums.values()):
            return None
    elif count == 1:
        if nums["std"] != 0 or not (
                nums["mean"] == nums["median"] == nums["min"]
                == nums["max"] == nums["sum"]):
            return None
    else:
        tol = 1e-6 * max(1.0, abs(nums["min"]), abs(nums["max"]))
        if not (nums["min"] - tol <= nums["median"]
                <= nums["max"] + tol
                and nums["min"] - tol <= nums["mean"]
                <= nums["max"] + tol):
            return None
        scale = max(1.0, abs(nums["sum"]))
        if abs(nums["sum"] - nums["mean"] * count) > 1e-6 * scale:
            return None
    return {"count": float(count), **nums}


def series_mean_std_verdict_or_none(
        value: Any, expected_count: Any = None) -> Optional[tuple]:
    if type(value) is not dict or set(value) != {"mean", "std"}:
        return None
    mean, std = _finite(value["mean"]), _finite(value["std"])
    if mean is None or std is None or std < 0:
        return None
    expected = _expected(expected_count)
    if expected == 0 and (mean != 0 or std != 0):
        return None
    if expected == 1 and std != 0:
        return None
    return mean, std


def series_indices_verdict_or_none(
        value: Any, expected_count: Any = None) -> Optional[list]:
    if type(value) is not dict or set(value) != {"indices"}:
        return None
    raw = value["indices"]
    if type(raw) is not list or len(raw) > _MAX_SAMPLES:
        return None
    expected = _expected(expected_count)
    out, prev = [], -1
    for item in raw:
        if type(item) is not int or item <= prev:
            return None
        if expected is not None and item >= expected:
            return None
        prev = item
        out.append(item)
    return out
