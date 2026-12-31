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
import unicodedata
from typing import Any, Optional

from src.common.ledger_value import (
    ledger_flag_or_none,
    ledger_money_or_none,
    ledger_pricing_status_or_none,
)
from src.common.policy_value import flag_unless_exact_false as _flag_unless_exact_false
from src.common.policy_value import BINARY_FLAG_VALUES
blocked_flag = _flag_unless_exact_false  # sole authority: policy_value.flag_unless_exact_false (ci-other-cluster-a21)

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
    """Finite non-negative money/count, else None.

    -0.0 is the same money as 0.0, never a second spelling
    riding reports (economy-check-b)."""
    if isinstance(value, str):
        return None
    amount = ledger_money_or_none(value)
    return None if amount is None else amount + 0.0


def _shadow_fields(value: Any, known) -> Optional[dict]:
    """Verdict fields by exact or shadow spelling.

    A fullwidth ``unknown``/``action`` is that field, never
    an absent one hiding beside the exact spelling; an
    exact+shadow pair is a conflict and refuses whole
    (economy-check-b, delegating audit shadow judgement)."""
    from src.common.audit_value import _shadow_fields as judge
    return judge(value, known)


def _shadow_word(value: Any, words) -> Optional[str]:
    """Vocabulary word by canonical spelling, else None."""
    if type(value) is not str or len(value) > 512:
        return None
    word = unicodedata.normalize("NFKC", value).strip()
    return word if word in words else None


def _close(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=1e-9,
                        abs_tol=1e-9)


def cache_ratio_or_none(value: Any) -> Optional[float]:
    amount = economy_money_or_none(value)
    if amount is None or amount > MAX_CACHE_RATIO:
        return None
    return amount


def reservation_table_or_none(value: Any) -> Optional[dict]:
    """Tampered reservation table: {id: positive amount}."""
    if type(value) is not dict \
            or len(value) > MAX_RESERVATIONS:
        return None
    from src.common.budget_value import reservation_id_or_none
    table = {}
    for rid, amount in value.items():
        # One canonical reservation identity: fullwidth/NBSP
        # spellings were a second reservation beside the
        # first, homoglyph/filler/pure-punctuation/reserved
        # and split-secret ids rode the table, and evil
        # dict/str hooks forged entries (economy-check-b).
        # Identity judgement delegates to budget_value, the
        # same authority consume/release look ids up by.
        name = reservation_id_or_none(rid)
        if name is None or name in table:
            return None
        judged = economy_money_or_none(amount)
        if judged is None or judged <= 0:
            return None
        table[name] = judged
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
    # Reserve/consume invariants: consumed never passes
    # total and reservations never promise past the free
    # remainder; a tampered state past either is malformed,
    # never a negative-remaining report (economy-check-b).
    if judged_consumed > judged_total and not _close(
            judged_consumed, judged_total):
        return None
    reserved_sum = math.fsum(table.values())
    free = judged_total - judged_consumed
    if reserved_sum > free and not _close(reserved_sum, free):
        return None
    return judged_total, judged_consumed, table


def price_verdict_or_none(verdict: Any) -> Optional[dict]:
    """Price verdict refill judged, else None.

    Unknown must be a true bool matching its pricing
    status; a known cost is finite non-negative money;
    cache counts are finite non-negative (None stays None
    for the deferred conversion-error order)."""
    fields = _shadow_fields(verdict, {
        "unknown", "pricing_status", "cache_read",
        "cache_write"})
    if fields is None:
        return None
    unknown = ledger_flag_or_none(fields.get("unknown"))
    status = ledger_pricing_status_or_none(_shadow_word(
        fields.get("pricing_status"),
        ("priced", "unknown")) or "")
    if unknown is None or status is None:
        return None
    if unknown != (status == "unknown"):
        return None
    cache = {}
    for field in ("cache_read", "cache_write"):
        raw = fields.get(field)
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
    fields = _shadow_fields(verdict, {"action"})
    if fields is None:
        return None
    return _shadow_word(fields.get("action"), PLAN_ACTIONS)


def outcome_action_or_none(verdict: Any) -> Optional[str]:
    fields = _shadow_fields(verdict, {"action"})
    if fields is None:
        return None
    return _shadow_word(fields.get("action"), OUTCOME_ACTIONS)


def fact_type_name(value: Any) -> str:
    word = _shadow_word(value, FACT_TYPE_NAMES)
    return word if word is not None else "object"


def verdict_field(verdict: Any, field: str) -> Any:
    """One verdict field by exact/shadow spelling.

    Returns the _MISSING sentinel on a conflict or a
    non-dict verdict so callers fail closed instead of
    reading a hidden shadow value as absent."""
    if type(field) is not str:
        return _CONFLICT
    fields = _shadow_fields(verdict, {field})
    if fields is None:
        return _CONFLICT
    return fields.get(field, _MISSING)


class _EconomyMissing:
    pass


_MISSING = _EconomyMissing()
_CONFLICT = _EconomyMissing()


def budget_report_or_none(verdict: Any, total: float,
                          consumed: float, reserved: dict,
                          blocked: bool) -> Optional[dict]:
    """Budget report verdict reconciled with judged state.

    A fabricated verdict (remaining/reserved/total beside
    the real state, blocked flipped, shadow blocked
    hiding the flip) rode usage_report whole
    (economy-check-b); every number must reconcile."""
    from src.common.budget_value import decoded_number_or_none
    fields = _shadow_fields(verdict, {
        "total", "reserved", "consumed", "remaining",
        "reserved_count", "blocked"})
    if fields is None:
        return None
    count = fields.get("reserved_count")
    if type(count) is not int or count != len(reserved):
        return None
    judged = {}
    for field in ("total", "reserved", "consumed",
                  "remaining"):
        value = decoded_number_or_none(fields.get(field))
        if value is None or economy_money_or_none(value) is None:
            return None
        judged[field] = value + 0.0
    reserved_sum = math.fsum(reserved.values())
    if not (_close(judged["total"], total)
            and _close(judged["consumed"], consumed)
            and _close(judged["reserved"], reserved_sum)
            and _close(judged["remaining"],
                       total - consumed)):
        return None
    raw_blocked = fields.get("blocked")
    if type(raw_blocked) not in (int, float) \
            or raw_blocked not in BINARY_FLAG_VALUES \
            or bool(raw_blocked) is not blocked:
        return None
    judged["reserved_count"] = count
    judged["blocked"] = float(raw_blocked)
    return judged


def report_totals_consistent(model_count: Any,
                             known_count: Any,
                             complete: Any,
                             unknown_count: int,
                             expected_models: int) -> bool:
    """Count/complete reconciliation for report verdicts:
    fabricated counts and a complete flag beside unknown
    models rode ledger/usage reports (economy-check-b)."""
    return (type(model_count) is int
            and type(known_count) is int
            and type(complete) is bool
            and model_count == expected_models
            and known_count == expected_models - unknown_count
            and complete is (unknown_count == 0))


def finite_number_or_none(value: Any) -> Optional[float]:
    # Exact types only: evil int/float hooks forged the
    # number and a giant int crashed float() raw.
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    amount = float(value)
    return amount + 0.0 if math.isfinite(amount) else None
