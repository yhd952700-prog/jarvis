"""Money amount boundary validation.

Single authority for "is this a usable money amount"
at input/storage boundaries is the TS core
``money.amount`` (sidecar/src/money-amount-judgement.ts,
dual-engine 325 batch A): finite, non-negative (or
strictly positive), never bool/None/malformed. NaN
comparisons are all False, so a bare ``value < 0``
check lets NaN/Inf caps and prices through -- a NaN
cap never triggers, an Inf price poisons every cost
total. Judgement (over/under limit) stays with the
TS budget/economy cores; this only decides whether a
stored or submitted amount may enter those cores.

This module keeps probes only (value kind plus
float() conversion to a repr string, so the exact
IEEE double crosses IPC as text; original values
never cross). Core unavailable reads as no usable
amount (fail closed), never a fabricated amount.
Former Python judgement deleted.
"""
from __future__ import annotations

from typing import Any, Optional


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


def _judge(method: str, value: Any) -> Optional[float]:
    from src.dual_engine.money_amount_judgement import judge

    try:
        verdict = judge(method, "global_legacy",
                        {"value": _fact(value)})
    except Exception:
        return None
    amount = verdict.get("amount") if isinstance(
        verdict, dict) else None
    if amount is None:
        return None
    if isinstance(amount, str):
        try:
            return float(amount)
        except ValueError:
            return None
    return None


def finite_nonnegative(value: Any) -> Optional[float]:
    """Float amount if finite and >= 0, else None.

    Numeric strings convert (existing setter contract);
    bool is not money.
    """
    return _judge("finite_nonnegative", value)


def finite_positive(value: Any) -> Optional[float]:
    """Float amount if finite and > 0, else None."""
    return _judge("finite_positive", value)
