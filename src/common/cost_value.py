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


#: CostTracker faces (cost-check-c 2026-12-27): tracker
#: metadata kept secret-named keys and unbounded/object
#: values (exported to JSON); tampered records poisoned
#: totals (NaN/negative) or crashed CSV/aggregate/export
#: (junk category, inf timestamp, container provider with
#: secret repr); suggestion/forecast shapes were unjudged;
#: tampered budget spend crashed verdict properties.
MAX_COST_TRACKER_AMOUNT = 1_000_000_000_000.0
COST_TRACKER_CATEGORIES = (
    "api_calls", "compute", "storage", "network",
    "third_party")
COST_PRIORITIES = ("low", "medium", "high")
COST_TRENDS = ("increasing", "decreasing", "stable")
MAX_COST_DESCRIPTION_CHARS = 2000
MAX_COST_ACTION_ITEMS = 50


def cost_tracker_amount_or_none(value: Any) -> Optional[float]:
    """Bounded finite non-negative tracker amount."""
    amount = cost_money_or_none(value)
    if amount is None or amount > MAX_COST_TRACKER_AMOUNT:
        return None
    return amount


def _cost_text_or_none(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str) or len(value) > cap:
        return None
    if any(ord(ch) < 32 and ch not in "\n\t" for ch in value):
        return None
    return value


def cost_record_view_or_none(record: Any) -> Optional[dict]:
    """Cleaned tracker record view, else None (skip row).

    Read faces use only judged rows: a record mutated after
    construction (NaN/negative amount, junk category, inf
    timestamp, container provider) must not poison totals
    or crash/ride into CSV/JSON export."""
    from .usage_value import (
        MAX_USAGE_ID_CHARS, MAX_USAGE_MODEL_CHARS)

    category = getattr(
        getattr(record, "category", None), "value",
        getattr(record, "category", None))
    if category not in COST_TRACKER_CATEGORIES:
        return None
    amount = cost_tracker_amount_or_none(
        getattr(record, "amount", None))
    provider = cost_label_or_none(
        getattr(record, "provider", None),
        MAX_USAGE_MODEL_CHARS)
    stamp = cost_timestamp_or_none(
        getattr(record, "timestamp", None))
    resource = cost_label_or_none(
        getattr(record, "resource_id", None),
        MAX_USAGE_ID_CHARS, required=False)
    description = _cost_text_or_none(
        getattr(record, "description", None),
        MAX_COST_DESCRIPTION_CHARS)
    record_id = cost_label_or_none(
        getattr(record, "record_id", None), MAX_USAGE_ID_CHARS)
    metadata = getattr(record, "metadata", None)
    if (amount is None or provider is None or stamp is None
            or resource is None or description is None
            or record_id is None
            or not isinstance(metadata, dict)):
        return None
    return {
        "record_id": record_id, "timestamp": stamp,
        "category": category, "amount": amount,
        "provider": provider,
        "resource_id": resource or None,
        "description": description,
        "metadata": cost_metadata_or_empty(metadata)}


def cost_suggestion_view_or_none(item: Any) -> Optional[dict]:
    """Cleaned optimization-suggestion view, else None."""
    title = cost_label_or_none(
        getattr(item, "title", None), MAX_COST_MODEL_CHARS)
    description = _cost_text_or_none(
        getattr(item, "description", None),
        MAX_COST_DESCRIPTION_CHARS)
    savings = cost_tracker_amount_or_none(
        getattr(item, "estimated_savings", None))
    category = getattr(
        getattr(item, "category", None), "value",
        getattr(item, "category", None))
    priority = getattr(item, "priority", None)
    actions = getattr(item, "action_items", None)
    if (title is None or description is None
            or savings is None
            or category not in COST_TRACKER_CATEGORIES
            or priority not in COST_PRIORITIES
            or not isinstance(actions, (list, tuple))
            or len(actions) > MAX_COST_ACTION_ITEMS):
        return None
    cleaned = []
    for action in actions:
        label = _cost_text_or_none(
            action, MAX_COST_DESCRIPTION_CHARS)
        if label is None:
            return None
        cleaned.append(label)
    return {
        "title": title, "description": description,
        "estimated_savings": savings, "category": category,
        "priority": priority, "action_items": cleaned}


def cost_forecast_view_or_none(item: Any) -> Optional[dict]:
    """Cleaned cost-forecast view, else None."""
    period = cost_period_or_none(
        getattr(getattr(item, "period", None), "value",
                getattr(item, "period", None)))
    projected = cost_tracker_amount_or_none(
        getattr(item, "projected_cost", None))
    historical = cost_tracker_amount_or_none(
        getattr(item, "historical_avg", None))
    trend = getattr(item, "trend", None)
    confidence = cost_threshold_or_none(
        getattr(item, "confidence", None))
    basis = cost_count_or_none(
        getattr(item, "basis_points", None))
    if (period is None or projected is None
            or historical is None or trend not in COST_TRENDS
            or confidence is None or basis is None):
        return None
    return {
        "period": period, "projected_cost": projected,
        "historical_avg": historical, "trend": trend,
        "confidence": confidence, "basis_points": basis}


def cost_budget_view_or_none(budget: Any) -> Optional[dict]:
    """Cleaned tracker budget view, else None (fail closed).

    Tampered spend/limit/alerts must read over-budget with
    zero remaining, never crash the verdict properties or
    record_cost after the record was appended."""
    from .ratio_value import bounded_ratio
    from .usage_value import MAX_USAGE_MODEL_CHARS

    name = cost_label_or_none(
        getattr(budget, "name", None), MAX_USAGE_MODEL_CHARS)
    limit = cost_tracker_amount_or_none(
        getattr(budget, "limit", None))
    spend = cost_money_or_none(
        getattr(budget, "current_spend", None))
    period = cost_period_or_none(
        getattr(getattr(budget, "period", None), "value",
                getattr(budget, "period", None)))
    category_raw = getattr(budget, "category", None)
    category = getattr(category_raw, "value", category_raw)
    space = cost_label_or_none(
        getattr(budget, "space_id", None),
        MAX_COST_SPACE_CHARS, required=False)
    fired_raw = getattr(budget, "alerts_fired", None)
    if (name is None or limit is None or spend is None
            or period is None or space is None
            or (category is not None
                and category not in COST_TRACKER_CATEGORIES)
            or not isinstance(fired_raw, (set, list, tuple))):
        return None
    fired = set()
    for raw in fired_raw:
        if isinstance(raw, bool):
            return None
        ratio = bounded_ratio(raw, low=0.0, high=1.0)
        if ratio is None or ratio == 0:
            return None
        fired.add(ratio)
    return {
        "name": name, "limit": limit, "current_spend": spend,
        "period": period, "category": category,
        "space_id": space, "alerts_fired": fired}


#: CLI budget/alert faces (cost-check-d 2026-12-27): the
#: in-memory CLI manager accepted negative amount/spent
#: (spent below zero reads as headroom), junk period words,
#: negative/huge alert thresholds and junk stamps, and
#: tampered budget/alert rows crashed the list reads.
MAX_COST_CLI_ALERTS = 1000
MAX_COST_CLI_THRESHOLD_PCT = 1000.0


def _cost_cli_money_or_none(value: Any) -> Optional[float]:
    """Strict CLI money: true number, finite, >= 0, capped.

    Unlike ``cost_money_or_none`` numeric strings refuse:
    the CLI dataclass contract never accepted them."""
    if isinstance(value, bool) or not isinstance(
            value, (int, float)):
        return None
    try:
        amount = float(value)
    except (OverflowError, ValueError):
        return None
    if amount != amount or amount in (
            float("inf"), float("-inf")) or amount < 0 \
            or amount > MAX_COST_TRACKER_AMOUNT:
        return None
    return amount


def _cost_cli_stamp_or_none(value: Any) -> Optional[str]:
    """ISO datetime stamp text, else None (junk refuses)."""
    from datetime import datetime

    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return value


def cost_cli_alert_view_or_none(alert: Any) -> Optional[dict]:
    """Cleaned CLI budget-alert view, else None."""
    name = cost_label_or_none(
        getattr(alert, "name", None), MAX_COST_NAME_CHARS)
    threshold = _cost_cli_money_or_none(
        getattr(alert, "threshold_pct", None))
    triggered = getattr(alert, "triggered", None)
    triggered_at = getattr(alert, "triggered_at", None)
    if name is None or threshold is None \
            or threshold > MAX_COST_CLI_THRESHOLD_PCT \
            or not isinstance(triggered, bool) \
            or (triggered_at is not None
                and _cost_cli_stamp_or_none(triggered_at) is None):
        return None
    return {"name": name, "threshold_pct": threshold,
            "triggered": triggered,
            "triggered_at": triggered_at}


def cost_cli_budget_view_or_none(budget: Any) -> Optional[dict]:
    """Cleaned CLI budget view, else None (fail closed).

    Tampered rows read None so list faces skip them; junk
    alert rows inside a sound budget drop, never crash."""
    name = cost_label_or_none(
        getattr(budget, "name", None), MAX_COST_NAME_CHARS)
    amount = _cost_cli_money_or_none(
        getattr(budget, "amount", None))
    spent = _cost_cli_money_or_none(
        getattr(budget, "spent", None))
    period = cost_period_or_none(getattr(budget, "period", None))
    category_raw = getattr(budget, "category", None)
    category = None if category_raw is None else cost_label_or_none(
        category_raw, MAX_COST_NAME_CHARS, required=False)
    created_at = _cost_cli_stamp_or_none(
        getattr(budget, "created_at", None))
    alerts_raw = getattr(budget, "alerts", None)
    if name is None or amount is None or spent is None \
            or period is None \
            or (category_raw is not None and not category) \
            or created_at is None \
            or not isinstance(alerts_raw, list) \
            or len(alerts_raw) > MAX_COST_CLI_ALERTS:
        return None
    alerts = []
    for raw in alerts_raw:
        view = cost_cli_alert_view_or_none(raw)
        if view is not None:
            alerts.append(view)
    return {"name": name, "amount": amount, "period": period,
            "category": category or None, "spent": spent,
            "alerts": alerts, "created_at": created_at}
