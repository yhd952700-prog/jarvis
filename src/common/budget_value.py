"""Budget shape judgement (budget check 2026-12-26,
dual341 A numeric verdicts to TS).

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

Numeric verdicts live in the TS core ``budget.value``
(sidecar/src/budget-value-judgement.ts); this module
keeps probes only (kind plus int/float repr; no policy
text crosses IPC) and the period/task-id/reason text
shapes.  Write faces raise ValueError (the caller maps
it to its BudgetError/400); stored faces cap or skip
garbage so a hand-edited row can neither crash the gate
nor lift it forever.  Core unavailable fails closed:
write faces raise (never read unlimited), stored extras
read zero.  Caps mirror the existing policy caps: cost
1e9, calls 1e9, tokens 1e12, release window 720 hours.
Former Python numeric verdicts deleted.
"""
from __future__ import annotations

import math
import unicodedata
from decimal import Decimal
from fractions import Fraction
from typing import Any, Dict, Optional

MAX_BUDGET_COST = 1e9
MAX_BUDGET_CALLS = 1_000_000_000
MAX_BUDGET_TOKENS = 1_000_000_000_000
MAX_RELEASE_HOURS = 720.0
MAX_TASK_ID_CHARS = 256
MAX_RELEASE_REASON_CHARS = 200
BUDGET_PERIODS = ("day", "week", "month")
MAX_TEXT_INPUT_CHARS = 16_384
MAX_FACT_TEXT_CHARS = 128


def _secret_shaped(text: str) -> bool:
    from src.common.session_value import secret_shaped_text

    return secret_shaped_text(text)


def _unsafe_text(text: str) -> bool:
    return any(unicodedata.category(ch)[0] == "C"
               or unicodedata.category(ch) in ("Zl", "Zp")
               for ch in text)


def _judged_cap(value: Any, ceiling: int) -> Optional[int]:
    if type(value) is not int or not 1 <= value <= ceiling:
        return None
    return value


def _int_fact(value: Any):
    if type(value) is int and value.bit_length() > 63:
        return "overflow_neg" if value < 0 else "overflow_pos"
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if number.bit_length() > 63:
        return "overflow_neg" if number < 0 else "overflow_pos"
    return str(number)


def _float_fact(value: Any):
    try:
        return repr(float(value))
    except OverflowError:
        return "overflow"
    except (TypeError, ValueError):
        return None


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr; verdict in TS.

    Exact types only (budget-check-g): str/int/float
    subclasses forged facts through strip/int/float hooks
    and arbitrary int()/float()-able objects ran hooks in
    judgement.  Exact Decimal/Fraction keep the old
    limit/cost contract kind, bounded so a huge exponent
    cannot materialise a giant int.
    """
    invalid = {"kind": "invalid", "int": None, "float": None}
    if value is None:
        return {"kind": "none", "int": None, "float": None}
    if type(value) is bool:
        return {"kind": "bool", "int": None, "float": None}
    if type(value) is str:
        if value == "":
            return {"kind": "empty", "int": None, "float": None}
        if len(value) > MAX_FACT_TEXT_CHARS:
            return {"kind": "str", "int": None, "float": None}
        return {"kind": "str", "int": _int_fact(value),
                "float": _float_fact(value)}
    if type(value) is int:
        return {"kind": "int", "int": _int_fact(value),
                "float": _float_fact(value)}
    if type(value) is float:
        return {"kind": "float", "int": None,
                "float": repr(value)}
    if type(value) is Decimal:
        if not value.is_finite() or abs(value.adjusted()) > 18:
            if value.is_nan() or value.is_infinite():
                return {"kind": "other", "int": None,
                        "float": _float_fact(value)}
            return invalid
    elif type(value) is Fraction:
        if value.numerator.bit_length() > 63 or \
                value.denominator.bit_length() > 63:
            return invalid
    else:
        return invalid
    return {"kind": "other", "int": _int_fact(value),
            "float": _float_fact(value)}


def _judge(method: str, params: dict):
    from src.dual_engine.budget_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if type(verdict) is dict else None


def _optional(method: str, params: dict, message: str):
    verdict = _judge(method, params)
    if not verdict or verdict.get("ok") is not True:
        raise ValueError(message)
    raw = verdict.get("value")
    if raw is None:
        return None
    if type(raw) is not str or len(raw) > 64:
        raise ValueError(message)
    return raw


def limit_int_or_none(value: Any, maximum: int) -> Optional[int]:
    """Optional count limit: None/"" is explicit unlimited.

    Raises ValueError on garbage (bool, non-integer float,
    non-numeric, negative, over maximum, huge int).
    """
    cap = _judged_cap(maximum, MAX_BUDGET_TOKENS)
    if cap is None:
        raise ValueError("count limit must be an integer in range")
    raw = _optional("limit_int", {
        "value": _fact(value), "maximum": str(cap)},
        "count limit must be an integer in range")
    if raw is None:
        return None
    number = int(raw)
    if not 0 <= number <= cap:
        raise ValueError("count limit must be an integer in range")
    return number


def cost_limit_or_none(value: Any) -> Optional[float]:
    """Optional cost limit in [0, 1e9]; None/"" unlimited.

    Raises ValueError on garbage, including huge ints
    whose float() OverflowErrors (10**400) and NaN/Inf
    spellings that would never trigger the cap.
    """
    raw = _optional("cost_limit", {"value": _fact(value)},
                    "cost limit must be a number in range")
    if raw is None:
        return None
    number = float(raw)
    if not math.isfinite(number) or not 0 <= number <= MAX_BUDGET_COST:
        raise ValueError("cost limit must be a number in range")
    return number


def warn_ratio_or_none(value: Any) -> Optional[float]:
    """Warn ratio strictly inside (0, 1); None/"" unset."""
    raw = _optional("warn_ratio", {"value": _fact(value)},
                    "warn ratio must be inside (0, 1)")
    if raw is None:
        return None
    number = float(raw)
    if not 0 < number < 1:
        raise ValueError("warn ratio must be inside (0, 1)")
    return number


def period_or_none(value: Any) -> Optional[str]:
    """day/week/month, case/space normalised, else None."""
    if type(value) is not str or len(value) > 64:
        return None
    period = unicodedata.normalize("NFC", value.strip().lower())
    return period if period in BUDGET_PERIODS else None


def task_id_or_none(value: Any) -> Optional[str]:
    """Single-line task id within cap, else None.

    A list id used to str()-ify into a repr key and an
    empty id evaluated the default cap and passed the
    hard gate; both are invalid shapes now.  Exact str
    only and secret-shaped ids are refused
    (budget-check-g: subclasses forged ids, secret ids
    rode stored views).
    """
    if type(value) is not str or len(value) > 4096:
        return None
    tid = unicodedata.normalize("NFC", value.strip())
    if not tid or len(tid) > MAX_TASK_ID_CHARS:
        return None
    if _unsafe_text(tid) or _secret_shaped(tid):
        return None
    return tid


def id_or_none(value: Any) -> Optional[str]:
    """Single-line identity (agent/space) within cap.

    Empty/None reads "" (unbound); containers and other
    non-text read None -- a dict agent_id used to
    str()-ify into a repr key (secret included) that
    was stored and echoed (budget check 2026-12-27).
    """
    if value is None:
        return ""
    if type(value) is not str or len(value) > 4096:
        return None
    if not value.strip():
        return ""
    return task_id_or_none(value)


def _clean_text(value: Any, maximum: int) -> Optional[str]:
    cap = _judged_cap(maximum, 10_000)
    if cap is None or type(value) is not str:
        return None
    if len(value) > MAX_TEXT_INPUT_CHARS:
        return None
    text = " ".join(value.split())
    if _unsafe_text(text) or _secret_shaped(text):
        return None
    return text[:cap]


def text_or_empty(value: Any, maximum: int = 128) -> str:
    """Stored display text: judged single-line or ""."""
    return _clean_text(value, maximum) or ""


def release_grant(extra_cost: Any, extra_calls: Any,
                  extra_tokens: Any, hours: Any,
                  reason: Any) -> Dict[str, Any]:
    """Judged release grant fields or ValueError.

    Strict numbers only: bool is not $1, 1.9 calls is not
    1 call, "5" is not a measured grant, and 1e308 is not
    a release -- it persisted and crashed every later
    evaluation.  Reason is text, single-line, capped.
    """
    verdict = _judge("release", {
        "extra_cost": _fact(extra_cost),
        "extra_calls": _fact(extra_calls),
        "extra_tokens": _fact(extra_tokens),
        "hours": _fact(hours)})
    if not verdict or verdict.get("ok") is not True:
        raise ValueError("release grant numbers out of range")
    if reason is None:
        text = ""
    else:
        cleaned = _clean_text(reason, MAX_RELEASE_REASON_CHARS)
        if cleaned is None:
            raise ValueError("reason must be text")
        text = cleaned
    try:
        grant = {"extra_cost": float(verdict["extra_cost"]),
                 "extra_calls": int(verdict["extra_calls"]),
                 "extra_tokens": int(verdict["extra_tokens"]),
                 "hours": float(verdict["hours"]),
                 "reason": text}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "release grant numbers out of range") from exc
    if not (math.isfinite(grant["extra_cost"])
            and 0 <= grant["extra_cost"] <= MAX_BUDGET_COST
            and 0 <= grant["extra_calls"] <= MAX_BUDGET_CALLS
            and 0 <= grant["extra_tokens"] <= MAX_BUDGET_TOKENS
            and math.isfinite(grant["hours"])
            and 0 < grant["hours"] <= MAX_RELEASE_HOURS):
        raise ValueError("release grant numbers out of range")
    return grant


def stored_release_extra(releases: Any) -> Dict[str, float]:
    """Capped extra sums from stored active releases.

    Each stored extra is judged and capped at the policy
    caps and the sum is capped too, so a hand-edited
    1e308/10**30 row cannot crash evaluation or lift the
    gate past every legal limit.  Non-finite/negative/
    non-numeric extras contribute nothing.  Exact rows
    only, bounded before IPC, and a tampered verdict is
    clamped to the same caps (budget-check-g).
    """
    totals = {"extra_calls": 0.0, "extra_tokens": 0.0,
              "extra_cost": 0.0}
    if type(releases) not in (list, tuple):
        return totals
    rows = [{key: _fact(row.get(key)) for key in totals}
            for row in releases[:MAX_RELEASE_ROWS]
            if type(row) is dict]
    verdict = _judge("stored_extra", {"rows": rows})
    if not verdict:
        return totals
    caps = {"extra_calls": MAX_BUDGET_CALLS,
            "extra_tokens": MAX_BUDGET_TOKENS,
            "extra_cost": MAX_BUDGET_COST}
    judged = {}
    for key, cap in caps.items():
        value = verdict.get(key)
        if type(value) is str:
            # TS verdict 回传数字字符串（stored_extra 实测 '2'/'5'）；
            # 只认有界十进制串，垃圾串仍读零（fail-closed）。
            if len(value) > 32:
                return totals
            try:
                value = float(value)
            except ValueError:
                return totals
        if type(value) not in (int, float):
            return totals
        if type(value) is int and value.bit_length() > 63:
            judged[key] = float(cap) if value > 0 else 0.0
            continue
        number = float(value)
        judged[key] = (min(max(number, 0.0), float(cap))
                       if math.isfinite(number) else 0.0)
    return judged


def context_window_or_none(value: Any,
                           maximum: int = 1_000_000) -> Optional[int]:
    """True-int context window in [1, maximum], else None.

    Bool is not a 1-token window and 10**30 is not a
    configured window (budget-check-b probes); garbage
    reads unset so resolution falls through honestly.
    """
    cap = _judged_cap(maximum, MAX_BUDGET_TOKENS)
    if cap is None or type(value) is not int:
        return None
    return value if 1 <= value <= cap else None


def count_or_none(value: Any,
                  maximum: int = 1_000_000) -> Optional[int]:
    """True-int count in [0, maximum], else None."""
    cap = _judged_cap(maximum, MAX_BUDGET_TOKENS)
    if cap is None or type(value) is not int:
        return None
    return value if 0 <= value <= cap else None


def seq_tag_or_empty(value: Any) -> str:
    """Summary ``[#seq]`` tag from a judged seq only.

    A container seq used to repr (secret included) into
    the deterministic summary text.
    """
    if type(value) is int:
        return f"[#{value}] " if 0 <= value <= 10**12 else ""
    text = task_id_or_none(value)
    return f"[#{text}] " if text else ""


def amount_or_none(value: Any) -> Optional[float]:
    """Real money amount: int/float, never bool.

    reserve(True) used to encode as a 1.0 fact and hold
    $1 (budget-check-c probe); bool is not money.
    """
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def reservation_id_or_none(value: Any) -> Optional[str]:
    """Judged reservation id; unhashable ids crashed raw."""
    return task_id_or_none(value)


def verdict_accepted(verdict: Any) -> bool:
    """Only a true True accepts; "false" used to reserve."""
    return type(verdict) is dict and (
        verdict.get("accepted") is True)


def decoded_number_or_none(fact: Any) -> Optional[float]:
    """Judged encoded-number fact, else None (fail closed).

    Garbage verdict numbers used to crash float() raw and
    could ride container repr into errors.  Exact dict /
    exact value only: evil get/eq forged nan
    (budget-check-g).
    """
    if type(fact) is not dict:
        return None
    value = fact.get("value")
    if type(value) is str:
        return {"nan": float("nan"), "inf": float("inf"),
                "-inf": float("-inf"), "-0": -0.0}.get(value)
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def judged_budget_params(value: Any):
    """Real mapping params, secret-named keys dropped; else None.

    Budget judgement adapters took bare-string params
    (crash), secret-named params (rode IPC) and container
    spaces (repr into envelope) straight through
    (budget-check-d probes); judgement delegates to
    ``failure_value``.
    """
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def budget_verdict_or_none(value: Any):
    """Bounded plain snapshot of a verdict, else None.

    Shallow copies let nested mutation ride back into the
    judged verdict and evil dicts forged fields
    (budget-check-g); only exact plain shapes survive,
    secret-shaped text refuses the whole verdict.
    """
    budget = [10_000]

    def snapshot(item: Any, depth: int):
        budget[0] -= 1
        if budget[0] < 0 or depth > 6:
            raise ValueError
        if item is None or type(item) is bool:
            return item
        if type(item) is int:
            if item.bit_length() > 63:
                raise ValueError
            return item
        if type(item) is float:
            return item
        if type(item) is str:
            if len(item) > 4096 or _unsafe_text(item) \
                    or _secret_shaped(item):
                raise ValueError
            return item
        if type(item) in (list, tuple):
            if len(item) > 10_000:
                raise ValueError
            return [snapshot(v, depth + 1) for v in item]
        if type(item) is dict:
            if len(item) > 10_000:
                raise ValueError
            out = {}
            for key, val in item.items():
                if type(key) is not str or len(key) > 256 \
                        or _unsafe_text(key) or _secret_shaped(key):
                    raise ValueError
                out[key] = snapshot(val, depth + 1)
            return out
        raise ValueError

    if type(value) is not dict:
        return None
    try:
        return snapshot(value, 0)
    except (ValueError, RecursionError):
        return None


MAX_BUDGET_STORE_BYTES = 16 * 1024 * 1024
MAX_SNAPSHOT_COUNT = 1_000_000_000_000
MAX_RELEASE_ROWS = 1000
MAX_USAGE_BUCKETS = 1000


def snapshot_count(value: Any) -> int:
    """Provider snapshot count: true int / integral float.

    "5" counted as 5, 1.9 truncated to 1 and 1e30 rode
    into stored usage (budget-check-e probes); garbage
    reads 0 here (dispatch fallback still counts 1 call).
    """
    if type(value) is int:
        return value if 0 <= value <= MAX_SNAPSHOT_COUNT else 0
    if type(value) is float and value.is_integer():
        return int(value) if 0 <= value <= MAX_SNAPSHOT_COUNT else 0
    return 0


def stored_count_or_none(value: Any) -> Optional[int]:
    """Stored usage count, else None (caller poisons).

    A stored "5" or 10**40 used to count at face value;
    only true int / integral float within the snapshot
    cap is a count we could have written.
    """
    if value is None or (type(value) is str and value == ""):
        return 0
    if type(value) is int:
        return value if 0 <= value <= MAX_SNAPSHOT_COUNT else None
    if type(value) is float and value.is_integer():
        return int(value) if 0 <= value <= MAX_SNAPSHOT_COUNT else None
    return None


def judged_release_row(row: Any) -> Optional[Dict[str, Any]]:
    """Cleaned stored release row for views, else None.

    Raw rows echoed into the budget view carried extra
    keys (api_key included) verbatim (budget-check-e).
    """
    if type(row) is not dict:
        return None
    expires = text_or_empty(row.get("expires_at"), 64)
    if not expires:
        return None

    def _extra(key: str, cap: float) -> float:
        value = row.get(key)
        if type(value) is int:
            return float(min(max(value, 0), int(cap)))
        if type(value) is not float or not math.isfinite(value):
            return 0.0
        return min(max(value, 0.0), cap)

    judged = {
        "extra_cost": _extra("extra_cost", MAX_BUDGET_COST),
        "extra_calls": int(_extra("extra_calls", MAX_BUDGET_CALLS)),
        "extra_tokens": int(_extra("extra_tokens", MAX_BUDGET_TOKENS)),
        "reason": text_or_empty(row.get("reason"), MAX_RELEASE_REASON_CHARS),
        "granted_at": text_or_empty(row.get("granted_at"), 64),
        "expires_at": expires,
    }
    row_id = text_or_empty(row.get("id"), 128)
    if row_id:
        judged["id"] = row_id
    return judged


MAX_SUMMARY_ROWS = 10_000


def backup_path_or_none(store_path: Any, backup_path: Any) -> Optional[str]:
    """Own-backup path judgement for budget rollback.

    Rollback used to copy any file over the budget store
    (/etc/passwd probe, budget-check-f); only a sibling
    ``<store>.bak-*`` regular file (never a symlink) that
    this store's own backfill could have written counts.
    """
    import os

    if type(store_path) is not str or type(backup_path) is not str:
        return None
    if not store_path.strip() or not backup_path.strip():
        return None
    if len(store_path) > 4096 or len(backup_path) > 4096:
        return None
    if _unsafe_text(store_path) or _unsafe_text(backup_path):
        return None
    store_abs = os.path.abspath(store_path)
    backup_abs = os.path.abspath(backup_path)
    if os.path.dirname(backup_abs) != os.path.dirname(store_abs):
        return None
    prefix = os.path.basename(store_abs) + ".bak-"
    if not os.path.basename(backup_abs).startswith(prefix):
        return None
    if os.path.islink(backup_abs) or not os.path.isfile(backup_abs):
        return None
    try:
        if os.path.getsize(backup_abs) > MAX_BUDGET_STORE_BYTES:
            return None
    except OSError:
        return None
    return backup_abs
