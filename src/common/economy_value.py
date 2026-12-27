"""Economy residual shape judgement (economy check 2026-12-27).

Single authority for the economy adapter's tampered-state
and verdict-refill faces.  The TS economy core judges the
arithmetic; this module judges what Python may trust back:
a tampered reservation table credited the budget on
consume (negative amount), a ``"false"`` blocked flag read
unblocked, garbage execute actions fell through to a real
charge, negative/NaN verdict costs and cache counts
poisoned the usage aggregate, subclass fakes composed as
real engines, and conversion/verdict error text rode the
caller's secret input back out.  Money/status/flag shapes
delegate to ledger_value, amounts to budget_value and the
price table to usage_value -- no second copies.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.ledger_value import (
    ledger_flag_or_none,
    ledger_money_or_none,
    ledger_pricing_status_or_none,
)

#: Cache ratios the TS core can emit (read <= 1, write
#: 1.25 today); anything past this is not a ratio verdict.
MAX_CACHE_RATIO = 10.0
MAX_RESERVATIONS = 100000

PLAN_ACTIONS = ("blocked", "estimate", "unknown_price",
                "reserve")
OUTCOME_ACTIONS = ("consume", "over_budget")
#: Verdict error type names the TS core can emit; anything
#: else is not echoed into the raised TypeError.
FACT_TYPE_NAMES = frozenset({
    "bool", "int", "float", "str", "list", "dict", "tuple",
    "set", "frozenset", "bytes", "bytearray", "NoneType",
    "Decimal", "Fraction", "complex", "object", "?",
})


def economy_money_or_none(value: Any) -> Optional[float]:
    """Finite non-negative money/count, else None."""
    if isinstance(value, str):
        return None
    return ledger_money_or_none(value)


def cache_ratio_or_none(value: Any) -> Optional[float]:
    amount = economy_money_or_none(value)
    if amount is None or amount > MAX_CACHE_RATIO:
        return None
    return amount


def blocked_flag(value: Any) -> bool:
    """Only a true False unblocks; garbage stays frozen."""
    return value is not False


def reservation_table_or_none(value: Any) -> Optional[dict]:
    """Tampered reservation table: {id: positive amount}."""
    if not isinstance(value, dict) \
            or len(value) > MAX_RESERVATIONS:
        return None
    table = {}
    for rid, amount in value.items():
        if not isinstance(rid, str) or not rid \
                or len(rid) > 512:
            return None
        judged = economy_money_or_none(amount)
        if judged is None or judged <= 0:
            return None
        table[rid] = judged
    return table


def budget_state_or_none(total: Any, consumed: Any,
                         reserved: Any) -> Optional[tuple]:
    """(total, consumed, reserved table) judged, else None."""
    judged_total = economy_money_or_none(total)
    judged_consumed = economy_money_or_none(consumed)
    table = reservation_table_or_none(reserved)
    if judged_total is None or judged_consumed is None \
            or table is None:
        return None
    return judged_total, judged_consumed, table


def price_verdict_or_none(verdict: Any) -> Optional[dict]:
    """Price verdict refill judged, else None.

    Unknown must be a true bool matching its pricing
    status; a known cost is finite non-negative money;
    cache counts are finite non-negative (None stays None
    for the deferred conversion-error order)."""
    if not isinstance(verdict, dict):
        return None
    unknown = ledger_flag_or_none(verdict.get("unknown"))
    status = ledger_pricing_status_or_none(
        verdict.get("pricing_status"))
    if unknown is None or status is None:
        return None
    if unknown != (status == "unknown"):
        return None
    cache = {}
    for field in ("cache_read", "cache_write"):
        raw = verdict.get(field)
        if raw is None:
            cache[field] = None
            continue
        judged = economy_money_or_none(raw)
        if judged is None:
            return None
        cache[field] = judged
    return {"unknown": unknown, "pricing_status": status,
            **cache}


def plan_action_or_none(verdict: Any) -> Optional[str]:
    if not isinstance(verdict, dict):
        return None
    action = verdict.get("action")
    return action if action in PLAN_ACTIONS else None


def outcome_action_or_none(verdict: Any) -> Optional[str]:
    if not isinstance(verdict, dict):
        return None
    action = verdict.get("action")
    return action if action in OUTCOME_ACTIONS else None


def fact_type_name(value: Any) -> str:
    return value if value in FACT_TYPE_NAMES else "object"


def finite_number_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    amount = float(value)
    return amount if math.isfinite(amount) else None
