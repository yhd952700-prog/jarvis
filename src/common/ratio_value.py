"""Ratio boundary validation.

Single authority for "is this a usable ratio" at
input/storage boundaries is the TS core
``ratio.value`` (sidecar/src/ratio-value-judgement.ts,
dual-engine 326 batch A): a unit ratio is finite
and in ``[0, 1]``; a percent is finite and in
``[0, 100]``. Bool is never a ratio, and
percent-shaped values (``80`` meaning 80%) are
rejected where a unit ratio is required instead
of silently becoming a threshold that can never
fire -- or, after clamping, one that always does.
The clamp matters: ``max(0.0, min(1.0, nan))``
returns ``1.0`` in Python, so a NaN trust score
used to clamp to *maximum* trust; non-finite
values fall back to the caller's safe default,
only finite out-of-range values clamp.

This module keeps probes only (value kind plus
float() conversion to repr strings for value,
bounds and default, so exact IEEE doubles cross
IPC as text; originals never cross). Core
unavailable reads fail closed: None for bounded
forms, the caller's safe default otherwise,
never a fabricated ratio. Former Python
judgement deleted.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

from typing import Any, Optional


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


def _judge(method: str, value: Any, **extra: Any) -> Optional[float]:
    from src.dual_engine.ratio_value_judgement import judge

    params = {"value": _fact(value)}
    params.update({k: _fact(v) for k, v in extra.items()})
    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    ratio = verdict.get("ratio") if isinstance(
        verdict, dict) else None
    if isinstance(ratio, str):
        try:
            return float(ratio)
        except ValueError:
            return None
    return None


def bounded_ratio(
    value: Any, *, low: float = 0.0, high: float = 1.0
) -> Optional[float]:
    """Float ratio if finite and within ``[low, high]``, else None.

    Numeric strings convert (existing setter/storage contract).
    """
    return _judge("bounded", value, low=low, high=high)


def unit_ratio(value: Any) -> Optional[float]:
    """Unit ratio in ``[0, 1]`` or None (percent values rejected)."""
    return bounded_ratio(value, low=0.0, high=1.0)


def percent_value(value: Any) -> Optional[float]:
    """Percent in ``[0, 100]`` or None."""
    return bounded_ratio(value, low=0.0, high=100.0)


def ratio_or_default(
    value: Any, default: float, *, low: float = 0.0, high: float = 1.0
) -> float:
    """Stored ratio if usable, else the safe ``default``."""
    ratio = _judge(
        "or_default", value, low=low, high=high, default=default)
    return default if ratio is None else ratio


def clamped_unit_ratio(value: Any, *, default: float = 0.0) -> float:
    """Finite values clamp into ``[0, 1]``; invalid -> ``default``.

    Unlike ``max(0.0, min(1.0, value))``, NaN/Inf/bool never
    become 1.0.
    """
    ratio = _judge("clamped", value, default=default)
    return default if ratio is None else ratio
