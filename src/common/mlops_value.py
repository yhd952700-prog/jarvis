"""MLOps residual shape judgement sole authority (mlops-check).

Judges the Python-side shapes of the mlops faces not covered by
eval-check (experiment identity) or latency-check (monitoring
latency/SLA): experiment tracker, feature store, model registry,
and the lightweight experiment/trainer/feedback registry. Before
this, container names/tags rode into records (bare-string tags
widened to single characters), unhashable ids crashed lookups,
NaN/string/bool metrics poisoned comparisons, garbage stage/status
strings crashed ``.value`` reads, a parent cycle hung the run
hierarchy forever, feature validation accepted NaN/bool/string
numerics, and container metadata (sensitive fields riding) was
stored and echoed. This module only judges shapes, fail-closed;
identity judgement delegates to quality_value.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, Optional

from src.common.quality_value import identity_text

MAX_ITEMS = 1000
MAX_TEXT = 10000
MAX_DEPTH = 4
_SENSITIVE = ("token", "secret", "password", "passwd", "api_key",
              "apikey", "credential", "authorization", "private_key")


def identity(value: Any) -> str:
    """Real identity text or '' (containers never repr-ride)."""
    return identity_text(value)


def identity_or_raise(value: Any, name: str) -> str:
    text = identity_text(value)
    if not text:
        raise ValueError(f"{name} must be real text")
    return text


def lookup_key(value: Any) -> Optional[str]:
    """Judged lookup key or None (unhashable/garbage reads missing)."""
    return identity_text(value) or None


def text(value: Any, default: str = "") -> str:
    """Real text (bounded, surrogate-free) or the default."""
    if not isinstance(value, str) or len(value) > MAX_TEXT:
        return default
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return default
    return value


def text_list(value: Any) -> list:
    """Judged text list; a bare string is ONE item, never widened."""
    if value is None:
        return []
    if isinstance(value, str):
        raw = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        raw = list(value)
    else:
        return []
    out = []
    for item in raw:
        item_text = identity_text(item)
        if item_text and item_text not in out:
            out.append(item_text)
        if len(out) >= MAX_ITEMS:
            break
    return out


def enum_or_raise(value: Any, enum_cls: Any, name: str) -> Any:
    """Enum member, or a real value string naming one; else raise."""
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        for member in enum_cls:
            if member.value == value:
                return member
    raise ValueError(f"{name} must be a valid {enum_cls.__name__}")


def enum_or(value: Any, enum_cls: Any, default: Any) -> Any:
    try:
        return enum_or_raise(value, enum_cls, "value")
    except ValueError:
        return default


def enum_text(value: Any, enum_cls: Any) -> str:
    """Stored enum read: member/value-string -> value, else unknown."""
    member = enum_or(value, enum_cls, None)
    return member.value if member is not None else "unknown"


def finite_or_none(value: Any) -> Optional[float]:
    """Finite real number (never bool/string) or None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def metric_or_raise(value: Any, name: str = "metric value") -> float:
    number = finite_or_none(value)
    if number is None:
        raise ValueError(f"{name} must be a finite number")
    return number


def metric_map(value: Any) -> dict:
    """Judged metric map; non-mapping raises, garbage entries drop."""
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise TypeError("metrics must be a mapping")
    out = {}
    for key, item in value.items():
        key_text = identity_text(key)
        number = finite_or_none(item)
        if key_text and number is not None:
            out[key_text] = number
        if len(out) >= MAX_ITEMS:
            break
    return out


def _sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in _SENSITIVE)


def clean_value(value: Any, depth: int = 0) -> Any:
    """Bounded JSON-like copy, or the _DROP sentinel for garbage.

    Non-finite numbers, container keys, surrogate text, sensitive
    keys and over-deep/over-wide containers never store or echo.
    """
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value if finite_or_none(value) is not None else _DROP
    if isinstance(value, str):
        cleaned = text(value, "\x00drop")
        return cleaned if cleaned != "\x00drop" else _DROP
    if depth >= MAX_DEPTH:
        return _DROP
    if isinstance(value, Mapping):
        out = {}
        for key, item in value.items():
            key_text = identity_text(key)
            if not key_text or _sensitive_key(key_text):
                continue
            cleaned = clean_value(item, depth + 1)
            if cleaned is not _DROP:
                out[key_text] = cleaned
            if len(out) >= MAX_ITEMS:
                break
        return out
    if isinstance(value, (list, tuple)):
        out = []
        for item in value[:MAX_ITEMS]:
            cleaned = clean_value(item, depth + 1)
            if cleaned is not _DROP:
                out.append(cleaned)
        return out
    return _DROP


class _MlopsDrop:
    pass


_DROP = _MlopsDrop()


def params_map(value: Any) -> dict:
    """Judged params/metadata map; non-mapping raises."""
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise TypeError("params must be a mapping")
    cleaned = clean_value(dict(value))
    return cleaned if isinstance(cleaned, dict) else {}


def step_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if value < 0 or value > 10 ** 9:
        raise ValueError(f"{name} out of range")
    return value


def count_or(value: Any, default: int, *, maximum: int = 10 ** 7) -> int:
    """Real int count in [0, maximum], else the default."""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return value if 0 <= value <= maximum else default


def valid_range(value: Any) -> Optional[tuple]:
    """Finite (low, high) with low <= high, else None."""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    low = finite_or_none(value[0])
    high = finite_or_none(value[1])
    if low is None or high is None:
        return None
    return (min(low, high), max(low, high))


def shape_list(value: Any) -> Optional[list]:
    if value is None:
        return None
    if not isinstance(value, (list, tuple)):
        return None
    out = []
    for item in value[:32]:
        if isinstance(item, bool) or not isinstance(item, int) \
                or item < -1 or item > 10 ** 9:
            return None
        out.append(item)
    return out
