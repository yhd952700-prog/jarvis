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


# Sole authority for the float-repr numeric probe the
# count/delivery/rate/ratio/size faces share
# (other-cluster-b10): their consolidated probe parsed
# unbounded text (a 200k-digit string, "nan", "1_000",
# non-ASCII digits all read as values) while this probe
# bounds before parsing. Faces alias it; judgement in TS.
numeric_fact = _fact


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


def decimal_of_int(value: int) -> str:
    """Exact int -> decimal string, chunked past the 4300-digit
    str(int) limit. Caller guarantees type(value) is int and a
    bounded bit_length; subclass hooks never run here."""
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    rest = -value if value < 0 else value
    chunks = []
    while rest:
        rest, chunk = divmod(rest, 10 ** 9)
        chunks.append(chunk)
    head = str(chunks.pop())
    return sign + head + "".join(f"{c:09d}" for c in reversed(chunks))


def amount_fact(value: Any) -> dict[str, Any]:
    """Numeric fact extraction (not judgement): kind + decimal
    string, sole authority for the CLI amount faces.

    Exact types only: an int/float subclass __str__/__repr__
    hook crashed extraction, and a giant int hit the 4300-digit
    str(int) limit (ci-other-cluster-a8). Oversized ints read
    bad, never an unbounded IPC payload."""
    if type(value) is bool:
        return {"kind": "bool", "value": "1" if value else "0"}
    if type(value) is int:
        if value.bit_length() > 4096:
            return {"kind": "bad", "value": ""}
        return {"kind": "int", "value": decimal_of_int(value)}
    if type(value) is float:
        return {"kind": "float", "value": repr(value)}
    return {"kind": "bad", "value": ""}
