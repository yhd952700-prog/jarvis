"""Sole in-memory cost manager (dedup-check-b 20261226).

Merged from the former twins ``src/cost/cost_manager.py``
(Paperclip budget verdicts, flat provider price) and
``src/sre/cost/cost_manager.py`` (per-model pricing table,
unknown price) -- the sre copy is deleted; this module is
the single authority.  Caliber settled at merge:

* Pricing: per-model input/output table below.  A model
  without price data is **unknown cost** (``None``), never
  0.0 and never a fabricated flat provider rate (the flat
  table in ``price_value`` no longer prices this manager).
  Known-free providers (self-host/mock/opensource) cost a
  real 0.0.
* Budget: a policy caps the cost attributed to its
  provider; the verdict itself delegates to the single
  Paperclip ``budget_policy`` engine (space scope when
  ``space_id`` is set).  Unpriced usage for that provider
  reads ``unknown_price`` and never within budget.
* ``usage_by_model`` keys are ``"<provider>/<model>"``.
* Status words: ``ok`` / ``exceeded`` / ``unknown`` /
  ``unknown_price`` / ``invalid_policy``.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


#: 未知成本的对外文案。金额未知 ≠ 0 元，不能静默按 0 计入统计。
UNKNOWN_COST_MESSAGE = "该模型暂无价格数据，未计入成本"


class Provider(str, Enum):
    """LLM providers for cost tracking (union of the twins)."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    AZURE = "azure"
    GOOGLE = "google"
    SELF_HOST = "self_host"
    MOCK = "mock"
    OPENSOURCE = "opensource"


# USD per 1k tokens (input, output). A small, honest default table.
# Real deployments would load this from the Model Registry.
_DEFAULT_PRICING: Dict[Provider, Dict[str, Tuple[float, float]]] = {
    Provider.OPENAI: {"gpt-4": (0.03, 0.06),
                      "gpt-3.5-turbo": (0.0015, 0.002)},
    Provider.ANTHROPIC: {"claude-3": (0.008, 0.024)},
    Provider.AZURE: {"gpt-4": (0.03, 0.06)},
    Provider.GOOGLE: {"gemini-pro": (0.00125, 0.005)},
}

#: 按 token 计费确实为 0 的 provider（自托管/mock/开源）。
#: 这是已知状态，不是"未知价格"。
_FREE_PROVIDERS = frozenset(
    {Provider.SELF_HOST, Provider.MOCK, Provider.OPENSOURCE})


@dataclass
class UsageRecord:
    """A single usage event: provider/model and token counts."""

    provider: Provider
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    timestamp: float = field(default_factory=lambda: time.time())

    def __post_init__(self) -> None:
        from src.common.cost_value import validate_usage_record
        validate_usage_record(self, Provider, with_timestamp=True)


@dataclass
class CostBudgetPolicy:
    """A per-provider cost ceiling (adapter over Paperclip engine)."""

    name: str
    max_cost: float = 100.0
    provider: Provider = Provider.OPENAI
    period: str = "monthly"  # daily, weekly, monthly
    max_tokens: int = 100000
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
        """Within budget (at limit = within); garbage fails closed."""
        try:
            return self.evaluate(cost).remaining_amount >= 0
        except (TypeError, ValueError):
            return False


@dataclass
class CostManager:
    """Tracks provider usage cost and applies budget policies."""

    budget_policies: Dict[str, CostBudgetPolicy] = field(default_factory=dict)
    usage_history: list = field(default_factory=list)
    total_cost: float = 0.0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    _unknown_records: List[UsageRecord] = field(
        default_factory=list, repr=False)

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

    # --- pricing ---------------------------------------------------
    @staticmethod
    def _unit_prices(provider: Any, model: str
                     ) -> Optional[Tuple[float, float]]:
        # pricing-check: unhashable provider/model and a
        # tampered pricing table read unknown, never crash
        # and never a negative/NaN unit price.
        try:
            if provider in _FREE_PROVIDERS:
                return (0.0, 0.0)
        except TypeError:
            return None
        if not isinstance(provider, Provider) \
                or type(model) is not str:
            return None
        if type(_DEFAULT_PRICING) is not dict:
            return None
        rows = _DEFAULT_PRICING.get(provider)
        if type(rows) is not dict:
            return None
        from src.common.price_value import unit_prices_or_none
        return unit_prices_or_none(rows.get(model))

    @staticmethod
    def estimate_cost(record: UsageRecord) -> Optional[float]:
        """USD cost from the pricing table; ``None`` if unpriced."""
        from src.common.cost_value import validate_usage_record
        if not isinstance(record, UsageRecord):
            raise ValueError("record must be a UsageRecord")
        validate_usage_record(record, Provider, with_timestamp=True)
        prices = CostManager._unit_prices(record.provider, record.model)
        if prices is None:
            return None
        input_price, output_price = prices
        return (record.input_tokens / 1000.0 * input_price
                + record.output_tokens / 1000.0 * output_price)

    # --- tracking --------------------------------------------------
    def track(self, record: UsageRecord) -> Optional[float]:
        """Record usage; return its cost (``None`` when unpriced).

        Unpriced records are counted in ``unknown_cost_records``
        and excluded from ``total_cost``, never summed as 0.0.
        """
        if not isinstance(record, UsageRecord):
            raise ValueError("record must be a UsageRecord")
        cost = self.estimate_cost(record)
        self.usage_history.append(record)
        if cost is None:
            self._unknown_records.append(record)
        else:
            self.total_cost += cost
        self.total_input_tokens += record.input_tokens
        self.total_output_tokens += record.output_tokens
        return cost

    @property
    def unknown_cost_records(self) -> List[UsageRecord]:
        return list(self._unknown_records)

    def records(self) -> List[UsageRecord]:
        return list(self.usage_history)

    def usage_by_model(self) -> Dict[str, Dict[str, Any]]:
        """Usage/cost by ``"<provider>/<model>"``; unpriced = None."""
        from src.common.cost_value import (
            cost_provider_label, validate_usage_record)
        per_model: Dict[str, Dict[str, Any]] = {}
        for record in self.usage_history:
            if not isinstance(record, UsageRecord):
                continue
            try:
                validate_usage_record(
                    record, Provider, with_timestamp=True)
            except ValueError:
                continue
            label = cost_provider_label(record.provider)
            key = f"{label}/{record.model}"
            entry = per_model.setdefault(key, {
                "provider": label, "model": record.model,
                "input_tokens": 0, "output_tokens": 0,
                "total_tokens": 0, "cost_usd": 0.0,
                "cost_complete": True})
            entry["input_tokens"] += record.input_tokens
            entry["output_tokens"] += record.output_tokens
            entry["total_tokens"] += (
                record.input_tokens + record.output_tokens)
            cost = self.estimate_cost(record)
            if cost is None:
                entry["cost_complete"] = False
                entry["cost_usd"] = None
            elif entry["cost_usd"] is not None:
                entry["cost_usd"] = round(entry["cost_usd"] + cost, 6)
        return per_model

    def cost_summary(self) -> dict:
        """Accumulated cost and whether it covers every record."""
        from src.common.cost_value import cost_total_or_none
        unknown = len(self._unknown_records)
        total = cost_total_or_none(self.total_cost)
        complete = unknown == 0 and total is not None
        return {
            "total_cost": None if total is None else round(total, 6),
            "total_cost_complete": complete,
            "unknown_cost_records": unknown,
            "message": "" if complete else UNKNOWN_COST_MESSAGE,
        }

    # --- budget policies -------------------------------------------
    def _policy(self, policy_name: Any):
        from src.common.cost_value import cost_policy_name_or_none
        name = cost_policy_name_or_none(policy_name)
        if name is None or not isinstance(self.budget_policies, dict):
            return None
        return self.budget_policies.get(name)

    def _provider_cost(self, provider: Any) -> Optional[float]:
        """Provider-attributed cost; ``None`` if any record unpriced."""
        costs = []
        for record in self.usage_history:
            if not isinstance(record, UsageRecord) \
                    or record.provider != provider:
                continue
            try:
                costs.append(self.estimate_cost(record))
            except ValueError:
                return None
        if any(cost is None for cost in costs):
            return None
        return sum(costs)

    def budget_status(self, policy_name: str) -> Dict[str, Any]:
        """Paperclip verdict over the policy provider's cost."""
        from src.common.cost_value import (
            cost_provider_label, cost_total_or_none,
            validate_budget_policy)
        policy = self._policy(policy_name)
        total = cost_total_or_none(self.total_cost)
        if policy is None:
            return {"name": policy_name, "status": "unknown",
                    "max_cost": None, "current_cost": total,
                    "remaining": None}
        if not isinstance(policy, CostBudgetPolicy) or total is None:
            return {"name": policy_name, "status": "invalid_policy",
                    "max_cost": None, "current_cost": total,
                    "remaining": None}
        try:
            validate_budget_policy(
                policy, Provider, with_tokens=True, with_space=True)
        except ValueError:
            return {"name": policy_name, "status": "invalid_policy",
                    "max_cost": None, "current_cost": total,
                    "remaining": None}
        base = {
            "name": policy_name,
            "max_cost": policy.max_cost,
            "provider": cost_provider_label(policy.provider),
            "period": policy.period,
            "space_id": policy.space_id,
            "source": "paperclip_budget_policy",
        }
        current = self._provider_cost(policy.provider)
        if current is None:
            return {**base, "status": "unknown_price",
                    "current_cost": None, "remaining": None,
                    "unknown_models": sorted(
                        {r.model for r in self._unknown_records
                         if isinstance(r, UsageRecord)
                         and r.provider == policy.provider
                         and isinstance(r.model, str)}),
                    "message": UNKNOWN_COST_MESSAGE}
        from src.integrations.paperclip.budget_policy import (
            evaluation_view)
        try:
            result = policy.evaluate(current)
        except (TypeError, ValueError):
            return {**base, "status": "invalid_policy",
                    "current_cost": total, "remaining": None}
        return {**base,
                "status": ("ok" if result.remaining_amount >= 0
                           else "exceeded"),
                "current_cost": round(current, 6),
                "remaining": round(
                    max(result.remaining_amount, 0.0), 6),
                "evaluation": evaluation_view(result)}

    def apply_budget_policy(self, policy_name: str) -> bool:
        """True only when the named policy verdict is ``ok``."""
        return self.budget_status(policy_name)["status"] == "ok"
