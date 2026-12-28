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
    "judged_series_envelope_or_none",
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
_FACT_KINDS = frozenset({
    "number", "bigint", "overflow", "nonfinite", "bool", "str",
    "none", "list", "dict", "other"})
_FACT_KEYS = frozenset({"t", "v", "text", "repr", "type"})


def _secret_or_bidi(text: str) -> bool:
    import unicodedata

    from src.common.redaction import contains_secret
    if any(unicodedata.category(c) in ("Cf", "Cs", "Zl", "Zp")
           for c in text):
        return True
    return contains_secret(text)


def _type_name_or_other(name: Any) -> str:
    """Bounded identifier type name only (series-check-b: a
    secret-shaped class name rode IPC / refusal text)."""
    if type(name) is str and 0 < len(name) <= 64 \
            and all(c.isalnum() or c in "._" for c in name) \
            and not _secret_or_bidi(name):
        return name
    return "other"


def judged_series_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    space = failure_space_or_none(value)
    # series-check-b: secret/bidi space rode the envelope.
    if space is None or _secret_or_bidi(space):
        return None
    return space


def judged_series_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def _judged_fact(value: Any) -> Optional[dict]:
    if type(value) is not dict or not set(value) <= _FACT_KEYS:
        return None
    kind = dict.get(value, "t")
    if type(kind) is not str or kind not in _FACT_KINDS:
        return None
    out: Dict[str, Any] = {"t": kind}
    if "v" in value:
        v = dict.get(value, "v")
        if kind != "number" or type(v) not in (int, float) \
                or (type(v) is int and abs(v) > _SAFE_INT) \
                or (type(v) is float and not math.isfinite(v)):
            return None
        out["v"] = v
    if "text" in value:
        text = dict.get(value, "text")
        if kind != "bigint" or type(text) is not str \
                or not 0 < len(text) <= 400 \
                or not text.lstrip("-").isdigit():
            return None
        out["text"] = text
    if "repr" in value:
        rep = dict.get(value, "repr")
        if type(rep) is not str or len(rep) > 64 \
                or _secret_or_bidi(rep):
            return None
        out["repr"] = rep
    if "type" in value:
        out["type"] = _type_name_or_other(dict.get(value, "type"))
    return out


def _scan_params(value: Any) -> bool:
    """Secret/bidi strings and over-cap containers refuse
    (series-check-b: benign-key secret values rode IPC and a
    2000-item container was silently truncated to 1000)."""
    stack, seen = [value], 0
    while stack:
        seen += 1
        if seen > 10000:
            return False
        item = stack.pop()
        if type(item) is str:
            if _secret_or_bidi(item):
                return False
        elif type(item) is dict:
            if len(item) > 1000:
                return False
            for key, sub in dict.items(item):
                if type(key) is str and _secret_or_bidi(key):
                    return False
                stack.append(sub)
        elif type(item) is list:
            if len(item) > 1000:
                return False
            stack.extend(item)
    return True


def judged_series_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks. The staged ``values``
    fact list (up to the 1M sample cap) is judged fact by
    fact and preserved whole -- never truncated."""
    from src.common.failure_value import failure_params_or_none
    if value is None:
        return {}
    if type(value) not in (dict, MappingProxyType):
        return None
    plain = dict(dict.items(value))
    values = plain.pop("values", None)
    judged_values = None
    if values is not None:
        if type(values) is not list or len(values) > _MAX_SAMPLES:
            return None
        judged_values = []
        for fact in values:
            judged = _judged_fact(fact)
            if judged is None:
                return None
            judged_values.append(judged)
    if not _scan_params(plain):
        return None
    cleaned = failure_params_or_none(plain)
    if cleaned is None:
        return None
    if judged_values is not None:
        cleaned["values"] = judged_values
    return cleaned


def series_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    # series-check-b: evil mapping hooks forged error fields and
    # secret/bidi text rode verbatim into the raised refusal.
    if type(error) is not dict:
        error = None
    parts = failure_error_parts(error)
    if _secret_or_bidi(parts["name"]):
        parts["name"] = "Error"
    if _secret_or_bidi(parts["message"]):
        parts["message"] = "descriptive stats core refused"
    if parts["reason"] and _secret_or_bidi(parts["reason"]):
        parts["reason"] = None
    if not _scan_params(parts["params"]):
        parts["params"] = {}
    if parts["message"] == "model failure core refused":
        parts["message"] = "descriptive stats core refused"
    return parts


def judged_series_envelope_or_none(value: Any) -> Optional[dict]:
    """Exact response envelope (series-check-b): evil mapping
    hooks forged ok/result; only the emitted shape passes."""
    if type(value) is not dict:
        return None
    if dict.get(value, "ok") is True:
        if set(value) != {"ok", "result"}:
            return None
        return {"ok": True, "result": dict.get(value, "result")}
    if dict.get(value, "ok") is False:
        if not set(value) <= {"ok", "error"}:
            return None
        return {"ok": False, "error": dict.get(value, "error")}
    return None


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
    return {"t": "other",
                "type": _type_name_or_other(kind.__name__)}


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
                "values_type": _type_name_or_other(kind.__name__)}
    # series-check-b: evil list/tuple/set subclass __iter__
    # hooks yielded different samples; stored contents only.
    if isinstance(values, list):
        iterable = list.__iter__(values)
    elif isinstance(values, tuple):
        iterable = tuple.__iter__(values)
    elif isinstance(values, (set, frozenset)):
        iterable = type(values).__iter__(values) \
            if type(values) in (set, frozenset) else \
            (set.__iter__(values) if isinstance(values, set)
             else frozenset.__iter__(values))
    else:
        iterable = values
    samples = []
    try:
        for value in iterable:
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
        if nums["min"] > nums["max"]:
            return None
        # series-check-b: fabricated std/median rode (std 999
        # over range 2, min==max with std 5, count-2 median
        # != mean). Sample std is bounded by the range
        # (Popoviciu, ddof=1) and count-2 shapes are exact.
        span = nums["max"] - nums["min"]
        if math.isfinite(span):
            bound = span / 2 * math.sqrt(count / (count - 1))
            if nums["std"] > bound * (1 + 1e-9) + 1e-12:
                return None
        for centre in (nums["median"], nums["mean"]):
            if centre < nums["min"] - 1e-12 * max(
                    1.0, abs(nums["min"])) \
                    or centre > nums["max"] + 1e-12 * max(
                        1.0, abs(nums["max"])):
                return None
        if count == 2:
            if abs(nums["median"] - nums["mean"]) > 1e-12 * max(
                    1.0, abs(nums["mean"])):
                return None
            if math.isfinite(span) and abs(
                    nums["std"] - span / math.sqrt(2)) > \
                    1e-9 * max(1.0, span):
                return None
        scale = max(1.0, abs(nums["sum"]))
        if abs(nums["sum"] - nums["mean"] * count) > 1e-9 * scale:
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
