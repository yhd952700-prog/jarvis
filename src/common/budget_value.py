"""Budget shape judgement (budget check 2026-12-26).

Single authority for the employee/task spend gate shapes
in ``src/ai/budget.py`` (threshold verdicts stay with the
Paperclip ``budget_policy`` engine; this module only
judges shapes).  Probes before the fix: a stored task
policy of ``"garbage"`` crashed the task hard gate with
TypeError (the employee side already had a safe-policy
read, the task side did not); a release grant of
``extra_cost=1e308`` was persisted and then crashed every
later evaluation, and a stored release expiring in ten
years with ``extra_calls=10**30`` crashed the summary;
grants accepted bool ``True`` as $1, truncated
``extra_calls=1.9``, str()-ified a list reason and raised
bare ValueError on ``"abc"``; ``cost_limit=10**400`` and
``warn_ratio=10**400`` OverflowError'd instead of reading
as invalid budget parameters; ``enabled="maybe"``
silently enabled.

Write faces raise ValueError (the caller maps it to its
BudgetError/400); stored faces cap or skip garbage so a
hand-edited row can neither crash the gate nor lift it
forever.  Caps mirror the existing policy caps: cost
1e9, calls 1e9, tokens 1e12, release window 720 hours.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, Optional

MAX_BUDGET_COST = 1e9
MAX_BUDGET_CALLS = 1_000_000_000
MAX_BUDGET_TOKENS = 1_000_000_000_000
MAX_RELEASE_HOURS = 720.0
MAX_TASK_ID_CHARS = 256
MAX_RELEASE_REASON_CHARS = 200
BUDGET_PERIODS = ("day", "week", "month")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def limit_int_or_none(value: Any, maximum: int) -> Optional[int]:
    """Optional count limit: None/"" is explicit unlimited.

    Raises ValueError on garbage (bool, non-integer float,
    non-numeric, negative, over maximum, huge int).
    """
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("boolean is not a count limit")
    if isinstance(value, float) and (
            not math.isfinite(value) or not value.is_integer()):
        raise ValueError("count limit must be an integer")
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("count limit must be an integer") from exc
    if isinstance(value, str) and value.strip() != str(number):
        # "1.5"/"0x10" already failed int(); "+5"/" 5 " are
        # the existing numeric-string setter contract.
        try:
            if int(value.strip()) != number:
                raise ValueError("count limit must be an integer")
        except ValueError as exc:
            raise ValueError("count limit must be an integer") from exc
    if number < 0 or number > maximum:
        raise ValueError("count limit out of range")
    return number


def cost_limit_or_none(value: Any) -> Optional[float]:
    """Optional cost limit in [0, 1e9]; None/"" unlimited.

    Raises ValueError on garbage, including huge ints
    whose float() OverflowErrors (10**400) and NaN/Inf
    spellings that would never trigger the cap.
    """
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("boolean is not a cost limit")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("cost limit must be a number") from exc
    if not math.isfinite(number) or number < 0 or number > MAX_BUDGET_COST:
        raise ValueError("cost limit out of range")
    return round(number, 6)


def warn_ratio_or_none(value: Any) -> Optional[float]:
    """Warn ratio strictly inside (0, 1); None/"" unset."""
    if value is None or value == "":
        return None
    if not _is_number(value) and not isinstance(value, str):
        raise ValueError("warn ratio must be a number")
    try:
        ratio = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("warn ratio must be a number") from exc
    if not 0 < ratio < 1:
        raise ValueError("warn ratio must be inside (0, 1)")
    return ratio


def period_or_none(value: Any) -> Optional[str]:
    """day/week/month, case/space normalised, else None."""
    if not isinstance(value, str):
        return None
    period = unicodedata.normalize("NFC", value.strip().lower())
    return period if period in BUDGET_PERIODS else None


def task_id_or_none(value: Any) -> Optional[str]:
    """Single-line task id within cap, else None.

    A list id used to str()-ify into a repr key and an
    empty id evaluated the default cap and passed the
    hard gate; both are invalid shapes now.
    """
    if not isinstance(value, str):
        return None
    tid = unicodedata.normalize("NFC", value.strip())
    if not tid or len(tid) > MAX_TASK_ID_CHARS:
        return None
    if any(unicodedata.category(ch).startswith("C") for ch in tid):
        return None
    return tid


def release_grant(extra_cost: Any, extra_calls: Any,
                  extra_tokens: Any, hours: Any,
                  reason: Any) -> Dict[str, Any]:
    """Judged release grant fields or ValueError.

    Strict numbers only: bool is not $1, 1.9 calls is not
    1 call, "5" is not a measured grant, and 1e308 is not
    a release -- it persisted and crashed every later
    evaluation.  Reason is text, single-line, capped.
    """
    if not _is_number(extra_cost):
        raise ValueError("extra_cost must be a number")
    try:
        cost = float(extra_cost)
    except OverflowError as exc:
        raise ValueError("extra_cost out of range") from exc
    if not math.isfinite(cost) or cost < 0 or cost > MAX_BUDGET_COST:
        raise ValueError("extra_cost out of range")
    if not _is_number(extra_calls) or not _is_number(extra_tokens):
        raise ValueError("extra_calls/extra_tokens must be counts")
    calls = limit_int_or_none(extra_calls, MAX_BUDGET_CALLS)
    tokens = limit_int_or_none(extra_tokens, MAX_BUDGET_TOKENS)
    if calls is None or tokens is None:
        raise ValueError("extra_calls/extra_tokens must be counts")
    if isinstance(extra_calls, float) and not extra_calls.is_integer():
        raise ValueError("extra_calls must be an integer")
    if isinstance(extra_tokens, float) and not extra_tokens.is_integer():
        raise ValueError("extra_tokens must be an integer")
    if not _is_number(hours):
        raise ValueError("hours must be a number")
    try:
        span = float(hours)
    except OverflowError as exc:
        raise ValueError("hours out of range") from exc
    if not math.isfinite(span) or not 0 < span <= MAX_RELEASE_HOURS:
        raise ValueError("hours out of range")
    if not (cost or calls or tokens):
        raise ValueError("release must grant something")
    if reason is None:
        text = ""
    elif isinstance(reason, str):
        text = " ".join(reason.split())[:MAX_RELEASE_REASON_CHARS]
    else:
        raise ValueError("reason must be text")
    return {"extra_cost": round(cost, 6), "extra_calls": calls,
            "extra_tokens": tokens, "hours": span, "reason": text}


def stored_release_extra(releases: Any) -> Dict[str, float]:
    """Capped extra sums from stored active releases.

    Each stored extra is judged and capped at the policy
    caps and the sum is capped too, so a hand-edited
    1e308/10**30 row cannot crash evaluation or lift the
    gate past every legal limit.  Non-finite/negative/
    non-numeric extras contribute nothing.
    """
    from .money_amount import finite_nonnegative

    totals = {"extra_calls": 0.0, "extra_tokens": 0.0, "extra_cost": 0.0}
    caps = {"extra_calls": float(MAX_BUDGET_CALLS),
            "extra_tokens": float(MAX_BUDGET_TOKENS),
            "extra_cost": MAX_BUDGET_COST}
    if not isinstance(releases, (list, tuple)):
        return totals
    for row in releases:
        if not isinstance(row, dict):
            continue
        for key in totals:
            amount = finite_nonnegative(row.get(key))
            if amount is None:
                continue
            totals[key] = min(caps[key], totals[key] + min(amount, caps[key]))
    return totals
