"""Cost management module for Phase 6 SRE.

Budget verdicts delegate to the single Paperclip budget_policy
engine (core-fusion batch2 B); the former duplicate threshold
comparisons were deleted. This module keeps provider usage
records and pricing aggregation only.
"""

import time
from dataclasses import dataclass, field
from typing import Dict, Any
from enum import Enum


class Provider(Enum):
    """LLM providers for cost tracking."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    SELF_HOST = "self_host"
    MOCK = "mock"


@dataclass
class UsageRecord:
    """A usage record for cost tracking."""
    provider: Provider
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    timestamp: float = field(default_factory=lambda: time.time())

    def __post_init__(self) -> None:
        from src.common.cost_value import validate_usage_record
        validate_usage_record(self, Provider, with_timestamp=True)


@dataclass
class BudgetPolicy:
    """A budget policy for cost control (adapter over Paperclip engine)."""
    name: str
    max_cost: float = 100.0
    max_tokens: int = 100000
    provider: Provider = Provider.OPENAI
    period: str = "monthly"  # daily, weekly, monthly
    space_id: str = ""

    def __post_init__(self) -> None:
        from src.common.cost_value import validate_budget_policy
        validate_budget_policy(
            self, Provider, with_tokens=True, with_space=True)

    def evaluate(self, cost: float):
        from src.common.cost_value import (
            cost_total_or_none, validate_budget_policy)
        from src.integrations.paperclip.budget_policy import (
            BudgetScopeType, evaluate_usd_budget)

        validate_budget_policy(
            self, Provider, with_tokens=True, with_space=True)
        observed = cost_total_or_none(cost)
        if observed is None:
            raise ValueError("cost must be finite and >= 0")
        space = self.space_id
        return evaluate_usd_budget(
            limit_usd=float(self.max_cost), observed_usd=observed,
            scope_type=(BudgetScopeType.SPACE if space
                        else BudgetScopeType.AGENT),
            scope_id=space or self.name, space_id=space)

    def check_budget(self, cost: float) -> bool:
        """Check if cost is within budget (at limit = within).

        Garbage cost (NaN/string/negative) fails closed:
        never within budget, never a crash in the engine.
        """
        try:
            return self.evaluate(cost).remaining_amount >= 0
        except (TypeError, ValueError):
            return False


@dataclass
class CostManager:
    """Tracks provider usage, budget policies, and rate-limit throttling."""

    budget_policies: Dict[str, BudgetPolicy] = field(default_factory=dict)
    usage_history: list = field(default_factory=list)
    total_cost: float = 0.0

    def __post_init__(self) -> None:
        from src.common.cost_value import cost_total_or_none
        total = cost_total_or_none(self.total_cost)
        if total is None:
            raise ValueError("total_cost must be finite and >= 0")
        self.total_cost = total
        if not isinstance(self.budget_policies, dict):
            raise ValueError("budget_policies must be a dict")
        if not isinstance(self.usage_history, list):
            raise ValueError("usage_history must be a list")

    def _policy(self, policy_name: Any):
        from src.common.cost_value import cost_policy_name_or_none
        name = cost_policy_name_or_none(policy_name)
        if name is None or not isinstance(self.budget_policies, dict):
            return None
        return self.budget_policies.get(name)

    def track(self, record: UsageRecord) -> None:
        """Track usage and update total cost."""
        from src.common.cost_value import validate_usage_record
        if not isinstance(record, UsageRecord):
            raise ValueError("record must be a UsageRecord")
        # Re-judge at track time: mutation after construction
        # must not subtract from or poison the total.
        validate_usage_record(record, Provider, with_timestamp=True)
        self.usage_history.append(record)

        # Price judgement: single authority; mock/self-host are
        # known-free, unknown provider is unpriced (not summed,
        # never a fabricated cloud rate).
        from src.common.price_value import provider_flat_price_or_none
        pricing = provider_flat_price_or_none(record.provider)
        if pricing is not None:
            tokens = max(0, record.input_tokens) + max(0, record.output_tokens)
            self.total_cost += tokens * pricing / 1000

    def usage_by_model(self) -> Dict[str, Dict[str, Any]]:
        """Return usage and cost broken down by model.

        B组第二轮补：此前只有总量（``total_cost``）和按 provider 的预算
        统计，没有按模型明细。每个模型返回 input/output/total tokens 与
        按 ``track()`` 同一套 provider 定价算出的 ``cost_usd``；没有用量
        记录的模型不出现（不编零行）。
        """
        from src.common.cost_value import validate_usage_record
        from src.common.price_value import provider_flat_price_or_none
        per_model: Dict[str, Dict[str, Any]] = {}
        for record in self.usage_history:
            if not isinstance(record, UsageRecord):
                continue
            try:
                validate_usage_record(
                    record, Provider, with_timestamp=True)
            except ValueError:
                continue
            entry = per_model.setdefault(
                record.model,
                {"input_tokens": 0, "output_tokens": 0,
                 "total_tokens": 0, "cost_usd": 0.0,
                 "cost_complete": True},
            )
            entry["input_tokens"] += record.input_tokens
            entry["output_tokens"] += record.output_tokens
            entry["total_tokens"] += (
                record.input_tokens + record.output_tokens)
            unit = provider_flat_price_or_none(record.provider)
            if unit is None:
                # Unknown price is not free: never 0.0 here.
                entry["cost_complete"] = False
                entry["cost_usd"] = None
            elif entry["cost_usd"] is not None:
                entry["cost_usd"] += (
                    (record.input_tokens
                     + record.output_tokens) * unit / 1000)
        for entry in per_model.values():
            if entry["cost_usd"] is not None:
                entry["cost_usd"] = round(entry["cost_usd"], 6)
        return per_model

    def apply_budget_policy(self, policy_name: str) -> bool:
        """Apply a budget policy and return if within budget.

        Verdict from the Paperclip engine over total tracked cost
        (the former total+recent double count was deleted with the
        duplicate判定).
        """
        policy = self._policy(policy_name)
        if policy is None or not isinstance(policy, BudgetPolicy):
            # Unknown/garbage policy never reads within
            # budget (the sre twin already refused; a typo
            # must not disable the cap).
            return False
        return policy.check_budget(self.total_cost)

    def budget_status(self, policy_name: str) -> Dict[str, Any]:
        """Get budget status for a policy (Paperclip engine verdict)."""
        from src.common.cost_value import (
            cost_provider_label, cost_total_or_none)
        policy = self._policy(policy_name)
        total = cost_total_or_none(self.total_cost)
        if policy is None:
            return {"status": "no_policy", "max_cost": None,
                    "current_cost": total}
        if not isinstance(policy, BudgetPolicy) or total is None:
            return {"status": "invalid_policy", "max_cost": None,
                    "current_cost": total}
        from src.integrations.paperclip.budget_policy import evaluation_view

        try:
            result = policy.evaluate(total)
        except (TypeError, ValueError):
            return {"status": "invalid_policy", "max_cost": None,
                    "current_cost": total}
        return {
            "status": ("within_budget" if result.remaining_amount >= 0
                       else "over_budget"),
            "max_cost": policy.max_cost,
            "current_cost": total,
            "provider": cost_provider_label(policy.provider),
            "period": policy.period,
            "space_id": policy.space_id,
            "source": "paperclip_budget_policy",
            "evaluation": evaluation_view(result),
        }
