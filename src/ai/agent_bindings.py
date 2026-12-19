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

_log = logging.getLogger(__name__)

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

        self._kernel = get_memory_kernel()
        if isinstance(self.default_tier, str):
            mapping = {t.value: t for t in MemoryTier}
            self.default_tier = mapping.get(self.default_tier, MemoryTier.MID_TERM)
        elif self.default_tier is None:
            self.default_tier = MemoryTier.MID_TERM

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
        from ..kernels.memory import MemoryScope

        merged = set(tags or ()) | {f"agent:{self.principal}"}
        return self._kernel.store(
            key,
            value,
            tier=tier or self.default_tier,
            scope=scope or MemoryScope.L1,
            tags=merged,
            ttl=ttl,
            # 显式 space_id > Agent 绑定 Space > 上下文/legacy 桶。
            space_id=space_id if space_id is not None else (self.space_id or None),
        )

    def recall(self, key: str, scope: Any = None, tier_filter: Any = None,
               tags: Any = None, space_id: Optional[str] = None):
        from ..kernels.memory import MemoryScope

        # Agent-scoped recall: by default only return THIS agent's entries,
        # and only within its Space (跨 Space 读不到)。
        merged = set(tags or ()) | {f"agent:{self.principal}"}
        return self._kernel.recall(
            key,
            scope=scope or MemoryScope.L1,
            tier_filter=tier_filter,
            tags=merged,
            space_id=space_id if space_id is not None else (self.space_id or None),
        )

    def stats(self) -> Dict[str, Any]:
        return self._kernel.stats(space_id=self.space_id or None)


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

        action_dict: Dict[str, Any] = {
            "name": action,
            "type": action,
            "risk_level": risk_level,
        }
        if required_scope is not None:
            action_dict["required_scope"] = required_scope
        if required_capability is not None:
            action_dict["required_capability"] = required_capability
        if estimated_cost is not None:
            action_dict["estimated_cost"] = estimated_cost

        actor = {
            "type": "agent",
            "principal": self.principal,
            "scope": self.scope,
            "capabilities": list(self.capabilities),
        }

        return self._engine.evaluate_simple(
            actor=actor,
            action=action_dict,
            resource=resource,
            scope=PolicyScope.L1,
        )

    def is_allowed(self, action: str, **kwargs) -> bool:
        return self.authorize(action, **kwargs).is_allowed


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

    # ---- cost side: only when the model is actually priced ----------------
    if model:
        try:
            from ..models.registry import get_model_registry
            from .economy import BillingEngine

            metadata = get_model_registry().get_model(model)
            if metadata is not None:
                billing = BillingEngine(
                    {model: float(metadata.estimated_cost_per_1k)}
                )
                # ``has_price`` guards against reading "unpriced" as "free".
                if billing.has_price(model):
                    result["estimated_cost"] = billing.estimate_cost(
                        model, max(0, int(tokens_in)), max(0, int(tokens_out))
                    )
        except Exception:  # pragma: no cover - defensive, never break auth
            _log.warning(
                "economy_inputs: cost lookup failed for model=%r; omitting "
                "estimated_cost (quota will not apply on this call)",
                model,
                exc_info=True,
            )

    # ---- budget side: only when a COST quota actually exists --------------
    try:
        from ..kernels.resource import get_resource_manager, ResourceType

        manager = get_resource_manager()

        def _cost_quotas(owner: str):
            return [
                q
                for q in manager.get_all_quotas(owner)
                if q.resource_type == ResourceType.COST
            ]

        quotas = _cost_quotas(principal) or _cost_quotas("system")
        if quotas:
            # The binding constraint is the tightest quota in force.
            result["resource"] = {"available": min(q.available for q in quotas)}
    except Exception:  # pragma: no cover - defensive, never break auth
        _log.warning(
            "economy_inputs: quota lookup failed for principal=%r; omitting "
            "resource.available (quota will not apply on this call)",
            principal,
            exc_info=True,
        )

    return result
