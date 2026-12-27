"""Cost-record shape judgement (cost check 2026-12-26).

Single authority for the sole in-memory CostManager
(``src/cost/cost_manager.py``; the sre twin was merged
into it in dedup-check-b).  The former twins disagreed on
the failure mode that matters most: an unknown (typo)
budget policy read "within budget" in one and refused in
the other.  Bool/float/string token counts were summed,
truncated or crashed; a list model crashed the by-model
breakdown; an unknown provider read ``cost_usd 0.0``
(free) in one breakdown; huge tokens OverflowError'd; a
record mutated to negative tokens after construction
subtracted from the bill; garbage policy fields were
accepted and crashed status reads; a NaN total crashed
the budget verdict instead of failing closed.

Numeric verdicts (tokens/timestamp/total) live in the
TS core ``cost.value``
(sidecar/src/cost-value-judgement.ts, dual342 A); this
module keeps probes only (kind plus int/float repr).
Money amounts reuse ``money_amount.finite_nonnegative``,
labels reuse the usage-ledger label judgement -- this
module only names the cost faces' caps and vocabularies.
Core unavailable reads None, fail closed. Former Python
numeric verdicts deleted.
Invalid shapes read None / raise ValueError at the
dataclass boundary; read faces fail closed, never crash
and never read garbage as within budget or free.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

from .usage_value import usage_label_or_none

MAX_COST_MODEL_CHARS = 200
MAX_COST_NAME_CHARS = 128
MAX_COST_PROVIDER_CHARS = 64
MAX_COST_SPACE_CHARS = 128
#: Epoch ceiling 2100-01-01; beyond is garbage, not a stamp.
MAX_COST_TIMESTAMP = 4102444800.0
COST_PERIODS = ("daily", "weekly", "monthly")


def cost_label_or_none(value: Any, cap: int,
                       *, required: bool = True) -> Optional[str]:
    """Single-line label; required labels refuse blank."""
    label = usage_label_or_none(value, cap)
    if label is None or (required and not label):
        return None
    return label


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr; verdict in TS.

    Only true int/float shapes carry facts (bool, str,
    Decimal and containers are invalid, as before)."""
    if value is None:
        return {"kind": "none", "int": None, "float": None}
    if isinstance(value, bool):
        return {"kind": "bool", "int": None, "float": None}
    if isinstance(value, int):
        text = str(value)
        int_fact = text if len(text.lstrip("-")) <= 19 else (
            "overflow_neg" if value < 0 else "overflow_pos")
        try:
            float_fact = repr(float(value))
        except OverflowError:
            float_fact = "overflow"
        return {"kind": "int", "int": int_fact,
                "float": float_fact}
    if isinstance(value, float):
        return {"kind": "float", "int": None,
                "float": repr(value)}
    return {"kind": "invalid", "int": None, "float": None}


def _judge(method: str, value: Any):
    from src.dual_engine.cost_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy",
                        {"value": _fact(value)})
    except Exception:
        return None
    if not isinstance(verdict, dict) \
            or verdict.get("ok") is not True:
        return None
    raw = verdict.get("value")
    return raw if isinstance(raw, str) else None


def cost_tokens_or_none(value: Any) -> Optional[int]:
    """Strict token count: true int within the token bound.

    Bool is not one token, 1.9 is not one token, "100" is
    not a count the caller measured, and 10**400 must not
    OverflowError the pricing arithmetic.
    """
    raw = _judge("tokens", value)
    return None if raw is None else int(raw)


def cost_timestamp_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds in [0, 2100], else None."""
    raw = _judge("timestamp", value)
    return None if raw is None else float(raw)


def cost_period_or_none(value: Any) -> Optional[str]:
    """daily/weekly/monthly, case/space normalised."""
    if not isinstance(value, str):
        return None
    period = unicodedata.normalize("NFC", value.strip().lower())
    return period if period in COST_PERIODS else None


def cost_provider_or_none(value: Any, provider_enum: Any) -> Any:
    """Known provider enum, unknown provider label, else None.

    A plain "openai" string normalises to the enum (the
    twins crashed on ``.value`` for it); an unknown
    provider keeps its label so pricing reads unknown
    price, never free and never a fabricated cloud rate.
    """
    raw = getattr(value, "value", value)
    label = cost_label_or_none(raw, MAX_COST_PROVIDER_CHARS)
    if label is None:
        return None
    lowered = label.lower()
    for member in provider_enum:
        if member.value == lowered:
            return member
    return lowered


def cost_provider_label(value: Any) -> str:
    """Display label for a normalised provider (enum or str)."""
    raw = getattr(value, "value", value)
    return raw if isinstance(raw, str) else ""


def cost_policy_name_or_none(value: Any) -> Optional[str]:
    """Lookup key shape: non-string/unhashable reads None."""
    if not isinstance(value, str):
        return None
    return value


def validate_usage_record(record: Any, provider_enum: Any,
                          *, with_timestamp: bool) -> None:
    """Normalise a usage record in place or raise ValueError.

    Called at construction and again at track/estimate
    time: a record mutated after construction (negative
    tokens subtracting from the bill) must not bypass the
    shape judgement.
    """
    provider = cost_provider_or_none(
        getattr(record, "provider", None), provider_enum)
    if provider is None:
        raise ValueError("provider must be a provider name")
    model = cost_label_or_none(
        getattr(record, "model", None), MAX_COST_MODEL_CHARS)
    if model is None:
        raise ValueError("model must be a single-line name")
    for field in ("input_tokens", "output_tokens"):
        tokens = cost_tokens_or_none(getattr(record, field, None))
        if tokens is None:
            raise ValueError(
                f"{field} must be a non-negative int within bound")
        setattr(record, field, tokens)
    record.provider = provider
    record.model = model
    if with_timestamp:
        stamp = cost_timestamp_or_none(
            getattr(record, "timestamp", None))
        if stamp is None:
            raise ValueError("timestamp must be finite epoch seconds")
        record.timestamp = stamp


def validate_budget_policy(policy: Any, provider_enum: Any,
                           *, with_tokens: bool,
                           with_space: bool) -> None:
    """Normalise a budget policy in place or raise ValueError."""
    from .money_amount import finite_nonnegative

    name = cost_label_or_none(
        getattr(policy, "name", None), MAX_COST_NAME_CHARS)
    if name is None:
        raise ValueError("name must be a single-line name")
    cap = finite_nonnegative(getattr(policy, "max_cost", None))
    if cap is None:
        raise ValueError("max_cost must be finite and >= 0")
    provider = cost_provider_or_none(
        getattr(policy, "provider", None), provider_enum)
    if provider is None:
        raise ValueError("provider must be a provider name")
    period = cost_period_or_none(getattr(policy, "period", None))
    if period is None:
        raise ValueError("period must be daily/weekly/monthly")
    policy.name = name
    policy.max_cost = cap
    policy.provider = provider
    policy.period = period
    if with_tokens:
        tokens = cost_tokens_or_none(
            getattr(policy, "max_tokens", None))
        if tokens is None:
            raise ValueError(
                "max_tokens must be a non-negative int within bound")
        policy.max_tokens = tokens
    if with_space:
        space = cost_label_or_none(
            getattr(policy, "space_id", None), MAX_COST_SPACE_CHARS,
            required=False)
        if space is None:
            raise ValueError("space_id must be a single-line id")
        policy.space_id = space


def cost_total_or_none(value: Any) -> Optional[float]:
    """Accumulated total if finite and >= 0, else None.

    A mutated NaN/Inf/negative total must fail the budget
    verdict closed, not crash it or read within budget.
    Numeric strings are not an accumulated total.
    """
    raw = _judge("total", value)
    return None if raw is None else float(raw)


#: Optimizer faces (cost-check 2026-12-27): the model-gateway
#: CostOptimizer accepted container ids (unhashable crash / repr
#: with secrets stored as entity), negative/NaN record cost
#: (spent pulled down / verdict poisoned to within-budget),
#: NaN limit/request cost (read allowed), "false" cache hits.
MAX_COST_ENTITY_CHARS = 128
MAX_COST_COUNT = 1_000_000_000
COST_OPTIMIZER_PERIODS = (
    "daily", "weekly", "monthly", "quarterly", "yearly")


def cost_money_or_none(value: Any) -> Optional[float]:
    """Finite non-negative money; bool/container/NaN refuse.

    Delegates the amount verdict to ``money_amount`` (numeric
    strings keep that module's setter contract)."""
    from .money_amount import finite_nonnegative

    if isinstance(value, bool) or isinstance(
            value, (dict, list, tuple, set)):
        return None
    return finite_nonnegative(value)


def cost_count_or_none(value: Any, *, minimum: int = 0,
                       cap: int = MAX_COST_COUNT) -> Optional[int]:
    """True-int count in [minimum, cap]; bool/float/str refuse."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if minimum <= value <= cap else None


def cost_threshold_or_none(value: Any) -> Optional[float]:
    """Unit-ratio alert threshold via ``ratio_value``."""
    from .ratio_value import unit_ratio

    if isinstance(value, bool) or isinstance(
            value, (dict, list, tuple, set, str)):
        return None
    return unit_ratio(value)


def cost_optimizer_period_or_none(value: Any) -> Optional[str]:
    """Optimizer budget period word (enum value or plain str)."""
    raw = getattr(value, "value", value)
    if not isinstance(raw, str):
        return None
    period = unicodedata.normalize("NFC", raw.strip().lower())
    return period if period in COST_OPTIMIZER_PERIODS else None


def cost_metadata_or_empty(value: Any) -> dict:
    """Bounded JSON-safe metadata; secret-named keys drop."""
    from .log_value import judged_jsonable

    cleaned = judged_jsonable(value)
    return cleaned if isinstance(cleaned, dict) else {}


#: Anomaly adapter faces (cost-check-b 2026-12-27): the
#: cost-anomaly adapter trusted caller/verdict shapes --
#: huge-int ledger cost OverflowError'd the scan, bare-string
#: rows iterated garbage, container threshold echoed in the
#: error, "false" truncated/paused flags read True (fake
#: pause), 100k actor rode to the report, verdict container
#: tier/median rode out or KeyError'd.
COST_ANOMALY_TIERS = ("ready", "degraded", "not_configured")
COST_ANOMALY_BOT_TIERS = ("anomaly", "normal", "insufficient_data")
COST_ANOMALY_BASES = ("full_series", "leave_one_out_baseline_outlier")
MAX_COST_ANOMALY_DAYS = 366
MAX_COST_ANOMALY_THRESHOLD = 1000.0


def cost_anomaly_min_days_or_none(value: Any) -> Optional[int]:
    """True-int sample floor in [1, 366]; bool/str refuse."""
    return cost_count_or_none(
        value, minimum=1, cap=MAX_COST_ANOMALY_DAYS)


def cost_anomaly_threshold_or_none(value: Any) -> Optional[float]:
    """Finite positive z threshold; container/NaN refuse."""
    amount = cost_money_or_none(value)
    if amount is None or amount <= 0 or (
            amount > MAX_COST_ANOMALY_THRESHOLD):
        return None
    return amount


def cost_anomaly_actor_or_empty(value: Any) -> str:
    """Bounded single-line bot label, else empty (unattributed)."""
    return cost_label_or_none(
        value, MAX_COST_ENTITY_CHARS) or ""


def cost_anomaly_verdict_or_none(value: Any) -> Optional[dict]:
    """Cleaned core verdict, else None (fail closed).

    Overall tier must be in vocabulary and bots a list; each
    bot row keeps only a vocabulary tier, finite non-negative
    median/mean pair and vocabulary basis. An anomaly row
    without a judged median downgrades to insufficient_data
    (never a pause on unjudged numbers)."""
    if not isinstance(value, dict):
        return None
    tier = value.get("tier")
    bots = value.get("bots")
    if tier not in COST_ANOMALY_TIERS or not isinstance(bots, list):
        return None
    cleaned = {}
    for item in bots:
        if not isinstance(item, dict):
            continue
        index = cost_count_or_none(item.get("index"), cap=10_000_000)
        if index is None or index in cleaned:
            continue
        bot_tier = item.get("tier")
        if bot_tier not in COST_ANOMALY_BOT_TIERS:
            bot_tier = "insufficient_data"
        entry: dict = {"tier": bot_tier}
        median = cost_money_or_none(item.get("median_daily_cost"))
        mean = cost_money_or_none(item.get("mean_daily_cost"))
        if median is not None and mean is not None:
            entry["median_daily_cost"] = median
            entry["mean_daily_cost"] = mean
        elif bot_tier == "anomaly":
            entry["tier"] = "insufficient_data"
        basis = item.get("judgement_basis")
        if basis in COST_ANOMALY_BASES:
            entry["judgement_basis"] = basis
        cleaned[index] = entry
    return {"tier": tier, "bots": cleaned}
