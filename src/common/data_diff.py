"""Data diff single exit, backed by deepdiff (MIT).

deepdiff is the sole authority for structural diff of nested
dict/list/scalar data (config, records, snapshots); callers must
not hand-roll recursive comparison. Fail-closed: uncomparable
input returns None, never raises. Result is normalised to plain
dict/list/scalar so callers can serialise it.
"""
from __future__ import annotations

from typing import Any

from deepdiff import DeepDiff

__all__ = ["diff_values", "values_equal"]

_SCALARS = (str, int, float, bool, type(None))


def _normalise(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _normalise(v) for k, v in value.items()}
    if isinstance(value, (set, frozenset)):
        return sorted((_normalise(v) for v in value), key=repr)
    if isinstance(value, (list, tuple)):
        return [_normalise(v) for v in value]
    if isinstance(value, type):
        return value.__name__
    if hasattr(value, "__iter__") and not isinstance(value, (str, bytes)):
        return [_normalise(v) for v in value]
    if isinstance(value, _SCALARS):
        return value
    return repr(value)


def diff_values(old: Any, new: Any, *, ignore_order: bool = False) -> dict | None:
    try:
        result = DeepDiff(old, new, ignore_order=ignore_order)
    except Exception:
        return None
    return _normalise(dict(result))


def values_equal(old: Any, new: Any, *, ignore_order: bool = False) -> bool | None:
    diff = diff_values(old, new, ignore_order=ignore_order)
    if diff is None:
        return None
    return diff == {}
