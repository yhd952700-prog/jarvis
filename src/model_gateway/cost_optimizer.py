"""Cost Optimizer for Model Gateway.

Cost optimization features:
- Token usage tracking per model, user, project
- Cost calculation (prompt + completion tokens)
- Cost projection for tasks
- OptimizerBudget tracking per project/user
- Cost-saving recommendations
- Prompt caching mechanism
- Batch request optimization
- Cost anomaly detection
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from src.common.cost_value import (
    MAX_COST_ENTITY_CHARS,
    MAX_COST_MODEL_CHARS,
    cost_count_or_none,
    cost_label_or_none,
    cost_metadata_or_empty,
    cost_money_or_none,
    cost_optimizer_period_or_none,
    cost_threshold_or_none,
    cost_tokens_or_none,
    cost_total_or_none,
)
from src.common.restart_value import judged_flag

from .provider_normalization import Pricing, UnpricedModelError, estimate_cost


def _label(value: Any, cap: int, what: str) -> str:
    label = cost_label_or_none(value, cap)
    if label is None:
        raise ValueError(f"{what} must be a single-line name")
    return label


def _optional_label(value: Any, cap: int, what: str) -> Optional[str]:
    if value is None:
        return None
    return _label(value, cap, what)


def _money(value: Any, what: str) -> float:
    amount = cost_money_or_none(value)
    if amount is None:
        raise ValueError(f"{what} must be finite and >= 0")
    return amount


def _count(value: Any, what: str, *, minimum: int = 0,
           cap: int = 1_000_000_000) -> int:
    count = cost_count_or_none(value, minimum=minimum, cap=cap)
    if count is None:
        raise ValueError(f"{what} must be an int in range")
    return count


class BudgetPeriod(str, Enum):
    """OptimizerBudget tracking periods."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class CostAnomalySeverity(str, Enum):
    """Severity levels for cost anomalies."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class TokenUsageRecord:
    """Record of token usage for a request.

    Attributes:
        record_id: Unique record identifier
        model_id: Model used
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        cost: Total cost in dollars
        user_id: User who made the request
        project_id: Project associated with the request
        timestamp: When the request was made
        task_type: Type of task performed
        cache_hit: Whether the request hit cache
        metadata: Additional metadata
    """

    record_id: str = field(default_factory=lambda: str(uuid4()))
    model_id: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    cost: float = 0.0
    user_id: Optional[str] = None
    project_id: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    task_type: str = ""
    cache_hit: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        """Total tokens used; garbage counts read 0, never crash."""
        total = 0
        for value in (self.input_tokens, self.output_tokens):
            tokens = cost_tokens_or_none(value)
            if tokens is not None:
                total += tokens
        return total


@dataclass
class OptimizerBudget:
    """OptimizerBudget configuration for a project or user.

    Attributes:
        budget_id: Unique budget identifier
        entity_type: Type of entity (user, project, organization)
        entity_id: Entity identifier
        period: OptimizerBudget period
        limit: OptimizerBudget limit in dollars
        spent: Amount spent in current period
        threshold: Alert threshold (fraction of limit, e.g., 0.8 for 80%)
        alerts_enabled: Whether budget alerts are enabled
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    budget_id: str = field(default_factory=lambda: str(uuid4()))
    entity_type: str = "project"
    entity_id: str = ""
    period: BudgetPeriod = BudgetPeriod.MONTHLY
    limit: float = 100.0
    spent: float = 0.0
    threshold: float = 0.8
    alerts_enabled: bool = True
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def usage_ratio(self) -> float:
        """Fraction of budget used; garbage reads full (fail closed)."""
        limit = cost_money_or_none(self.limit)
        spent = cost_total_or_none(self.spent)
        if limit is None or spent is None:
            return 1.0
        if limit <= 0:
            return 0.0
        return spent / limit

    @property
    def remaining(self) -> float:
        """Remaining budget; garbage reads none left."""
        limit = cost_money_or_none(self.limit)
        spent = cost_total_or_none(self.spent)
        if limit is None or spent is None:
            return 0.0
        return max(0.0, limit - spent)

    @property
    def is_over_budget(self) -> bool:
        """Whether exceeded; garbage spent/limit fail closed."""
        limit = cost_money_or_none(self.limit)
        spent = cost_total_or_none(self.spent)
        if limit is None or spent is None:
            return True
        return spent > limit

    @property
    def is_near_limit(self) -> bool:
        """Whether usage is near the budget limit."""
        threshold = cost_threshold_or_none(self.threshold)
        if threshold is None:
            return True
        return self.usage_ratio >= threshold


@dataclass
class CostSavingRecommendation:
    """A cost-saving recommendation.

    Attributes:
        recommendation_id: Unique identifier
        category: Recommendation category
        title: Short title
        description: Detailed description
        estimated_savings: Estimated monthly savings in dollars
        confidence: Confidence in the recommendation (0-1)
        effort: Implementation effort (low, medium, high)
        actionable: Whether the recommendation is actionable
        metadata: Additional data
    """

    recommendation_id: str = field(default_factory=lambda: str(uuid4()))
    category: str = ""
    title: str = ""
    description: str = ""
    estimated_savings: float = 0.0
    confidence: float = 0.5
    effort: str = "medium"
    actionable: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CostAnomaly:
    """Detected cost anomaly.

    Attributes:
        anomaly_id: Unique identifier
        severity: Anomaly severity
        description: Description of the anomaly
        expected_cost: Expected cost for the period
        actual_cost: Actual cost
        deviation_ratio: Ratio of actual to expected
        detected_at: Detection timestamp
        entity_type: Affected entity type
        entity_id: Affected entity ID
        metadata: Additional data
    """

    anomaly_id: str = field(default_factory=lambda: str(uuid4()))
    severity: CostAnomalySeverity = CostAnomalySeverity.MEDIUM
    description: str = ""
    expected_cost: float = 0.0
    actual_cost: float = 0.0
    deviation_ratio: float = 1.0
    detected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    entity_type: str = ""
    entity_id: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BatchRequestPlan:
    """Plan for batching requests.

    Attributes:
        plan_id: Unique identifier
        original_requests: Number of original requests
        batched_requests: Number of batched requests
        estimated_savings: Estimated cost savings
        batch_size: Size of each batch
        model_id: Target model ID
    """

    plan_id: str = field(default_factory=lambda: str(uuid4()))
    original_requests: int = 0
    batched_requests: int = 0
    estimated_savings: float = 0.0
    batch_size: int = 10
    model_id: str = ""


class CostOptimizer:
    """Cost optimizer for model gateway.

    Tracks usage, manages budgets, detects anomalies, and provides
    cost-saving recommendations.

    Usage:
        optimizer = CostOptimizer()
        optimizer.track_usage(TokenUsageRecord(model_id="gpt-4", ...))
        savings = optimizer.get_recommendations(project_id="my-project")
    """

    def __init__(self) -> None:
        """Initialize the cost optimizer."""
        self._usage_history: List[TokenUsageRecord] = []
        self._budgets: Dict[str, OptimizerBudget] = {}
        self._anomalies: List[CostAnomaly] = []
        self._cost_per_model: Dict[str, Dict[str, float]] = {}
        self._model_cost_per_1k: Dict[str, Tuple[float, float]] = {}

        # Cache statistics
        self._cache_hits: int = 0
        self._cache_misses: int = 0
        self._cache_savings: float = 0.0

        # Batch statistics
        self._batches_processed: int = 0
        self._batch_savings: float = 0.0

    # ------------------------------------------------------------------
    # Model cost configuration
    # ------------------------------------------------------------------

    def set_model_cost(
        self, model_id: str, cost_per_1k_input: float, cost_per_1k_output: float
    ) -> None:
        """Set the cost configuration for a model.

        Args:
            model_id: Model identifier
            cost_per_1k_input: Cost per 1K input tokens
            cost_per_1k_output: Cost per 1K output tokens
        """
        model = _label(model_id, MAX_COST_MODEL_CHARS, "model_id")
        price_in = _money(cost_per_1k_input, "cost_per_1k_input")
        price_out = _money(cost_per_1k_output, "cost_per_1k_output")
        self._model_cost_per_1k[model] = (price_in, price_out)

    def get_model_cost(
        self, model_id: str
    ) -> Optional[Tuple[float, float]]:
        """Get the cost configuration for a model.

        Returns ``None`` when the model is unpriced — unpriced is never
        reported as a (0.0, 0.0) price.
        """
        model = cost_label_or_none(model_id, MAX_COST_MODEL_CHARS)
        if model is None:
            return None
        configured = self._model_cost_per_1k.get(model)
        if configured is None:
            return None
        price_in = cost_money_or_none(configured[0])
        price_out = cost_money_or_none(configured[1])
        if price_in is None or price_out is None:
            return None
        return (price_in, price_out)

    def calculate_cost(
        self,
        model_id: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Calculate the cost for a request.

        Args:
            model_id: Model identifier
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Total cost in dollars
        """
        model = _label(model_id, MAX_COST_MODEL_CHARS, "model_id")
        tokens_in = cost_tokens_or_none(input_tokens)
        tokens_out = cost_tokens_or_none(output_tokens)
        if tokens_in is None or tokens_out is None:
            raise ValueError("token counts must be non-negative ints")
        configured = self.get_model_cost(model)
        pricing = (
            None
            if configured is None
            else Pricing(input_per_1k=configured[0], output_per_1k=configured[1])
        )
        try:
            return estimate_cost(
                pricing, input_tokens=tokens_in, output_tokens=tokens_out
            )
        except UnpricedModelError as exc:
            raise UnpricedModelError(
                f"model '{model}' has no pricing configured; "
                "refusing to cost it as 0"
            ) from exc

    # ------------------------------------------------------------------
    # Usage tracking
    # ------------------------------------------------------------------

    def track_usage(self, record: TokenUsageRecord) -> None:
        """Track a token usage record.

        Args:
            record: Usage record to track
        """
        if not isinstance(record, TokenUsageRecord):
            raise ValueError("record must be a TokenUsageRecord")
        record.model_id = _label(
            record.model_id, MAX_COST_MODEL_CHARS, "model_id")
        record.record_id = _label(
            record.record_id, MAX_COST_ENTITY_CHARS, "record_id")
        for field_name in ("input_tokens", "output_tokens"):
            tokens = cost_tokens_or_none(getattr(record, field_name))
            if tokens is None:
                raise ValueError(
                    f"{field_name} must be a non-negative int")
            setattr(record, field_name, tokens)
        record.cost = _money(record.cost, "cost")
        record.user_id = _optional_label(
            record.user_id, MAX_COST_ENTITY_CHARS, "user_id")
        record.project_id = _optional_label(
            record.project_id, MAX_COST_ENTITY_CHARS, "project_id")
        record.timestamp = _label(record.timestamp, 64, "timestamp")
        record.task_type = cost_label_or_none(
            record.task_type, MAX_COST_ENTITY_CHARS,
            required=False) or ""
        record.cache_hit = judged_flag(record.cache_hit)
        record.metadata = cost_metadata_or_empty(record.metadata)
        if record.cost == 0.0 and record.model_id in self._model_cost_per_1k:
            record.cost = self.calculate_cost(
                record.model_id, record.input_tokens, record.output_tokens
            )

        self._usage_history.append(record)

        # Update per-model stats
        if record.model_id not in self._cost_per_model:
            self._cost_per_model[record.model_id] = {
                "total_cost": 0.0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "request_count": 0,
            }

        stats = self._cost_per_model[record.model_id]
        stats["total_cost"] += record.cost
        stats["total_input_tokens"] += record.input_tokens
        stats["total_output_tokens"] += record.output_tokens
        stats["request_count"] += 1

        # Update budgets
        self._update_budgets(record)

        # Update cache stats
        if record.cache_hit:
            self._cache_hits += 1
            self._cache_savings += record.cost
        else:
            self._cache_misses += 1

    def _judged_rows(self) -> List[TokenUsageRecord]:
        """Stored rows that still pass shape judgement.

        Tampered/stock garbage rows skip; they never crash or
        poison aggregates, and are not rewritten or deleted."""
        rows = []
        for record in self._usage_history:
            if not isinstance(record, TokenUsageRecord):
                continue
            if cost_label_or_none(
                    record.model_id, MAX_COST_MODEL_CHARS) is None:
                continue
            if cost_tokens_or_none(record.input_tokens) is None:
                continue
            if cost_tokens_or_none(record.output_tokens) is None:
                continue
            if cost_total_or_none(record.cost) is None:
                continue
            if cost_label_or_none(record.timestamp, 64) is None:
                continue
            rows.append(record)
        return rows

    def get_usage(
        self,
        *,
        model_id: Optional[str] = None,
        user_id: Optional[str] = None,
        project_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Get aggregated usage statistics.

        Args:
            model_id: Filter by model ID
            user_id: Filter by user ID
            project_id: Filter by project ID
            start_time: Start of time range
            end_time: End of time range

        Returns:
            Aggregated usage statistics
        """
        records = self._judged_rows()

        for value, attr in ((model_id, "model_id"),
                            (user_id, "user_id"),
                            (project_id, "project_id")):
            if value is not None:
                label = cost_label_or_none(
                    value, MAX_COST_MODEL_CHARS)
                if label is None:
                    records = []
                    break
                records = [r for r in records
                           if getattr(r, attr) == label]
        for bound, keep in ((start_time, "ge"), (end_time, "le")):
            if bound is None:
                continue
            if isinstance(bound, datetime):
                bound_str = bound.isoformat()
            else:
                bound_str = cost_label_or_none(bound, 64)
            if bound_str is None:
                records = []
                break
            if keep == "ge":
                records = [r for r in records
                           if r.timestamp >= bound_str]
            else:
                records = [r for r in records
                           if r.timestamp <= bound_str]

        total_cost = sum(r.cost for r in records)
        total_input = sum(r.input_tokens for r in records)
        total_output = sum(r.output_tokens for r in records)

        return {
            "request_count": len(records),
            "total_cost": total_cost,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "avg_cost_per_request": total_cost / len(records) if records else 0.0,
            "cache_hit_count": sum(
                1 for r in records if judged_flag(r.cache_hit)),
        }

    # ------------------------------------------------------------------
    # OptimizerBudget management
    # ------------------------------------------------------------------

    def set_budget(
        self,
        entity_id: str,
        limit: float,
        *,
        entity_type: str = "project",
        period: BudgetPeriod = BudgetPeriod.MONTHLY,
        threshold: float = 0.8,
    ) -> OptimizerBudget:
        """Set a budget for an entity.

        Args:
            entity_id: Entity identifier
            limit: OptimizerBudget limit in dollars
            entity_type: Type of entity
            period: OptimizerBudget period
            threshold: Alert threshold fraction

        Returns:
            Created or updated budget
        """
        entity = _label(entity_id, MAX_COST_ENTITY_CHARS, "entity_id")
        kind = _label(entity_type, MAX_COST_ENTITY_CHARS, "entity_type")
        cap = _money(limit, "limit")
        period_word = cost_optimizer_period_or_none(period)
        if period_word is None:
            raise ValueError("period must be a budget period")
        ratio = cost_threshold_or_none(threshold)
        if ratio is None:
            raise ValueError("threshold must be a unit ratio")
        key = f"{kind}:{entity}"
        if key in self._budgets:
            budget = self._budgets[key]
            budget.limit = cap
            budget.period = BudgetPeriod(period_word)
            budget.threshold = ratio
            budget.updated_at = datetime.now(timezone.utc).isoformat()
        else:
            budget = OptimizerBudget(
                entity_type=kind,
                entity_id=entity,
                limit=cap,
                period=BudgetPeriod(period_word),
                threshold=ratio,
            )
            self._budgets[key] = budget
        return budget

    def get_budget(
        self, entity_id: str, *, entity_type: str = "project"
    ) -> Optional[OptimizerBudget]:
        """Get the budget for an entity.

        Args:
            entity_id: Entity identifier
            entity_type: Type of entity

        Returns:
            OptimizerBudget if found, None otherwise
        """
        entity = cost_label_or_none(entity_id, MAX_COST_ENTITY_CHARS)
        kind = cost_label_or_none(entity_type, MAX_COST_ENTITY_CHARS)
        if entity is None or kind is None:
            return None
        return self._budgets.get(f"{kind}:{entity}")

    def _update_budgets(self, record: TokenUsageRecord) -> None:
        """Update budget spending from a usage record."""
        cost = cost_total_or_none(record.cost)
        if cost is None:
            return
        for key, budget in list(self._budgets.items()):
            if not isinstance(key, str) or ":" not in key:
                continue
            entity_type, entity_id = key.split(":", 1)
            if entity_type == "project" and record.project_id == entity_id:
                spent = cost_total_or_none(budget.spent)
                if spent is not None:
                    budget.spent = spent + cost
            elif entity_type == "user" and record.user_id == entity_id:
                spent = cost_total_or_none(budget.spent)
                if spent is not None:
                    budget.spent = spent + cost

    def check_budget(
        self,
        entity_id: str,
        *,
        entity_type: str = "project",
        request_cost: float = 0.0,
    ) -> Dict[str, Any]:
        """Check if a request would exceed the budget.

        Args:
            entity_id: Entity identifier
            entity_type: Type of entity
            request_cost: Cost of the proposed request

        Returns:
            OptimizerBudget check result with status details
        """
        budget = self.get_budget(entity_id, entity_type=entity_type)
        if not budget:
            return {"allowed": True, "reason": "no_budget_set"}

        limit = cost_money_or_none(budget.limit)
        spent = cost_total_or_none(budget.spent)
        threshold = cost_threshold_or_none(budget.threshold)
        requested = cost_money_or_none(request_cost)
        if limit is None or spent is None or threshold is None \
                or requested is None:
            return {"allowed": False, "reason": "invalid_budget"}

        projected = spent + requested

        if projected > limit:
            return {
                "allowed": False,
                "reason": "over_budget",
                "budget": limit,
                "spent": spent,
                "projected": projected,
                "deficit": projected - limit,
            }
        elif projected >= limit * threshold:
            return {
                "allowed": True,
                "reason": "near_limit",
                "budget": limit,
                "spent": spent,
                "projected": projected,
                "remaining": limit - projected,
            }
        else:
            return {
                "allowed": True,
                "reason": "within_budget",
                "budget": limit,
                "spent": spent,
                "remaining": budget.remaining,
            }

    # ------------------------------------------------------------------
    # Cost projection
    # ------------------------------------------------------------------

    def project_cost(
        self,
        model_id: str,
        num_requests: int,
        avg_input_tokens: int,
        avg_output_tokens: int,
    ) -> Dict[str, Any]:
        """Project the cost for a given workload.

        Args:
            model_id: Model identifier
            num_requests: Number of requests
            avg_input_tokens: Average input tokens per request
            avg_output_tokens: Average output tokens per request

        Returns:
            Cost projection details
        """
        model = _label(model_id, MAX_COST_MODEL_CHARS, "model_id")
        requests = _count(num_requests, "num_requests")
        avg_in = cost_tokens_or_none(avg_input_tokens)
        avg_out = cost_tokens_or_none(avg_output_tokens)
        if avg_in is None or avg_out is None:
            raise ValueError("avg token counts must be non-negative ints")
        total_input = requests * avg_in
        total_output = requests * avg_out
        # Unpriced models raise (never projected as costing 0).
        total_cost = self.calculate_cost(model, total_input, total_output)

        return {
            "model_id": model,
            "num_requests": requests,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "total_cost": total_cost,
            "avg_cost_per_request": total_cost / requests
            if requests
            else 0.0,
        }

    # ------------------------------------------------------------------
    # Cost-saving recommendations
    # ------------------------------------------------------------------

    def get_recommendations(
        self,
        *,
        project_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[CostSavingRecommendation]:
        """Generate cost-saving recommendations.

        Args:
            project_id: Project to analyze
            user_id: User to analyze

        Returns:
            List of recommendations sorted by estimated savings
        """
        recommendations: List[CostSavingRecommendation] = []

        # Get relevant usage data
        usage = self.get_usage(project_id=project_id, user_id=user_id)

        # Recommendation: Use smaller model where possible
        if usage["request_count"] > 10:
            recommendations.append(
                CostSavingRecommendation(
                    category="model_selection",
                    title="Consider using economy-tier model for simple tasks",
                    description=(
                        "Based on your usage pattern, many requests could be "
                        "handled by a cheaper economy-tier model, resulting in "
                        "significant cost savings for simple text generation tasks."
                    ),
                    estimated_savings=usage["total_cost"] * 0.3,
                    confidence=0.6,
                    effort="medium",
                )
            )

        # Recommendation: Implement caching
        if usage["request_count"] > 50 and self._cache_hits == 0:
            recommendations.append(
                CostSavingRecommendation(
                    category="caching",
                    title="Enable prompt caching for repeated queries",
                    description=(
                        "No cache hits detected. Implementing semantic caching "
                        "for repeated or similar queries could reduce costs "
                        "by serving cached responses."
                    ),
                    estimated_savings=usage["total_cost"] * 0.15,
                    confidence=0.5,
                    effort="low",
                )
            )

        # Recommendation: Batch similar requests
        if usage["request_count"] > 100:
            recommendations.append(
                CostSavingRecommendation(
                    category="batching",
                    title="Batch independent requests to reduce overhead",
                    description=(
                        "Your high request volume could benefit from batch "
                        "processing. Combining similar independent requests "
                        "reduces per-request overhead and improves throughput."
                    ),
                    estimated_savings=usage["total_cost"] * 0.1,
                    confidence=0.7,
                    effort="high",
                )
            )

        # Recommendation: Reduce output tokens
        if usage["total_output_tokens"] > usage["total_input_tokens"] * 0.5:
            recommendations.append(
                CostSavingRecommendation(
                    category="output_optimization",
                    title="Optimize prompts to reduce output token usage",
                    description=(
                        "Output tokens account for a large portion of your cost. "
                        "Consider using more specific prompts to generate shorter "
                        "responses, or set lower max_tokens limits."
                    ),
                    estimated_savings=usage["total_cost"] * 0.2,
                    confidence=0.65,
                    effort="low",
                )
            )

        # Sort by estimated savings descending
        recommendations.sort(key=lambda r: r.estimated_savings, reverse=True)
        return recommendations

    # ------------------------------------------------------------------
    # Batch optimization
    # ------------------------------------------------------------------

    def plan_batch(
        self,
        model_id: str,
        num_requests: int,
        avg_input_tokens: int,
        avg_output_tokens: int,
        batch_size: int = 10,
    ) -> BatchRequestPlan:
        """Create a batch optimization plan.

        Args:
            model_id: Model identifier
            num_requests: Number of requests to batch
            avg_input_tokens: Average input tokens per request
            avg_output_tokens: Average output tokens per request
            batch_size: Desired batch size

        Returns:
            Batch request plan with savings estimate
        """
        import math

        model = _label(model_id, MAX_COST_MODEL_CHARS, "model_id")
        requests = _count(num_requests, "num_requests")
        size = _count(batch_size, "batch_size", minimum=1)
        batched_requests = math.ceil(requests / size)
        overhead_factor = 0.9  # 10% savings from batching

        projection = self.project_cost(
            model, requests, avg_input_tokens, avg_output_tokens
        )
        baseline_cost = projection["total_cost"]
        batched_cost = baseline_cost * overhead_factor

        processed = cost_count_or_none(self._batches_processed)
        savings = cost_total_or_none(self._batch_savings)
        self._batches_processed = (processed or 0) + batched_requests
        self._batch_savings = (savings or 0.0) + (
            baseline_cost - batched_cost)

        return BatchRequestPlan(
            original_requests=requests,
            batched_requests=batched_requests,
            estimated_savings=baseline_cost - batched_cost,
            batch_size=size,
            model_id=model,
        )

    # ------------------------------------------------------------------
    # Anomaly detection
    # ------------------------------------------------------------------

    def detect_anomalies(
        self,
        *,
        window_days: int = 7,
        threshold_ratio: float = 2.0,
    ) -> List[CostAnomaly]:
        """Detect cost anomalies.

        Args:
            window_days: Number of days to use as baseline
            threshold_ratio: Ratio above baseline to flag as anomaly

        Returns:
            List of detected anomalies
        """
        anomalies: List[CostAnomaly] = []
        days = cost_count_or_none(window_days, cap=3650)
        ratio_cap = cost_money_or_none(threshold_ratio)
        if days is None or ratio_cap is None or ratio_cap <= 0:
            return anomalies
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(days=days)
        window_start_str = window_start.isoformat()

        # Calculate daily average for the window
        window_records = [
            r for r in self._judged_rows()
            if r.timestamp >= window_start_str
        ]

        if len(window_records) < 3:
            return anomalies

        # Group by day
        daily_costs: Dict[str, float] = {}
        for record in window_records:
            day = record.timestamp[:10]  # YYYY-MM-DD
            daily_costs[day] = daily_costs.get(day, 0.0) + record.cost

        if not daily_costs:
            return anomalies

        avg_daily = sum(daily_costs.values()) / len(daily_costs)
        max_daily = max(daily_costs.values()) if daily_costs else 0.0

        if avg_daily > 0 and max_daily > avg_daily * ratio_cap:
            severity = CostAnomalySeverity.MEDIUM
            ratio = max_daily / avg_daily
            if ratio > 5.0:
                severity = CostAnomalySeverity.CRITICAL
            elif ratio > 3.0:
                severity = CostAnomalySeverity.HIGH

            anomaly = CostAnomaly(
                severity=severity,
                description=(
                    f"Daily cost spike detected: peak of ${max_daily:.2f} "
                    f"vs average of ${avg_daily:.2f} "
                    f"({ratio:.1f}x above baseline)"
                ),
                expected_cost=avg_daily,
                actual_cost=max_daily,
                deviation_ratio=ratio,
                entity_type="global",
                entity_id="all",
            )
            anomalies.append(anomaly)
            self._anomalies.append(anomaly)

        return anomalies

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get cost optimizer statistics.

        Returns:
            Dictionary of statistics
        """
        rows = self._judged_rows()
        hits = cost_count_or_none(self._cache_hits) or 0
        misses = cost_count_or_none(self._cache_misses) or 0
        per_model = {}
        if isinstance(self._cost_per_model, dict):
            for model, stats in self._cost_per_model.items():
                label = cost_label_or_none(model, MAX_COST_MODEL_CHARS)
                if label is None or not isinstance(stats, dict):
                    continue
                per_model[label] = {
                    "total_cost": cost_total_or_none(
                        stats.get("total_cost")) or 0.0,
                    "total_input_tokens": cost_count_or_none(
                        stats.get("total_input_tokens"),
                        cap=10 ** 15) or 0,
                    "total_output_tokens": cost_count_or_none(
                        stats.get("total_output_tokens"),
                        cap=10 ** 15) or 0,
                    "request_count": cost_count_or_none(
                        stats.get("request_count")) or 0,
                }
        return {
            "total_usage_records": len(rows),
            "total_cost": sum(r.cost for r in rows),
            "models_tracked": len(per_model),
            "budgets_configured": len(self._budgets)
            if isinstance(self._budgets, dict) else 0,
            "anomalies_detected": len(self._anomalies)
            if isinstance(self._anomalies, list) else 0,
            "cache_hits": hits,
            "cache_misses": misses,
            "cache_hit_rate": (
                hits / (hits + misses) if (hits + misses) > 0 else 0.0
            ),
            "cache_savings": cost_total_or_none(
                self._cache_savings) or 0.0,
            "batches_processed": cost_count_or_none(
                self._batches_processed) or 0,
            "batch_savings": cost_total_or_none(
                self._batch_savings) or 0.0,
            "cost_per_model": per_model,
        }

    def __repr__(self) -> str:
        rows = self._judged_rows()
        total_cost = sum(r.cost for r in rows)
        return (
            f"CostOptimizer(records={len(rows)}, "
            f"total_cost=${total_cost:.2f})"
        )
