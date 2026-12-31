"""Size boundary validation.

Single authority for "is this a usable size" at
input/config/storage boundaries is the TS core
``size.value``
(sidecar/src/size-value-judgement.ts,
dual-engine 328 batch A): a usable size is a
finite integer within ``[low, high]`` (default
ceiling 2^63-1). Bool is never a size. The
traps this kills: ``max(0, int(-1))`` turning a
negative body limit into 0 = "unlimited"
(fail-open), NaN caps whose comparisons are all
False so eviction never runs, inf crashing
``int()``, and a zero/negative entry cap
spinning an eviction loop forever. Limit caps
delegate here through ``limit_value``.

This module keeps probes only (value kind plus
float() repr string; bounds/default as exact
integer decimal strings, so the 2^63-1 ceiling
crosses IPC without double rounding; originals
never cross). Core unavailable reads fail
closed: None for bounded, the caller's safe
default otherwise, never a fabricated size.
Former Python judgement deleted.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

from typing import Any, Optional

#: SQLite INTEGER ceiling; a larger "size" cannot be stored or
#: summed downstream and is malformed by construction.
MAX_SIZE = 2**63 - 1


def _fact(value: Any):
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    if type(value) not in (int, float, str, Decimal, Fraction):
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _int_fact(value: Any):
    """Probe: exact integer decimal string for bounds/default.

    Bounds/default are typed int; a float bound truncates
    toward zero as ``int()`` did at the call sites.
    """
    return {"kind": "int", "value": str(int(value))}


def _judge(method: str, value: Any, **extra: Any) -> Optional[int]:
    from src.dual_engine.size_value_judgement import judge

    try:
        params = {"value": _fact(value)}
        params.update({k: _int_fact(v) for k, v in extra.items()})
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    size = verdict.get("size") if isinstance(
        verdict, dict) else None
    if isinstance(size, str):
        try:
            return int(size)
        except ValueError:
            return None
    return None


def bounded_size(
    value: Any, *, low: int = 0, high: int = MAX_SIZE
) -> Optional[int]:
    """Int size if finite and within ``[low, high]``, else None.

    Numeric strings convert (existing config/storage contract);
    float sizes truncate toward zero as ``int()`` did.
    """
    return _judge("bounded", value, low=low, high=high)


def size_or_default(
    value: Any, default: int, *,
    low: int = 0, high: int = MAX_SIZE,
) -> int:
    """Submitted/stored size if usable, else the safe ``default``.

    For limits where 0 means "unlimited", an invalid value must
    land on the default cap, never on 0.
    """
    size = _judge(
        "or_default", value, low=low, high=high, default=default)
    return int(default) if size is None else size


def clamped_size(
    value: Any, *, default: int,
    low: int = 0, high: int = MAX_SIZE,
) -> int:
    """Finite values clamp into ``[low, high]``; invalid -> ``default``.

    Unlike ``max(low, min(high, value))``, NaN/Inf/bool never
    silently become an endpoint or disable eviction.
    """
    size = _judge(
        "clamped", value, low=low, high=high, default=default)
    return int(default) if size is None else size
