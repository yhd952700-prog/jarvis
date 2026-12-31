"""Agent 绑定面（唯一）：AgentMemory / AgentPolicy / economy_inputs。

2026-12-19 后端融合第六批 B：src.ai.agent_factory 整模块退役——
AgentFactory/角色目录/AgentSpec/AgentRuntimeService 生产引用为 0 已删，
承重的 agent-scoped Memory/Policy 绑定与经济输入迁此唯一面。
Agent 本体在 src.ai.employee，编排唯一权威 TeamOrchestrator，
派活登记唯一面 delegation_registry。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.common.agent_value import (
    agent_principal_or_none,
    entries_or_empty,
    key_or_none,
    memory_scope_or_none,
    risk_or_none,
    scope_or_none,
    space_id_or_none,
    tags_or_empty,
    tier_name_or_none,
    token_count_or_none,
)
from src.common.money_amount import finite_nonnegative
from src.common.ttl_value import judged_ttl

_log = logging.getLogger(__name__)


def _judged_principal(value: Any) -> str:
    judged = agent_principal_or_none(value)
    if judged is None:
        raise ValueError("agent principal must be a valid principal name")
    return judged


def _judged_space(value: Any) -> str:
    judged = space_id_or_none(value)
    if judged is None:
        raise ValueError("agent space_id must be a single-line string")
    return judged


#: Assumed output length when the provider does not declare one. Matches the
#: ``ProviderCapabilities.max_output_tokens`` default in ``providers.py``.
DEFAULT_MAX_OUTPUT_TOKENS = 1024

#: Credibility ceiling for a provider's declared ``max_output_tokens`` when it
#: feeds the budget guard. Real providers deploy 1024-8192 (see
#: ``providers.py``), so this bound is far above any realistic completion and
#: does not weaken enforcement. It exists because the estimate is
#: *worst-case* -- a single implausible declaration (e.g. 12,000,000) would
#: otherwise manufacture a cost no real request can incur and turn the guard
#: into a blanket denial of legitimate traffic. Declarations above the ceiling
#: are clamped *and warned about*, never silently accepted.
MAX_OUTPUT_TOKENS_CEILING = 32768


@dataclass
class AgentMemory:
    """Agent-scoped memory binding over the Memory Kernel.

    Every entry is tagged with ``agent:{principal}`` so an agent's memories are
    attributable and queryable, while remaining backed by the single canonical
    Memory Kernel (not a private store).
    """

    principal: str
    default_tier: Any = None  # str or MemoryTier; resolved in __post_init__
    #: B-11 Space 绑定：读写默认落该 Space；空 = global_legacy 桶。
    space_id: str = ""
    _kernel: Any = field(default=None, repr=False)

    def __post_init__(self) -> None:
        from ..kernels.memory import get_memory_kernel, MemoryTier

        self.principal = _judged_principal(self.principal)
        self.space_id = _judged_space(self.space_id)
        self._kernel = get_memory_kernel()
        if isinstance(self.default_tier, str):
            mapping = {t.value: t for t in MemoryTier}
            self.default_tier = mapping.get(
                self.default_tier.strip().lower(), MemoryTier.MID_TERM)
        elif self.default_tier is None:
            self.default_tier = MemoryTier.MID_TERM
        elif tier_name_or_none(self.default_tier) is not None:
            self.default_tier = MemoryTier(tier_name_or_none(self.default_tier))
        else:
            raise ValueError("agent default_tier must be a memory tier")

    def _binding(self):
        """Re-judged (principal, space) -- mutated garbage never rides."""
        return (_judged_principal(self.principal),
                _judged_space(self.space_id))

    def store(
        self,
        key: str,
        value: Any,
        tier: Any = None,
        scope: Any = None,
        tags: Optional[set] = None,
        ttl: Any = None,
        space_id: Optional[str] = None,
    ):
        from ..kernels.memory import MemoryScope, MemoryTier

        principal, bound_space = self._binding()
        judged_key = key_or_none(key)
        if judged_key is None:
            raise ValueError("memory key must be a single-line string")
        if tier is None:
            judged_tier = self.default_tier
            if tier_name_or_none(judged_tier) is None:
                raise ValueError("agent default_tier must be a memory tier")
            judged_tier = MemoryTier(tier_name_or_none(judged_tier))
        elif tier_name_or_none(tier) is not None:
            judged_tier = MemoryTier(tier_name_or_none(tier))
        else:
            raise ValueError("memory tier must be a memory tier")
        if scope is None:
            judged_scope = MemoryScope.L1
        elif memory_scope_or_none(scope) is not None:
            judged_scope = MemoryScope(memory_scope_or_none(scope))
        else:
            raise ValueError("memory scope must be L0..L7")
        ttl_seconds = None if ttl is None else judged_ttl(ttl)
        if ttl is not None and ttl_seconds is None:
            raise ValueError("memory ttl must be finite TTL seconds")
        merged = tags_or_empty(tags) | {f"agent:{principal}"}
        return self._kernel.store(
            judged_key,
            value,
            tier=judged_tier,
            scope=judged_scope,
            tags=merged,
            ttl=ttl_seconds,
            # 显式 space_id > Agent 绑定 Space > 上下文/legacy 桶。
            space_id=(_judged_space(space_id) or None)
            if space_id is not None else (bound_space or None),
        )

    def recall(self, key: str, scope: Any = None, tier_filter: Any = None,
               tags: Any = None, space_id: Optional[str] = None):
        from ..kernels.memory import MemoryScope, MemoryTier

        # Read face fails closed: garbage binding/key/space reads
        # nothing, never another agent's entries by repr identity.
        try:
            principal, bound_space = self._binding()
            judged_space = (_judged_space(space_id) or None) \
                if space_id is not None else (bound_space or None)
        except ValueError:
            return None
        judged_key = key_or_none(key)
        if judged_key is None:
            return None
        if scope is None:
            judged_scope = MemoryScope.L1
        elif memory_scope_or_none(scope) is not None:
            judged_scope = MemoryScope(memory_scope_or_none(scope))
        else:
            return None
        if tier_filter is None:
            judged_tier = None
        elif tier_name_or_none(tier_filter) is not None:
            judged_tier = MemoryTier(tier_name_or_none(tier_filter))
        else:
            return None
        # Agent-scoped recall: by default only return THIS agent's entries,
        # and only within its Space (跨 Space 读不到)。
        merged = tags_or_empty(tags) | {f"agent:{principal}"}
        return self._kernel.recall(
            judged_key,
            scope=judged_scope,
            tier_filter=judged_tier,
            tags=merged,
            space_id=judged_space,
        )

    def stats(self) -> Dict[str, Any]:
        try:
            _, bound_space = self._binding()
        except ValueError:
            return {}
        return self._kernel.stats(space_id=bound_space or None)


@dataclass
class AgentPolicy:
    """Agent-scoped policy binding over the Policy Engine.

    ``authorize()`` builds the canonical actor/action context (agent type,
    principal, scope, capabilities) and consults the real policy rules — the
    same default-deny engine the Policy Kernel owns.
    """

    principal: str
    capabilities: List[str] = field(default_factory=list)
    scope: str = "L1"
    _engine: Any = field(default=None, repr=False)

    def __post_init__(self) -> None:
        from ..kernels.policy import get_policy_engine

        self.principal = _judged_principal(self.principal)
        # Bare string is ONE capability, never its characters.
        self.capabilities = entries_or_empty(self.capabilities)
        judged_scope = scope_or_none(self.scope)
        if judged_scope is None:
            raise ValueError("agent scope must be L0..L7")
        self.scope = judged_scope
        self._engine = get_policy_engine()

    def authorize(
        self,
        action: str,
        resource: Optional[Dict[str, Any]] = None,
        *,
        risk_level: str = "LOW",
        required_scope: Optional[str] = None,
        required_capability: Optional[str] = None,
        estimated_cost: Optional[float] = None,
    ):
        from ..kernels.policy import PolicyScope

        # Decision face refuses garbage shapes (fail-closed): a list
        # risk_level used to ride past the HIGH/CRITICAL gate, a
        # NaN estimated_cost past the quota rule.
        judged_action = key_or_none(action)
        if judged_action is None:
            raise ValueError("policy action must be a single-line string")
        judged_risk = risk_or_none(risk_level)
        if judged_risk is None:
            raise ValueError("policy risk_level must be a risk name")
        if resource is not None and not isinstance(resource, dict):
            raise ValueError("policy resource must be a mapping")
        action_dict: Dict[str, Any] = {
            "name": judged_action,
            "type": judged_action,
            "risk_level": judged_risk,
        }
        if required_scope is not None:
            judged_req_scope = scope_or_none(required_scope)
            if judged_req_scope is None:
                raise ValueError("required_scope must be L0..L7")
            action_dict["required_scope"] = judged_req_scope
        if required_capability is not None:
            judged_req_cap = key_or_none(required_capability)
            if judged_req_cap is None:
                raise ValueError(
                    "required_capability must be a single-line string")
            action_dict["required_capability"] = judged_req_cap
        if estimated_cost is not None:
            judged_cost = finite_nonnegative(estimated_cost)
            if judged_cost is None:
                raise ValueError(
                    "estimated_cost must be finite and non-negative")
            action_dict["estimated_cost"] = judged_cost

        judged_scope = scope_or_none(self.scope)
        if judged_scope is None:
            raise ValueError("agent scope must be L0..L7")
        actor = {
            "type": "agent",
            "principal": _judged_principal(self.principal),
            "scope": judged_scope,
            "capabilities": entries_or_empty(self.capabilities),
        }

        return self._engine.evaluate_simple(
            actor=actor,
            action=action_dict,
            resource=resource,
            scope=PolicyScope.L1,
        )

    def is_allowed(self, action: str, **kwargs) -> bool:
        # Only a true True allows; a truthy "false" never does.
        return self.authorize(action, **kwargs).is_allowed is True


def economy_inputs(
    principal: str,
    model: Optional[str],
    tokens_in: int,
    tokens_out: int,
) -> Dict[str, Any]:
    """Source the REAL inputs the policy quota rule needs -- or omit them.

    The built-in ``quota_enforcement`` rule denies an action when
    ``resource.available`` is less than ``action.estimated_cost``. Both sides
    have to come from real data, so this helper reads:

    * the cost from the billing engine's price table, priced per model by the
      model registry's ``estimated_cost_per_1k``;
    * the budget from the resource kernel's ``COST`` quota (the principal's own
      quota if one exists, otherwise the system-wide one).

    **Nothing here is fabricated.** When an ingredient is genuinely unknown --
    an unpriced model, or no ``COST`` quota at all -- the corresponding key is
    *omitted* rather than passed as 0. A zero would be a lie that silences the
    rule (0 is always within budget), whereas an omission leaves the rule
    inapplicable and the decision then reports it through
    ``PolicyDecision.unapplied_deny_rules`` / ``unresolved_operands``.

    Lookup failures degrade to omission with a warning instead of raising:
    this runs on the authorization path, and a broken price file must not take
    the assistant down. The warning is what keeps that from being silent.

    Returns a kwargs mapping to splat into :meth:`AgentPolicy.authorize`.
    """
    result: Dict[str, Any] = {}
    judged_principal = agent_principal_or_none(principal)
    judged_model = key_or_none(model) if model is not None else None
    judged_in = token_count_or_none(tokens_in)
    judged_out = token_count_or_none(tokens_out)

    # ---- cost side: only when the model is actually priced ----------------
    # Garbage model/token shapes omit the cost (unknown), never
    # int()-coerce "5"/True or crash on NaN into a silent omission
    # that looks like an unpriced model.
    if judged_model and judged_in is not None and judged_out is not None:
        try:
            from ..models.registry import get_model_registry
            from .economy import BillingEngine

            metadata = get_model_registry().get_model(judged_model)
            price = finite_nonnegative(
                getattr(metadata, "estimated_cost_per_1k", None)) \
                if metadata is not None else None
            if metadata is not None and price is not None:
                billing = BillingEngine({judged_model: price})
                # ``has_price`` guards against reading "unpriced" as "free".
                if billing.has_price(judged_model):
                    cost = finite_nonnegative(billing.estimate_cost(
                        judged_model, judged_in, judged_out))
                    if cost is not None:
                        result["estimated_cost"] = cost
        except Exception:  # pragma: no cover - defensive, never break auth
            _log.warning(
                "economy_inputs: cost lookup failed for model=%r; omitting "
                "estimated_cost (quota will not apply on this call)",
                judged_model,
                exc_info=True,
            )

    # ---- budget side: only when a COST quota actually exists --------------
    # A garbage principal gets no quota attribution at all -- not
    # even the system fallback a real principal without one gets.
    if judged_principal is None:
        return result
    try:
        from ..kernels.resource import get_resource_manager, ResourceType

        manager = get_resource_manager()

        def _cost_quotas(owner: str):
            return [
                q
                for q in manager.get_all_quotas(owner)
                if q.resource_type == ResourceType.COST
            ]

        quotas = _cost_quotas(judged_principal) or _cost_quotas("system")
        available = [finite_nonnegative(q.available) for q in quotas]
        available = [a for a in available if a is not None]
        if available:
            # The binding constraint is the tightest quota in force.
            result["resource"] = {"available": min(available)}
    except Exception:  # pragma: no cover - defensive, never break auth
        _log.warning(
            "economy_inputs: quota lookup failed for principal=%r; omitting "
            "resource.available (quota will not apply on this call)",
            judged_principal,
            exc_info=True,
        )

    return result
