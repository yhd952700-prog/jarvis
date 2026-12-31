"""Rate boundary validation (rate-sweep 2026-12-26).

Single authority for "is this a usable rate" at
input/config/storage boundaries: actions per
window, requests per minute/hour, samples per
second. Int rates delegate to the size TS core
(``size.value``); the rate window and sample-rate
band judgements are the TS core ``rate.value``
(sidecar/src/rate-value-judgement.ts, dual-engine
334 batch A). The traps this kills: a NaN
per-minute limit whose ``> 0`` check is False so
throttling silently disables itself, an Inf/NaN
action cap whose ``len >= cap`` is never True, a
negative or zero rate window that prunes every
attempt and makes the rate unlimited, and a
zero/negative/huge sample rate crashing division
or allocating an unbounded tail buffer. Invalid
rates land on the caller's shipped default, never
on unlimited; explicit 0 stays an opt-out only
where the caller passes ``low=0`` because 0
already meant "disabled" there. Rate-limit
counting itself stays with ``rate_counting``.

This module keeps probes only (value kind plus
float() repr string; bounds/default as repr
strings; originals never cross). Core unavailable
reads fail closed to the caller's shipped
default. Former Python window/sample judgement
deleted.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

from typing import Any, Optional

from .size_value import bounded_size, clamped_size, size_or_default

#: Sample-rate band for voice surfaces: below 1kHz is not audio,
#: above 384kHz is malformed by construction for this product.
#: The band verdict itself lives in the TS core.
MIN_SAMPLE_RATE = 1000
MAX_SAMPLE_RATE = 384000
DEFAULT_SAMPLE_RATE = 16000


def bounded_rate(
    value: Any, *, low: int = 0, high: int = 1000000
) -> Optional[int]:
    """Int rate if finite and within ``[low, high]``, else None.

    Numeric strings convert (existing config/storage contract);
    bool is never a rate.
    """
    return bounded_size(value, low=low, high=high)


def rate_or_default(
    value: Any, default: int, *, low: int = 0, high: int = 1000000
) -> int:
    """Submitted/stored rate if usable, else the shipped ``default``.

    For limits where 0 means "disabled", an invalid value must land
    on the default cap, never silently on 0.
    """
    return size_or_default(value, default, low=low, high=high)


def clamped_rate(
    value: Any, *, default: int, low: int = 0, high: int = 1000000
) -> int:
    """Finite rates clamp into ``[low, high]``; invalid -> ``default``."""
    return clamped_size(value, default=default, low=low, high=high)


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


def _judge(method: str, params: dict) -> Optional[str]:
    from src.dual_engine.rate_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    rate = verdict.get("rate") if isinstance(verdict, dict) else None
    return rate if isinstance(rate, str) else None


def rate_window_or_default(
    value: Any, default: float, *, low: float = 0.1, high: float = 86400.0
) -> float:
    """Rate window in seconds if finite and in range, else ``default``.

    A negative/zero window prunes every recorded attempt, which is
    an unlimited rate; NaN never prunes and wedges the limiter shut.
    Neither may enter.
    """
    rate = _judge("window", {
        "value": _fact(value), "low": _fact(low),
        "high": _fact(high), "default": _fact(default)})
    if rate is None:
        return float(default)
    try:
        return float(rate)
    except ValueError:
        return float(default)


def sample_rate_or_default(
    value: Any, default: int = DEFAULT_SAMPLE_RATE
) -> int:
    """Audio sample rate if usable, else the shipped default."""
    rate = _judge("sample_rate", {
        "value": _fact(value), "default": _fact(default)})
    if rate is None:
        return int(default)
    try:
        return int(rate)
    except ValueError:
        return int(default)
