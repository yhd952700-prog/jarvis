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

import math
import re
from decimal import Decimal
from fractions import Fraction
from typing import Any, Optional

# Exact ASCII numeric text only: float() also accepts
# underscores and non-ASCII digits, which must not
# impersonate a stored amount. Bounded before parsing
# so a huge digit string is never scanned whole.
_NUMERIC_TEXT = re.compile(
    r"^[ \t\r\n]*[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
    r"(?:[eE][+-]?[0-9]+)?[ \t\r\n]*$")
_MAX_TEXT = 64


def _fact(value: Any):
    """Probe: kind + float() repr string; verdict in TS.

    Exact types only (money-check 2026-12-27): a float/
    int/str subclass or duck object ran its __float__
    hook and fabricated an amount (1.0 read as 999).
    Numeric strings keep the existing setter contract
    but only as bounded ASCII numeric text.
    """
    if value is None:
        return {"kind": "none", "value": None}
    if type(value) is bool:
        return {"kind": "bool", "value": None}
    if type(value) is int:
        if value.bit_length() > 1024:
            return {"kind": "invalid", "value": None}
    elif type(value) is float:
        pass
    elif type(value) is str:
        if len(value) > _MAX_TEXT or not _NUMERIC_TEXT.match(value):
            return {"kind": "invalid", "value": None}
    elif type(value) is Decimal:
        if not value.is_finite() or len(value.as_tuple().digits) > 64 \
                or abs(value.adjusted()) > 400:
            return {"kind": "invalid", "value": None}
    elif type(value) is Fraction:
        if value.numerator.bit_length() > 4096 \
                or value.denominator.bit_length() > 4096:
            return {"kind": "invalid", "value": None}
    else:
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _judge(method: str, value: Any) -> Optional[float]:
    from src.dual_engine.money_amount_judgement import judge

    fact = _fact(value)
    try:
        verdict = judge(method, "global_legacy",
                        {"value": fact})
    except Exception:
        return None
    # Verdict reconciliation (money-check 2026-12-27):
    # a tampered verdict amount "nan"/"inf"/"-5"/"999"
    # was returned verbatim. Only an exact dict whose
    # exact bounded amount equals the probed value and
    # satisfies the method sign may pass.
    if type(verdict) is not dict:
        return None
    amount = verdict.get("amount")
    if amount is None:
        return None
    if type(amount) is not str or len(amount) > _MAX_TEXT \
            or not _NUMERIC_TEXT.match(amount) \
            or fact["kind"] != "value":
        return None
    try:
        result = float(amount)
        probed = float(fact["value"])
    except ValueError:
        return None
    if not math.isfinite(result) or result != probed \
            or math.copysign(1.0, result) != math.copysign(1.0, probed):
        return None
    if method == "finite_positive" and result <= 0:
        return None
    if method == "finite_nonnegative" and result < 0:
        return None
    return result


def finite_nonnegative(value: Any) -> Optional[float]:
    """Float amount if finite and >= 0, else None.

    Numeric strings convert (existing setter contract);
    bool is not money.
    """
    return _judge("finite_nonnegative", value)


def finite_positive(value: Any) -> Optional[float]:
    """Float amount if finite and > 0, else None."""
    return _judge("finite_positive", value)
