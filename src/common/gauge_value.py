"""Gauge shape sole authority (gauge-check 20261227).

Residual gauge surfaces after metrics-check: reliability Gauge
inc/dec accepted negative deltas (inc(-3) silently decremented),
finite deltas could overflow the gauge to inf, garbage values were
repr()-ed into error text (secret riding), and the provider
active-requests gauge could go negative (exit without enter,
double exit, provider mutated between enter/exit) or crash on a
tampered start_time. Judgement only; storage stays with
prometheus_client.
"""
from __future__ import annotations

import math
from typing import Any, Optional


def finite_number(value: Any, what: str) -> float:
    """Finite real number; garbage raises neutrally (no repr)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{what} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{what} must be a finite number")
    return number


def delta(value: Any, what: str) -> float:
    """Gauge inc/dec amount: finite and non-negative only."""
    number = finite_number(value, what)
    if number < 0:
        raise ValueError(f"{what} must not be negative")
    return number


def stepped(current: Any, amount: float, sign: int, what: str) -> float:
    """Result of current +/- amount; overflow to inf is rejected
    before the gauge is touched, so it never reads inf."""
    base = finite_number(current, what)
    result = base + sign * amount
    if not math.isfinite(result):
        raise ValueError(f"{what} would overflow")
    return result


def start_time_or_none(value: Any) -> Optional[float]:
    """Finite epoch start; tampered/garbage reads no start."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None
