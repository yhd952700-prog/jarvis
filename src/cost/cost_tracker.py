"""Cost tracking system for Jarvis AI OS.

Provides comprehensive cost management including:
- Cost categorisation (API calls, compute, storage, network, third-party)
- Time-based aggregation (daily / weekly / monthly)
- Budget management with spending vs. budget tracking
- Threshold-based cost alerts (50%, 80%, 100% of budget)
- Cost optimization suggestions (waste detection, cheaper alternatives)
- Simple cost forecasting based on historical data
- Export to CSV and JSON formats

Budget verdicts (over/utilization/alert thresholds) delegate to
the single Paperclip budget_policy engine (core-fusion batch2 B);
duplicate threshold comparisons were deleted. Records,
aggregation, forecasting and export stay here.
"""
from __future__ import annotations

import csv
import io
import json
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


# =====================================================================
# Enums & Data Classes
# =====================================================================


class CostCategory(str, Enum):
    """Categories of costs tracked by the system."""

    API_CALLS = "api_calls"
    COMPUTE = "compute"
    STORAGE = "storage"
    NETWORK = "network"
    THIRD_PARTY = "third_party"


class AlertLevel(str, Enum):
    """Cost alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AggregationPeriod(str, Enum):
    """Periods for cost aggregation."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


#: One record/budget beyond this is not a cost entry; it
#: also keeps totals/export JSON finite (1e308 + 1e308
#: exported Infinity, invalid JSON).
MAX_COST_AMOUNT = 1_000_000_000_000.0
#: Timestamp window: epoch .. 2100-01-01 UTC.  Inf/NaN/huge
#: crashed aggregation's fromtimestamp.
MAX_COST_TIMESTAMP = 4102444800.0


def _enum_or_none(enum_cls, value):
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value.strip().lower())
        except ValueError:
            return None
    return None


def _amount_or_none(value):
    from src.common.money_amount import finite_nonnegative

    amount = finite_nonnegative(value)
    if amount is None or amount > MAX_COST_AMOUNT:
        return None
    return amount


@dataclass
class CostRecord:
    """A single cost record entry.

    Attributes:
        record_id: Unique identifier for this record.
        timestamp: Unix timestamp of when the cost was incurred.
        category: Cost category.
        amount: Cost amount (in the configured currency, typically USD).
        provider: Service provider (e.g. "openai", "aws", "gcp").
        resource_id: Identifier of the resource that generated the cost.
        description: Human-readable description.
        metadata: Arbitrary additional key-value data.
    """

    category: CostCategory
    amount: float
    provider: str
    timestamp: float = field(default_factory=lambda: time.time())
    resource_id: Optional[str] = None
    description: str = ""
    record_id: str = field(default_factory=lambda: f"cost_{uuid.uuid4().hex[:12]}")
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        from src.common.usage_value import (
            MAX_USAGE_ID_CHARS, MAX_USAGE_MODEL_CHARS,
            usage_label_or_none)

        category = _enum_or_none(CostCategory, self.category)
        if category is None:
            raise ValueError("Cost category is invalid")
        self.category = category
        amount = _amount_or_none(self.amount)
        if amount is None:
            raise ValueError(
                "Cost amount must be finite and >= 0 (bounded)")
        self.amount = amount
        provider = usage_label_or_none(
            self.provider, MAX_USAGE_MODEL_CHARS)
        if not provider:
            raise ValueError("Cost provider is invalid")
        self.provider = provider
        if (isinstance(self.timestamp, bool)
                or not isinstance(self.timestamp, (int, float))
                or not 0 <= float(self.timestamp)
                <= MAX_COST_TIMESTAMP):
            raise ValueError("Cost timestamp is invalid")
        self.timestamp = float(self.timestamp)
        resource = usage_label_or_none(
            self.resource_id, MAX_USAGE_ID_CHARS)
        if resource is None:
            raise ValueError("Cost resource_id is invalid")
        self.resource_id = resource or None
        if (not isinstance(self.description, str)
                or len(self.description) > 2000
                or any(ord(ch) < 32 and ch not in "\n\t"
                       for ch in self.description)):
            raise ValueError("Cost description is invalid")
        record_id = usage_label_or_none(
            self.record_id, MAX_USAGE_ID_CHARS)
        if not record_id:
            raise ValueError("Cost record_id is invalid")
        self.record_id = record_id
        if not isinstance(self.metadata, dict) or any(
                not isinstance(k, str) for k in self.metadata):
            raise ValueError("Cost metadata must be a dict")
        from src.common.cost_value import cost_metadata_or_empty

        # Secret-named keys drop, object/huge values bounded:
        # metadata was stored raw and exported to JSON.
        self.metadata = cost_metadata_or_empty(self.metadata)

    @property
    def datetime(self) -> datetime:
        """Return the timestamp as a timezone-naive datetime."""
        return datetime.fromtimestamp(self.timestamp)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a serialisable dictionary (tamper-safe)."""
        from src.common.cost_value import cost_record_view_or_none

        view = cost_record_view_or_none(self)
        if view is not None:
            return view
        return {
            "record_id": "", "timestamp": 0.0,
            "category": CostCategory.API_CALLS.value,
            "amount": 0.0, "provider": "",
            "resource_id": None, "description": "",
            "metadata": {},
        }


@dataclass
class Budget:
    """A budget for a specific scope.

    Attributes:
        name: Budget name / scope identifier.
        limit: Maximum allowed spend.
        period: Budget period.
        category: Optional category this budget applies to (None = all).
        current_spend: Amount spent so far in the current period.
        alerts_fired: Set of alert thresholds already fired this period.
    """

    name: str
    limit: float
    period: AggregationPeriod = AggregationPeriod.MONTHLY
    category: Optional[CostCategory] = None
    current_spend: float = 0.0
    alerts_fired: set = field(default_factory=set)
    space_id: str = ""

    def __post_init__(self) -> None:
        from src.common.ratio_value import bounded_ratio
        from src.common.usage_value import (
            MAX_USAGE_MODEL_CHARS,
            usage_label_or_none, usage_space_or_none)

        name = usage_label_or_none(
            self.name, MAX_USAGE_MODEL_CHARS)
        if not name:
            raise ValueError("Budget name is invalid")
        self.name = name
        limit = _amount_or_none(self.limit)
        spend = _amount_or_none(self.current_spend)
        if limit is None or spend is None:
            raise ValueError(
                "Budget limit/spend must be finite, >= 0, bounded")
        self.limit = limit
        self.current_spend = spend
        period = _enum_or_none(AggregationPeriod, self.period)
        if period is None:
            raise ValueError("Budget period is invalid")
        self.period = period
        if self.category is not None:
            category = _enum_or_none(CostCategory, self.category)
            if category is None:
                raise ValueError("Budget category is invalid")
            self.category = category
        space = usage_space_or_none(self.space_id)
        if space is None:
            raise ValueError("Budget space_id is invalid")
        self.space_id = space
        if not isinstance(self.alerts_fired, (set, list, tuple)):
            raise ValueError("Budget alerts_fired is invalid")
        fired = set()
        for raw in self.alerts_fired:
            ratio = bounded_ratio(raw, low=0.0, high=1.0)
            if ratio is None or ratio == 0:
                raise ValueError("Budget alerts_fired is invalid")
            fired.add(ratio)
        self.alerts_fired = fired

    def evaluate(self, warn_percent: int = 80):
        """Paperclip engine verdict for current spend."""
        from src.common.ratio_value import percent_value
        from src.integrations.paperclip.budget_policy import (
            BudgetScopeType, BudgetWindowKind, evaluate_usd_budget)

        percent = percent_value(warn_percent)
        if percent is None:
            raise ValueError("warn_percent must be a finite percent in [0, 100]")
        from src.common.cost_value import cost_budget_view_or_none

        view = cost_budget_view_or_none(self)
        if view is None:
            raise ValueError("budget shape is invalid")
        space = view["space_id"]
        return evaluate_usd_budget(
            limit_usd=view["limit"],
            observed_usd=view["current_spend"],
            scope_type=(BudgetScopeType.SPACE if space
                        else BudgetScopeType.AGENT),
            scope_id=space or view["name"], space_id=space,
            warn_percent=max(1, min(99, round(percent))),
            window_kind=BudgetWindowKind.LIFETIME)

    @property
    def remaining(self) -> float:
        """Remaining budget; tampered shape reads 0."""
        try:
            return self.evaluate().remaining_amount / 1_000_000
        except Exception:
            return 0.0

    @property
    def utilization(self) -> float:
        """Ratio of spent to limit; tampered shape reads 1."""
        try:
            result = self.evaluate()
        except Exception:
            return 1.0
        if result.utilization_percent is None:
            return 0.0
        return result.utilization_percent / 100.0

    @property
    def is_over_budget(self) -> bool:
        """True if over limit; tampered shape fails closed."""
        try:
            return self.evaluate().remaining_amount < 0
        except Exception:
            return True

    def reset(self) -> None:
        """Reset spend and alerts for a new period."""
        self.current_spend = 0.0
        self.alerts_fired = set()


@dataclass
class CostAlert:
    """A cost alert triggered by a threshold crossing."""

    budget_name: str
    level: AlertLevel
    threshold_pct: float
    current_spend: float
    budget_limit: float
    message: str
    timestamp: float = field(default_factory=lambda: time.time())

    def __post_init__(self) -> None:
        from src.common.alert_value import (
            alert_epoch_or_none, alert_message_or_none,
            alert_name_or_none, alert_number_or_none)

        name = alert_name_or_none(self.budget_name)
        level = self.level if isinstance(self.level, AlertLevel) else None
        threshold = alert_number_or_none(
            self.threshold_pct, low=0.0, high=1000.0,
            exclusive_low=True)
        spend = alert_number_or_none(self.current_spend)
        limit = alert_number_or_none(
            self.budget_limit, exclusive_low=True)
        message = alert_message_or_none(self.message)
        stamp = alert_epoch_or_none(self.timestamp)
        if (name is None or level is None or threshold is None
                or spend is None or limit is None
                or message is None or stamp is None):
            raise ValueError("Cost alert is invalid")
        self.budget_name = name
        self.threshold_pct = threshold
        self.current_spend = spend
        self.budget_limit = limit
        self.message = message
        self.timestamp = stamp

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a serialisable dictionary (tamper-safe)."""
        from src.common.alert_value import (
            alert_epoch_or_none, alert_message_or_none,
            alert_name_or_none, alert_number_or_none)

        level = self.level if isinstance(self.level, AlertLevel) else None
        return {
            "budget_name": alert_name_or_none(self.budget_name) or "",
            "level": level.value if level else AlertLevel.INFO.value,
            "threshold_pct": alert_number_or_none(
                self.threshold_pct, low=0.0, high=1000.0,
                exclusive_low=True) or 0.0,
            "current_spend": alert_number_or_none(
                self.current_spend) or 0.0,
            "budget_limit": alert_number_or_none(
                self.budget_limit, exclusive_low=True) or 0.0,
            "message": alert_message_or_none(self.message) or "",
            "timestamp": alert_epoch_or_none(self.timestamp) or 0.0,
        }


@dataclass
class OptimizationSuggestion:
    """A cost optimization suggestion."""

    title: str
    description: str
    estimated_savings: float
    category: CostCategory
    priority: str = "medium"  # "low", "medium", "high"
    action_items: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        from src.common.cost_value import (
            cost_suggestion_view_or_none)

        view = cost_suggestion_view_or_none(self)
        if view is None:
            raise ValueError("optimization suggestion is invalid")
        self.title = view["title"]
        self.description = view["description"]
        self.estimated_savings = view["estimated_savings"]
        self.category = CostCategory(view["category"])
        self.priority = view["priority"]
        self.action_items = view["action_items"]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a serialisable dictionary (tamper-safe)."""
        from src.common.cost_value import (
            cost_suggestion_view_or_none)

        view = cost_suggestion_view_or_none(self)
        if view is not None:
            return view
        return {
            "title": "", "description": "",
            "estimated_savings": 0.0,
            "category": CostCategory.API_CALLS.value,
            "priority": "medium", "action_items": [],
        }


@dataclass
class CostForecast:
    """A simple cost forecast."""

    period: AggregationPeriod
    projected_cost: float
    historical_avg: float
    trend: str  # "increasing", "decreasing", "stable"
    confidence: float  # 0.0 - 1.0
    basis_points: int  # number of historical periods used

    def __post_init__(self) -> None:
        from src.common.cost_value import (
            cost_forecast_view_or_none)

        view = cost_forecast_view_or_none(self)
        if view is None:
            raise ValueError("cost forecast is invalid")
        self.period = AggregationPeriod(view["period"])
        self.projected_cost = view["projected_cost"]
        self.historical_avg = view["historical_avg"]
        self.trend = view["trend"]
        self.confidence = view["confidence"]
        self.basis_points = view["basis_points"]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a serialisable dictionary (tamper-safe)."""
        from src.common.cost_value import (
            cost_forecast_view_or_none)

        view = cost_forecast_view_or_none(self)
        if view is not None:
            return view
        return {
            "period": AggregationPeriod.MONTHLY.value,
            "projected_cost": 0.0, "historical_avg": 0.0,
            "trend": "stable", "confidence": 0.0,
            "basis_points": 0,
        }


# =====================================================================
# CostTracker
# =====================================================================


@dataclass
class CostTracker:
    """Central cost tracking and management service.

    Records cost entries, aggregates them by period, manages budgets,
    fires alerts, generates optimization suggestions, forecasts future
    costs, and can export data to CSV / JSON.
    """

    records: List[CostRecord] = field(default_factory=list)
    budgets: Dict[str, Budget] = field(default_factory=dict)
    alerts: List[CostAlert] = field(default_factory=list)
    alert_thresholds: List[float] = field(
        default_factory=lambda: [0.5, 0.8, 1.0]
    )
    currency: str = "USD"

    def __post_init__(self) -> None:
        from src.common.locale_value import currency_code_or_none
        from src.common.ratio_value import bounded_ratio

        # Currency judgement (currency-sweep 2026-12-26):
        # any junk label was accepted and amounts exported
        # under it. Blank falls back to USD; junk refuses.
        if isinstance(self.currency, str) \
                and not self.currency.strip():
            self.currency = "USD"
        else:
            code = currency_code_or_none(self.currency)
            if code is None:
                raise ValueError(
                    "currency must be a 3-letter code")
            self.currency = code

        if not isinstance(self.records, list) or any(
                not isinstance(r, CostRecord)
                for r in self.records):
            raise ValueError("records must be CostRecord list")
        if not isinstance(self.budgets, dict) or any(
                not isinstance(b, Budget)
                for b in self.budgets.values()):
            raise ValueError("budgets must be Budget dict")
        if not isinstance(self.alerts, list) or any(
                not isinstance(a, CostAlert)
                for a in self.alerts):
            raise ValueError("alerts must be CostAlert list")
        if not isinstance(self.alert_thresholds, (list, tuple)):
            raise ValueError(
                "alert_thresholds must be finite ratios in (0, 1]")
        thresholds: List[float] = []
        for raw in list(self.alert_thresholds):
            threshold = bounded_ratio(raw, low=0.0, high=1.0)
            if threshold is None or threshold == 0:
                raise ValueError(
                    "alert_thresholds must be finite ratios in (0, 1]")
            if threshold not in thresholds:
                thresholds.append(threshold)
        self.alert_thresholds = sorted(thresholds)

    # ------------------------------------------------------------------
    # Recording
    # ------------------------------------------------------------------

    def _clean_views(self):
        """Judged record views; junk/tampered rows skipped."""
        from src.common.cost_value import cost_record_view_or_none

        rows = self.records if isinstance(self.records, list) else []
        views = []
        for record in rows:
            if not isinstance(record, CostRecord):
                continue
            view = cost_record_view_or_none(record)
            if view is not None:
                views.append(view)
        return views


    def record_cost(
        self,
        category: CostCategory,
        amount: float,
        provider: str,
        resource_id: Optional[str] = None,
        description: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        timestamp: Optional[float] = None,
    ) -> CostRecord:
        """Record a cost entry and update relevant budgets.

        Args:
            category: Cost category.
            amount: Cost amount (must be non-negative).
            provider: Service provider name.
            resource_id: Optional resource identifier.
            description: Optional description.
            metadata: Optional key-value metadata.
            timestamp: Optional timestamp (defaults to now).

        Returns:
            The newly created ``CostRecord``.
        """
        record = CostRecord(
            category=category,
            amount=amount,
            provider=provider,
            resource_id=resource_id,
            description=description,
            metadata={} if metadata is None else metadata,
            timestamp=timestamp if timestamp is not None else time.time(),
        )
        self.records.append(record)
        self._update_budgets(record)
        return record

    def _update_budgets(self, record: CostRecord) -> None:
        """Update applicable budgets; tampered budgets skipped.

        A tampered spend/alerts shape must not crash
        record_cost after the record was appended."""
        from src.common.cost_value import cost_budget_view_or_none

        budgets = self.budgets if isinstance(
            self.budgets, dict) else {}
        for budget in list(budgets.values()):
            if not isinstance(budget, Budget):
                continue
            view = cost_budget_view_or_none(budget)
            if view is None:
                continue
            if view["category"] is not None and \
                    view["category"] != record.category.value:
                continue
            budget.current_spend = (
                view["current_spend"] + record.amount)
            budget.alerts_fired = set(view["alerts_fired"])
            self._check_budget_alerts(budget)

    # ------------------------------------------------------------------
    # Budget management
    # ------------------------------------------------------------------

    def set_budget(
        self,
        name: str,
        limit: float,
        period: AggregationPeriod = AggregationPeriod.MONTHLY,
        category: Optional[CostCategory] = None,
        space_id: str = "",
    ) -> Budget:
        """Create or update a budget.

        Args:
            name: Unique budget name.
            limit: Maximum allowed spend.
            period: Budget period.
            category: Optional category restriction.

        Returns:
            The ``Budget`` object.
        """
        budget = Budget(
            name=name,
            limit=limit,
            period=period,
            category=category,
            space_id=space_id,
        )
        existing = self.budgets.get(budget.name)
        if existing is not None:
            # Updating a budget must not reset spend/alerts:
            # re-setting the same budget erased 90/100 spend
            # and bypassed the cap.
            budget.current_spend = existing.current_spend
            budget.alerts_fired = set(existing.alerts_fired)
        self.budgets[budget.name] = budget
        return budget

    def get_budget(self, name: str) -> Optional[Budget]:
        """Get a budget by name."""
        return self.budgets.get(name) if isinstance(
            name, str) else None

    def reset_budget(self, name: str) -> bool:
        """Reset a budget's spend and alerts.  Returns False if not found."""
        budget = self.get_budget(name)
        if budget is None:
            return False
        budget.reset()
        return True

    def reset_all_budgets(self) -> None:
        """Reset all budgets."""
        for budget in self.budgets.values():
            budget.reset()

    # ------------------------------------------------------------------
    # Alerts
    # ------------------------------------------------------------------

    def _check_budget_alerts(self, budget: Budget) -> None:
        """Fire alerts per threshold, verdicts from Paperclip engine.

        Each threshold is an engine warn_percent evaluation; the
        100% threshold fires on remaining <= 0 (at/over limit),
        lower thresholds on engine warning status.
        """
        from src.common.cost_value import cost_budget_view_or_none
        from src.common.ratio_value import bounded_ratio

        view = cost_budget_view_or_none(budget)
        if view is None or view["limit"] <= 0:
            return
        raw_thresholds = self.alert_thresholds if isinstance(
            self.alert_thresholds, (list, tuple)) else []
        thresholds = sorted({
            ratio for raw in raw_thresholds
            if not isinstance(raw, bool)
            and (ratio := bounded_ratio(
                raw, low=0.0, high=1.0)) not in (None, 0.0)})
        for threshold in thresholds:
            if threshold in budget.alerts_fired:
                continue
            if threshold >= 1.0:
                fired = budget.evaluate().remaining_amount <= 0
            else:
                result = budget.evaluate(
                    warn_percent=max(1, min(99, round(threshold * 100))))
                fired = result.status.value == "warning"
            if not fired:
                continue
            budget.alerts_fired = set(view["alerts_fired"])
            budget.alerts_fired.add(threshold)
            view["alerts_fired"] = set(budget.alerts_fired)
            if threshold < 0.75:
                level = AlertLevel.INFO
            elif threshold < 1.0:
                level = AlertLevel.WARNING
            else:
                level = AlertLevel.CRITICAL
            pct = threshold * 100
            self.alerts.append(CostAlert(
                budget_name=budget.name,
                level=level,
                threshold_pct=pct,
                current_spend=budget.current_spend,
                budget_limit=budget.limit,
                message=(
                    f"Budget '{budget.name}' has reached {pct:.0f}% of "
                    f"its {budget.period.value} limit "
                    f"(${budget.current_spend:.2f} / ${budget.limit:.2f})."
                ),
            ))

    def recent_alerts(
        self,
        level: Optional[AlertLevel] = None,
        limit: int = 10,
    ) -> List[CostAlert]:
        """Return recent alerts, optionally filtered by level.

        Args:
            level: Optional alert level filter.
            limit: Maximum number of alerts to return (newest first).

        Returns:
            List of ``CostAlert`` objects, newest first.
        """
        from src.common.limit_value import clamped_limit

        from src.common.alert_value import alert_epoch_or_none

        rows = self.alerts if isinstance(self.alerts, list) else []
        result = [
            a for a in rows if isinstance(a, CostAlert)
            and isinstance(a.level, AlertLevel)
            and alert_epoch_or_none(a.timestamp) is not None]
        level_value = _enum_or_none(AlertLevel, level) \
            if level is not None else None
        if level is not None:
            result = [a for a in result if a.level == level_value]
        limit_value = clamped_limit(
            limit, default=10, low=0, high=10000)
        return sorted(result, key=lambda a: a.timestamp,
                      reverse=True)[:limit_value]

    # ------------------------------------------------------------------
    # Aggregation
    # ------------------------------------------------------------------

    def _period_key(self, ts: float, period: AggregationPeriod) -> str:
        """Generate a string key for a timestamp & period."""
        dt = datetime.fromtimestamp(ts)
        if period == AggregationPeriod.DAILY:
            return dt.strftime("%Y-%m-%d")
        elif period == AggregationPeriod.WEEKLY:
            # ISO week
            return f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}"
        else:  # monthly
            return dt.strftime("%Y-%m")

    def aggregate(
        self,
        period: AggregationPeriod = AggregationPeriod.DAILY,
        category: Optional[CostCategory] = None,
    ) -> Dict[str, float]:
        """Aggregate costs by time period.

        Args:
            period: Aggregation granularity.
            category: Optional category filter.

        Returns:
            Dict mapping period key string to total cost.
        """
        period_value = _enum_or_none(AggregationPeriod, period)
        if period_value is None:
            raise ValueError("aggregation period is invalid")
        category_value = _enum_or_none(CostCategory, category) \
            if category is not None else None
        result: Dict[str, float] = defaultdict(float)
        for view in self._clean_views():
            if category is not None and \
                    view["category"] != (
                        category_value.value
                        if category_value else None):
                continue
            key = self._period_key(view["timestamp"], period_value)
            result[key] += view["amount"]
        return dict(sorted(result.items()))

    def total_cost(
        self,
        category: Optional[CostCategory] = None,
        provider: Optional[str] = None,
    ) -> float:
        """Calculate total cost, optionally filtered.

        Args:
            category: Optional category filter.
            provider: Optional provider filter.

        Returns:
            Total cost amount.
        """
        category_value = _enum_or_none(CostCategory, category) \
            if category is not None else None
        total = 0.0
        for view in self._clean_views():
            if category is not None and \
                    view["category"] != (
                        category_value.value
                        if category_value else None):
                continue
            if provider is not None and view["provider"] != provider:
                continue
            total += view["amount"]
        return total

    def by_category(self) -> Dict[CostCategory, float]:
        """Return total cost broken down by category."""
        result: Dict[CostCategory, float] = defaultdict(float)
        for view in self._clean_views():
            result[CostCategory(view["category"])] += view["amount"]
        return dict(result)

    def by_provider(self) -> Dict[str, float]:
        """Return total cost broken down by provider."""
        result: Dict[str, float] = defaultdict(float)
        for view in self._clean_views():
            result[view["provider"]] += view["amount"]
        return dict(result)

    def by_model(self) -> Dict[str, float]:
        """Return total cost broken down by model.

        B组第二轮补，与 ``by_provider`` 对称。模型名取自记录
        ``metadata["model"]``（``CostRecord`` 没有一等 model 字段；
        模型是调用方写入 metadata 的约定，见 ``record_cost``）。
        没有带 model 的记录不计入（不编一个 "unknown" 桶充数）。
        """
        from src.common.usage_value import (
            MAX_USAGE_MODEL_CHARS, usage_label_or_none)

        result: Dict[str, float] = defaultdict(float)
        for view in self._clean_views():
            model = usage_label_or_none(
                view["metadata"].get("model"),
                MAX_USAGE_MODEL_CHARS)
            if not model:
                continue
            result[model] += view["amount"]
        return dict(result)

    # ------------------------------------------------------------------
    # Optimization suggestions
    # ------------------------------------------------------------------

    def get_optimization_suggestions(self) -> List[OptimizationSuggestion]:
        """Generate cost optimization suggestions based on recorded data.

        Uses heuristics to detect potential waste areas.  In production,
        this would be backed by ML models and detailed usage analysis.

        Returns:
            List of ``OptimizationSuggestion`` objects.
        """
        suggestions: List[OptimizationSuggestion] = []

        category_totals = self.by_category()

        # API cost optimization
        api_cost = category_totals.get(CostCategory.API_CALLS, 0.0)
        if api_cost > 0:
            suggestions.append(OptimizationSuggestion(
                title="Optimize API call batching",
                description=(
                    "Consider batching API calls and using request "
                    "caching to reduce the number of API calls."
                ),
                estimated_savings=api_cost * 0.15,
                category=CostCategory.API_CALLS,
                priority="medium",
                action_items=[
                    "Implement request-level caching",
                    "Batch multiple small requests together",
                    "Review unused API endpoints",
                ],
            ))

        # Compute cost optimization
        compute_cost = category_totals.get(CostCategory.COMPUTE, 0.0)
        if compute_cost > 0:
            suggestions.append(OptimizationSuggestion(
                title="Rightsize compute resources",
                description=(
                    "Review compute instance sizes and consider "
                    "downsizing underutilized resources."
                ),
                estimated_savings=compute_cost * 0.20,
                category=CostCategory.COMPUTE,
                priority="high",
                action_items=[
                    "Audit CPU/memory utilization",
                    "Consider spot instances for non-critical workloads",
                    "Schedule idle resources to shut down",
                ],
            ))

        # Storage cost optimization
        storage_cost = category_totals.get(CostCategory.STORAGE, 0.0)
        if storage_cost > 0:
            suggestions.append(OptimizationSuggestion(
                title="Storage lifecycle optimization",
                description=(
                    "Move infrequently accessed data to cheaper storage "
                    "tiers and clean up orphaned resources."
                ),
                estimated_savings=storage_cost * 0.25,
                category=CostCategory.STORAGE,
                priority="low",
                action_items=[
                    "Enable lifecycle policies for old data",
                    "Identify and remove duplicate data",
                    "Compress historical data",
                ],
            ))

        # Budget-based suggestions (tampered budgets skipped:
        # fail-closed over-read must not fabricate savings)
        from src.common.cost_value import cost_budget_view_or_none

        budgets = self.budgets if isinstance(
            self.budgets, dict) else {}
        for budget in list(budgets.values()):
            if not isinstance(budget, Budget):
                continue
            view = cost_budget_view_or_none(budget)
            if view is None:
                continue
            if budget.is_over_budget:
                suggestions.append(OptimizationSuggestion(
                    title=f"Budget exceeded: {budget.name}",
                    description=(
                        f"Budget '{budget.name}' is over its "
                        f"{budget.period.value} limit by "
                        f"${budget.current_spend - budget.limit:.2f}."
                    ),
                    estimated_savings=(
                        view["current_spend"] - view["limit"]),
                    category=(
                        CostCategory(view["category"])
                        if view["category"]
                        else CostCategory.API_CALLS),
                    priority="high",
                    action_items=[
                        "Review recent cost spikes",
                        "Implement rate limiting",
                        "Consider cheaper alternatives",
                    ],
                ))

        return suggestions

    # ------------------------------------------------------------------
    # Forecasting
    # ------------------------------------------------------------------

    def forecast_cost(
        self,
        period: AggregationPeriod = AggregationPeriod.MONTHLY,
    ) -> CostForecast:
        """Forecast next period via the single forecast authority.

        Delegates to ``src.common.forecast.forecast_series`` (TS
        dual-engine least squares); the hand-written half-average trend and
        fixed +/-10% projection were deleted (V5-V10 advance B).
        Aggregated keys are time-ordered before forecasting.
        """
        from src.common.forecast import forecast_series

        period_value = _enum_or_none(AggregationPeriod, period)
        if period_value is None:
            raise ValueError("forecast period is invalid")
        period = period_value
        aggregated = self.aggregate(period)
        values = [aggregated[k] for k in sorted(aggregated)]
        result = forecast_series(values, steps=1)
        return CostForecast(
            period=period,
            projected_cost=round(result.projected[0], 2),
            historical_avg=round(result.historical_avg, 2),
            trend=result.trend,
            confidence=round(result.confidence, 2),
            basis_points=result.basis_points,
        )

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def to_csv(self) -> str:
        """Export all cost records as CSV.

        Returns:
            CSV string with all cost records.
        """
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "record_id", "timestamp", "category", "amount",
            "provider", "resource_id", "description",
        ])

        def _cell(value):
            text = value if isinstance(value, str) else value
            # Spreadsheet formula injection: provider/description
            # starting =,+,-,@ executed on open.
            if isinstance(text, str) and text[:1] in (
                    "=", "+", "-", "@", "\t", "\r"):
                return "'" + text
            return text

        for view in self._clean_views():
            writer.writerow([
                _cell(view["record_id"]),
                view["timestamp"],
                view["category"],
                view["amount"],
                _cell(view["provider"]),
                _cell(view["resource_id"] or ""),
                _cell(view["description"]),
            ])
        return output.getvalue()

    def to_json(self, indent: int = 2) -> str:
        """Export all cost data as JSON.

        Includes records, budgets, and alerts.

        Args:
            indent: JSON indentation level.

        Returns:
            JSON string.
        """
        from src.common.cost_value import cost_budget_view_or_none
        from src.common.locale_value import currency_code_or_none

        views = self._clean_views()
        budgets = self.budgets if isinstance(
            self.budgets, dict) else {}
        budget_data = {}
        for name, budget in budgets.items():
            if not isinstance(budget, Budget):
                continue
            view = cost_budget_view_or_none(budget)
            if view is None:
                continue
            budget_data[view["name"]] = {
                "limit": view["limit"],
                "period": view["period"],
                "category": view["category"],
                "current_spend": view["current_spend"],
                "remaining": budget.remaining,
                "utilization": budget.utilization,
                "is_over_budget": budget.is_over_budget,
            }
        alerts = self.alerts if isinstance(self.alerts, list) else []
        data = {
            "currency": currency_code_or_none(
                self.currency) or "USD",
            "total_records": len(views),
            "total_cost": self.total_cost(),
            "records": views,
            "budgets": budget_data,
            "alerts": [a.to_dict() for a in alerts
                       if isinstance(a, CostAlert)],
            "by_category": {
                cat.value: amt for cat, amt in self.by_category().items()
            },
            "by_provider": self.by_provider(),
        }
        from src.common.limit_value import clamped_limit

        indent_value = clamped_limit(
            indent, default=2, low=0, high=8)
        return json.dumps(data, indent=indent_value,
                          allow_nan=False)

    def export_to_file(self, filepath: Path, fmt: str = "json") -> Path:
        """Export cost data to a file.

        Args:
            filepath: Path to the output file.
            fmt: Export format ("json" or "csv").

        Returns:
            The path to the written file.
        """
        if not isinstance(filepath, (str, Path)) or (
                isinstance(filepath, str)
                and not filepath.strip()):
            raise ValueError("export filepath is invalid")
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        fmt_value = fmt.strip().lower() \
            if isinstance(fmt, str) else ""
        if fmt_value == "csv":
            content = self.to_csv()
        elif fmt_value == "json":
            content = self.to_json()
        else:
            raise ValueError("export format must be json or csv")

        filepath.write_text(content, encoding="utf-8")
        return filepath
