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

import unicodedata
from typing import Any, Dict, Optional

MAX_BUDGET_COST = 1e9
MAX_BUDGET_CALLS = 1_000_000_000
MAX_BUDGET_TOKENS = 1_000_000_000_000
MAX_RELEASE_HOURS = 720.0
MAX_TASK_ID_CHARS = 256
MAX_RELEASE_REASON_CHARS = 200
BUDGET_PERIODS = ("day", "week", "month")


def _int_fact(value: Any):
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    text = str(number)
    if len(text.lstrip("-")) > 19:
        return "overflow_neg" if number < 0 else "overflow_pos"
    return text


def _float_fact(value: Any):
    try:
        return repr(float(value))
    except OverflowError:
        return "overflow"
    except (TypeError, ValueError):
        return None


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr; verdict in TS.

    String int()/float() parsing keeps the existing
    setter contracts (``" 5 "``/``"+5"`` counts, numeric
    cost strings); other int()/float()-able shapes
    (Decimal) keep the old limit/cost contract kind.
    """
    if value is None:
        return {"kind": "none", "int": None, "float": None}
    if isinstance(value, bool):
        return {"kind": "bool", "int": None, "float": None}
    if isinstance(value, str):
        if value == "":
            return {"kind": "empty", "int": None, "float": None}
        return {"kind": "str", "int": _int_fact(value),
                "float": _float_fact(value)}
    if isinstance(value, int):
        return {"kind": "int", "int": _int_fact(value),
                "float": _float_fact(value)}
    if isinstance(value, float):
        return {"kind": "float", "int": None,
                "float": repr(value)}
    int_fact = _int_fact(value)
    float_fact = _float_fact(value)
    if int_fact is None and float_fact is None:
        return {"kind": "invalid", "int": None, "float": None}
    return {"kind": "other", "int": int_fact,
            "float": float_fact}


def _judge(method: str, params: dict):
    from src.dual_engine.budget_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if isinstance(verdict, dict) else None


def _optional(method: str, params: dict, message: str):
    verdict = _judge(method, params)
    if not verdict or verdict.get("ok") is not True:
        raise ValueError(message)
    raw = verdict.get("value")
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ValueError(message)
    return raw


def limit_int_or_none(value: Any, maximum: int) -> Optional[int]:
    """Optional count limit: None/"" is explicit unlimited.

    Raises ValueError on garbage (bool, non-integer float,
    non-numeric, negative, over maximum, huge int).
    """
    raw = _optional("limit_int", {
        "value": _fact(value), "maximum": str(maximum)},
        "count limit must be an integer in range")
    return None if raw is None else int(raw)


def cost_limit_or_none(value: Any) -> Optional[float]:
    """Optional cost limit in [0, 1e9]; None/"" unlimited.

    Raises ValueError on garbage, including huge ints
    whose float() OverflowErrors (10**400) and NaN/Inf
    spellings that would never trigger the cap.
    """
    raw = _optional("cost_limit", {"value": _fact(value)},
                    "cost limit must be a number in range")
    return None if raw is None else float(raw)


def warn_ratio_or_none(value: Any) -> Optional[float]:
    """Warn ratio strictly inside (0, 1); None/"" unset."""
    raw = _optional("warn_ratio", {"value": _fact(value)},
                    "warn ratio must be inside (0, 1)")
    return None if raw is None else float(raw)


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


def id_or_none(value: Any) -> Optional[str]:
    """Single-line identity (agent/space) within cap.

    Empty/None reads "" (unbound); containers and other
    non-text read None -- a dict agent_id used to
    str()-ify into a repr key (secret included) that
    was stored and echoed (budget check 2026-12-27).
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    if not value.strip():
        return ""
    return task_id_or_none(value)


def text_or_empty(value: Any, maximum: int = 128) -> str:
    """Stored display text: judged single-line or ""."""
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    if any(unicodedata.category(ch).startswith("C")
           for ch in text):
        return ""
    return text[:maximum]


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
    elif isinstance(reason, str):
        text = " ".join(reason.split())[:MAX_RELEASE_REASON_CHARS]
    else:
        raise ValueError("reason must be text")
    try:
        return {"extra_cost": float(verdict["extra_cost"]),
                "extra_calls": int(verdict["extra_calls"]),
                "extra_tokens": int(verdict["extra_tokens"]),
                "hours": float(verdict["hours"]),
                "reason": text}
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            "release grant numbers out of range") from exc


def stored_release_extra(releases: Any) -> Dict[str, float]:
    """Capped extra sums from stored active releases.

    Each stored extra is judged and capped at the policy
    caps and the sum is capped too, so a hand-edited
    1e308/10**30 row cannot crash evaluation or lift the
    gate past every legal limit.  Non-finite/negative/
    non-numeric extras contribute nothing.
    """
    totals = {"extra_calls": 0.0, "extra_tokens": 0.0,
              "extra_cost": 0.0}
    if not isinstance(releases, (list, tuple)):
        return totals
    rows = [{key: _fact(row.get(key)) for key in totals}
            for row in releases if isinstance(row, dict)]
    verdict = _judge("stored_extra", {"rows": rows})
    if not verdict:
        return totals
    try:
        return {key: float(verdict[key]) for key in totals}
    except (KeyError, TypeError, ValueError):
        return totals


def context_window_or_none(value: Any,
                           maximum: int = 1_000_000) -> Optional[int]:
    """True-int context window in [1, maximum], else None.

    Bool is not a 1-token window and 10**30 is not a
    configured window (budget-check-b probes); garbage
    reads unset so resolution falls through honestly.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= maximum else None


def count_or_none(value: Any,
                  maximum: int = 1_000_000) -> Optional[int]:
    """True-int count in [0, maximum], else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= maximum else None


def seq_tag_or_empty(value: Any) -> str:
    """Summary ``[#seq]`` tag from a judged seq only.

    A container seq used to repr (secret included) into
    the deterministic summary text.
    """
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return f"[#{value}] " if 0 <= value <= 10**12 else ""
    text = task_id_or_none(value)
    return f"[#{text}] " if text else ""


def amount_or_none(value: Any) -> Optional[float]:
    """Real money amount: int/float, never bool.

    reserve(True) used to encode as a 1.0 fact and hold
    $1 (budget-check-c probe); bool is not money.
    """
    if isinstance(value, bool) or not isinstance(
            value, (int, float)):
        return None
    try:
        return float(value)
    except OverflowError:
        return None


def reservation_id_or_none(value: Any) -> Optional[str]:
    """Judged reservation id; unhashable ids crashed raw."""
    return task_id_or_none(value)


def verdict_accepted(verdict: Any) -> bool:
    """Only a true True accepts; "false" used to reserve."""
    return isinstance(verdict, dict) and (
        verdict.get("accepted") is True)


def decoded_number_or_none(fact: Any) -> Optional[float]:
    """Judged encoded-number fact, else None (fail closed).

    Garbage verdict numbers used to crash float() raw and
    could ride container repr into errors.
    """
    if not isinstance(fact, dict):
        return None
    value = fact.get("value")
    if value == "nan":
        return float("nan")
    if value == "inf":
        return float("inf")
    if value == "-inf":
        return float("-inf")
    if value == "-0":
        return -0.0
    if isinstance(value, bool) or not isinstance(
            value, (int, float)):
        return None
    try:
        return float(value)
    except OverflowError:
        return None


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
    """Real mapping verdict only; garbage reads None."""
    if not isinstance(value, dict):
        return None
    return dict(value)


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
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value if 0 <= value <= MAX_SNAPSHOT_COUNT else 0
    if isinstance(value, float) and value.is_integer():
        return int(value) if 0 <= value <= MAX_SNAPSHOT_COUNT else 0
    return 0


def stored_count_or_none(value: Any) -> Optional[int]:
    """Stored usage count, else None (caller poisons).

    A stored "5" or 10**40 used to count at face value;
    only true int / integral float within the snapshot
    cap is a count we could have written.
    """
    if value is None or value == "":
        return 0
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 <= value <= MAX_SNAPSHOT_COUNT else None
    if isinstance(value, float) and value.is_integer():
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
        if isinstance(value, bool) or not isinstance(
                value, (int, float)):
            return 0.0
        number = float(value)
        if number != number or number in (float("inf"), float("-inf")):
            return 0.0
        return min(max(number, 0.0), cap)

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
    if len(backup_path) > 4096 or "\x00" in backup_path:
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
