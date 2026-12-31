"""Policy Kernel — Permission Boundaries + Policy Engine

The Policy Kernel EVALUATES and decides permission boundaries (ABAC) across the
system. It is the policy DECISION POINT: every kernel action passes through this
engine and receives an ALLOW / DENY verdict with full traceability.

ENFORCEMENT (hard-deny) is a SEPARATE, deployment-controlled concern:
  * The engine itself only *records* the verdict unless enforcement is armed.
  * Arming is controlled by the env var ``JARVIS_KERNEL_POLICY_ENFORCE``
    (see ``src/kernels/_enforcement.py``). With it UNSET (the library default),
    the engine runs and records decisions but does NOT hard-deny -- posture is
    record-only (L1).
  * The production manifest arms ``CRITICAL``
    (``docker-compose.prod.yml``), so production hard-denies at CRITICAL.
  * This kernel must NOT be described as "always enforcing". It enforces
    exactly the actions selected by ``JARVIS_KERNEL_POLICY_ENFORCE``; otherwise
    it is record-only.

依据 Definition Lock §112: Policy Kernel 必须能够
- Define policy rules with conditions and actions
- Evaluate access decisions (ALLOW/DENY)
- Support policy precedence and conflict resolution
- (Scope-based permissions L0-L7 are EVALUATED; whether they HARD-DENY depends
  on ``JARVIS_KERNEL_POLICY_ENFORCE`` -- not always-on)
- Provide audit trail for all decisions
"""
from __future__ import annotations
from src.kernels._base import Kernel, KernelLifecycle, is_servable
from src.kernels._crosscutting import kernel_action

from dataclasses import dataclass, field
from datetime import datetime
from src._time import utc_now
from src.common.dot_path import MISSING, resolve_dot_path
from enum import Enum
from typing import Any, Dict, List, Optional
import copy
import threading
import logging
import uuid
from src.common.grant_value import grant_id_or_none
from src.common.policy_value import bounded_value_ok, single_line_text
from src.common.rbac_value import abac_compare, precedence_or_none

logger = logging.getLogger("jarvis.kernel.policy")

#: The canonical protected-rule set is ``_PROTECTED_RULE_IDS`` (defined near the
#: rule dataclasses, module level). It is the source of truth used by
#: ``unregister_rule`` and ``_evaluate_decision``. It is intentionally not named
#: ``PROTECTED_RULE_IDS`` to avoid colliding with the kernel's other constant
#: surfaces; both spellings mean the fail-closed / human-sovereign foundation.

#: Logical action names recorded in the audit events this kernel writes,
#: mirroring the ``@kernel_action`` convention so they line up if/when these
#: paths are later promoted to decorated kernel actions.
POLICY_EVALUATE_ACTION = "policy.evaluate"
POLICY_UNREGISTER_RULE_ACTION = "policy.unregister_rule"
POLICY_REGISTER_RULE_ACTION = "policy.register_rule"

#: AUDIT BEST-EFFORT (NOT fail-closed) -- read before trusting the chain.
#: Every authorization decision AND every rule-set mutation (add/remove) is
#: written to the authoritative audit chain (HC-01). The write is *evidence*,
#: not a *control point*: if ``log_event`` raises, the decision/mutation still
#: stands and is still returned to the caller, and the CRIT-1C failure counter
#: is bumped (``record_audit_failure``) so the gap is visible. A missing audit
#: row can therefore NEVER change an authorization outcome -- by design. This is
#: accepted by the project owner; it is documented here and in
#: docs/kernel-spec/policy-audit-integrity.md so it is not buried in a report.
#: Known limitations: the principal recorded on these events is "policy:engine"
#: (rule changes are programmatic, not yet identity-attributed) or the actor's
#: *claimed* type/principal for decisions (identity is not resolved here to
#: avoid re-entering the engine during adjudication). See _record_decision /
#: _record_rule_mutation.

#: Re-entrancy guard: ``evaluate`` writes its own audit record, and the audit
#: write path re-enters the policy engine (identity resolution inside the audit
#: writer adjudicates a kernel action). Without the guard the write recurses.
_evaluation_audit_guard = threading.local()


class PolicyAction(str, Enum):
    """Policy decision actions."""
    ALLOW = "allow"
    DENY = "deny"
    ABSTAIN = "abstain"  # No opinion, defer to other policies


class PolicyEffect(str, Enum):
    """Final policy effect after evaluation."""
    ALLOW = "allow"
    DENY = "deny"
    NOT_APPLICABLE = "not_applicable"
    DEFER = "defer"  # Policy C-3: blocked pending human sovereignty (OD-010)


class PolicyScope(str, Enum):
    """Policy scope L0-L7."""
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"
    L6 = "L6"
    L7 = "L7"


class PolicyOperator(str, Enum):
    """Policy condition operators."""
    EQ = "eq"
    NEQ = "neq"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IN = "in"
    NOT_IN = "not_in"
    CONTAINS = "contains"
    REGEX = "regex"
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"


#: Kernel actions the internal service principal is PRE-APPROVED to perform.
#:
#: Classification rule (deliberately mechanical, so it can be audited):
#: an action is allow-listed iff it is *classified* AND *not sovereignty-gated*
#: (its tier is not in ``ENFORCED_TIERS`` -- i.e. it is LOW or MEDIUM) AND it
#: is *non-destructive* (``ActionRisk.destructive`` is False).
#:
#: NOTE this is deliberately NOT "LOW only". A single authoritative risk tier
#: (``src/kernels._risk_classification``) and this operational allow-list are
#: two **orthogonal** dimensions: the tier answers "how much blast radius /
#: does this need a human?", the allow-list answers "may the internal service
#: perform this unattended?". MEDIUM is defined as a *reversible operational*
#: authority/state change, which the service legitimately must do on a normal
#: path, so MEDIUM is allow-eligible. What is NOT allow-eligible is any action
#: that is **sovereignty-gated** (HIGH/CRITICAL -> requires a verified human,
#: OD-010) or **destructive** (irreversible loss).
#:
#: The binding invariant is enforced in ``tests/kernels/test_risk_classification.py``:
#: ``ALLOW ∩ ENFORCED_TIERS == ∅`` and every allow-listed action is
#: non-destructive. It is deliberately NOT "``LOW == ALLOW``": that older,
#: over-strict equality was an accidental coupling of the two dimensions which
#: contradicted the risk table's own MEDIUM definition, and it could not
#: express "a MEDIUM operational action is legitimately pre-approved".
#:
#: Explicit enumeration with **no wildcard** is intentional: a newly added
#: kernel action is NOT pre-approved and must be classified deliberately
#: (see ``INTERNAL_SERVICE_DENIED_ACTIONS`` and the completeness guard test
#: ``tests/kernels/policy/test_internal_service_policy.py``). That friction
#: is the point -- new actions default to "requires human sovereignty".
INTERNAL_SERVICE_ALLOWED_ACTIONS: frozenset = frozenset({
    # context: computation / compaction only (set_scope is an authority
    # change and is therefore denied).
    "context.compress",
    "context.process",
    # evaluation: read-only scoring (feedback / replan approval mutate
    # planning state and are treated as authority-like -> denied).
    "evaluation.evaluate",
    # event bus mechanics (retry is a redelivery, not a mutation of
    # authority; clear_history is destructive -> denied).
    "event.publish",
    "event.retry_dead_letter",
    "event.subscribe",
    "event.unsubscribe",
    # execution: running a plan / checkpointing are the operational loop.
    "execution.create_checkpoint",
    "execution.execute",
    # memory: persistence and compaction. auto_cleanup is irreversible
    # destruction (HIGH) and is therefore NOT pre-approved -- see
    # INTERNAL_SERVICE_DENIED_ACTIONS.
    "memory.compress",
    "memory.store",
    # network: routing an existing route (route), and seeding the built-in
    # default routes at kernel init (add_route), are service-operational;
    # register/remove change topology -> denied.
    "network.route",
    "network.add_route",
    # resource: releasing returns capacity; account_spend records an *already
    # incurred* spend (bookkeeping); allocate / create_quota reserve quota for
    # tasks the executor runs (service-operational). commit finalises a
    # reservation and stays denied (authority).
    "resource.release",
    "resource.account_spend",
    "resource.allocate",
    "resource.create_quota",
    # security: reading a decision (grant/revoke/set_abac_rule change
    # authority -> denied).
    "security.decide_access",
    # policy: the engine evaluating an action is the operational loop; the
    # engine unregistering a non-sentinel rule is the system managing its own
    # policy. Sentinel rules (default_deny / human_sovereignty) are protected
    # inside unregister_rule itself and can never be removed, so allowing the
    # service principal here does not open a fail-open hole.
    "policy.evaluate",
    "policy.unregister_rule",
    # identity: the kernel creates working identities for agents it spawns
    # (agent_bindings / jarvis / network_gateway) and seeds child identities.
    # Operational identity lifecycle, NOT a permission grant -- the created
    # identity carries only the scope the caller assigns; the service's own
    # authority still comes solely from this allow-list (grant/revoke
    # permission stay denied, OD-010).
    "identity.create_identity",
    # trust: the trust kernel writes/refreshes *scores* autonomously -- those
    # are reversible operational signals (MEDIUM), not authority grants, so
    # they stay allow-listed. establish/revoke change the trust *baseline*
    # (HIGH) and are NOT pre-approved; see INTERNAL_SERVICE_DENIED_ACTIONS.
    "trust.assign_score",
    "trust.update_score",
    # ai: the Planner's real task-execution loop (GoalTaskGraph.execute_graph
    # -> _execute_task_audited) is the operational loop -- running a plan is
    # analogous to execution.execute. Classified ALLOWED (service-operational),
    # so the audit truthfully records allow + success for the planning->execution
    # path. Policy posture stays record-only (enforce=False); this is honest
    # auditing, not blocking.
    "ai.execute_planner_task",
})

#: Kernel actions explicitly DENIED for the internal service principal.
#:
#: These mutate authority or are destructive, so they keep falling through to
#: ``default_deny``. Reaching them legitimately requires a *verified human*
#: actor (``human_sovereignty``), which is the OD-010 boundary.
INTERNAL_SERVICE_DENIED_ACTIONS: frozenset = frozenset({
    # capability registry: registering/retiring capability = deploying code.
    "capability.deprecate",
    "capability.register",
    "capability.retire",
    # context: changing the active scope is a privilege change.
    "context.set_scope",
    # evaluation: feedback / replan approval mutate planning authority.
    "evaluation.apply_feedback",
    "evaluation.approve_replan",
    "evaluation.execute_replan",
    # event: history deletion is destructive.
    "event.clear_history",
    # identity: permission lifecycle = authority (create_identity is now a
    # service-operational action -- see INTERNAL_SERVICE_ALLOWED_ACTIONS).
    "identity.grant_permission",
    "identity.revoke_permission",
    # memory: auto_cleanup irreversibly destroys stored state (HIGH,
    # destructive=True). It was briefly allow-listed on the assumption that it
    # is "housekeeping", but no production caller reaches it and destroying
    # state is not a bookkeeping operation -- so it requires a verified human.
    # delete_by_key_prefix is the same class of act (prefix batch delete,
    # irreversible, memory + persistence) and must not ride along with
    # memory.store. Its only callers are the profile-deletion paths behind
    # require_human_principal, so default_deny + human_sovereignty is exactly
    # the intended gate.
    "memory.auto_cleanup",
    "memory.sleep_consolidate",
    "memory.delete_by_key_prefix",
    # 精确删除单条记忆（画像纠正）同样是不可逆的用户数据删除，且外部入口
    # 只有 require_human_principal 的 DELETE /v1/profile/facts|preferences/{key}；
    # 不因为"只删一条"就放给内部服务自动执行。
    "memory.delete_by_key",
    # claim_global_legacy 把 global_legacy 记忆认领进目标 Space：跨 Space
    # 归属/可见性变更（HIGH，见 _risk_classification），不预批准内部服务；
    # 外部入口经账号/Space 门后由人类主体触发，default_deny +
    # human_sovereignty 正是 intended gate。
    "memory.claim_global_legacy",
    # network: topology mutations (add_route is now service-operational).
    "network.register_adapter",
    "network.remove_route",
    # plugin: installing / activating / removing code.
    "plugin.activate_plugin",
    "plugin.deactivate_plugin",
    "plugin.register_plugin",
    "plugin.unregister_plugin",
    # resource: committing a reserved quota is authority (allocate /
    # create_quota are now service-operational).
    "resource.commit",
    # trust: establish/revoke change the trust baseline itself (HIGH). Writing
    # a score (assign/update) is a reversible MEDIUM signal and stays
    # allow-listed; granting or withdrawing a trust *relationship* is a
    # sovereignty decision (OD-010), so it is never pre-approved.
    "trust.establish_trust",
    "trust.revoke",
    # security: RBAC/ABAC authority.
    "security.grant_rbac_role",
    "security.revoke_rbac_role",
    "security.set_abac_rule",
})


#: Sentinel rules that MUST NOT be removable at runtime. ``default_deny`` is the
#: fail-closed floor of the entire ABAC engine; ``human_sovereignty`` is the
#: OD-010 human-override boundary. Removing either silently fails the system
#: open or surrenders the human override, so :meth:`unregister_rule` refuses
#: them and records the refusal as a denied action.
_PROTECTED_RULE_IDS: frozenset = frozenset({"default_deny", "human_sovereignty"})


@dataclass
class PolicyCondition:
    """Single policy condition."""
    attribute: str  # e.g., "agent.id", "resource.type", "action.name"
    operator: PolicyOperator
    value: Any
    negate: bool = False

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate condition against context.

        Judgement lives in ``rbac_value.abac_compare`` (abac check
        2026-12-26): bool is not 1, missing ``$ref`` operands never
        satisfy (including neq/not_in), ``contains`` is strict list
        membership (never substring/dict-key), invalid regex fails
        closed instead of crashing, and a garbage operator/negate
        never satisfies -- negation cannot resurrect garbage.
        """
        if not isinstance(self.negate, bool) \
                or not isinstance(self.operator, PolicyOperator) \
                or not isinstance(context, dict) \
                or not isinstance(self.attribute, str) \
                or not self.attribute or len(self.attribute) > 256:
            return False
        attr_value = self._get_nested(context, self.attribute)
        if self.operator in (PolicyOperator.EXISTS,
                             PolicyOperator.NOT_EXISTS):
            result = abac_compare(attr_value, self.operator.value, True)
            return not result if self.negate else result
        if isinstance(self.value, str) and self.value.startswith("$"):
            reference = self.value[1:]
            if not reference or len(reference) > 256:
                return False
            value = self._get_nested(context, reference)
            if value is None:
                return False
        else:
            value = self.value
        result = abac_compare(attr_value, self.operator.value, value)
        return not result if self.negate else result

    def _resolve_value(self, value: Any, context: Dict[str, Any]) -> Any:
        """Resolve "$path" references against the evaluation context.

        A plain string value starting with "$" is treated as a context
        path (without the "$" prefix) and resolved via dot notation.
        Anything else is returned unchanged.
        """
        if isinstance(value, str) and value.startswith("$"):
            return self._get_nested(context, value[1:])
        return value

    def missing_operands(self, context: Dict[str, Any]) -> List[str]:
        """Return the context paths this condition needs but cannot resolve.

        A condition that references an attribute absent from the context (or a
        ``$path`` reference that resolves to nothing) evaluates to ``False``
        without raising. That silence is dangerous for a DENY rule: "not
        applicable because the input was missing" becomes indistinguishable
        from "evaluated, and the action was within policy".

        This method names the gap instead of hiding it. It is deliberately
        read-only and does **not** influence :meth:`evaluate` -- existing
        decisions are unchanged.

        ``EXISTS`` / ``NOT_EXISTS`` are *assertions about presence*, so an
        absent attribute is their normal, intended input and is not reported.
        """
        if self.operator in (PolicyOperator.EXISTS, PolicyOperator.NOT_EXISTS):
            return []
        if not isinstance(context, dict) \
                or not isinstance(self.attribute, str):
            return []
        missing = []
        if self._get_nested(context, self.attribute) is None:
            missing.append(self.attribute)
        if isinstance(self.value, str) and self.value.startswith("$"):
            reference = self.value[1:]
            if self._get_nested(context, reference) is None:
                missing.append(reference)
        return missing

    def _get_nested(self, obj: Dict[str, Any], path: str) -> Any:
        """Get nested value using dot notation (dict-only).

        Traversal is owned by the jsonpointer sole authority via
        ``src.common.dot_path.resolve_dot_path`` (global-expansion
        batch 15 shard B; the previous hand-written loop was the
        fourth ``split(".")`` traversal in src). Its non-dict branch
        resolved object attributes, so ``a.__class__`` / ``a.upper``
        matched EXISTS against scalar context values -- attribute
        leakage in a policy decision point. Contexts are plain dicts,
        so non-dict values now fail closed as missing. Present
        ``None`` and missing both read as ``None``, as before.
        """
        value = resolve_dot_path(obj, path)
        return None if value is MISSING else value


@dataclass
class PolicyRule:
    """Single policy rule with conditions and action."""
    id: str
    name: str
    description: str
    conditions: List[PolicyCondition]
    action: PolicyAction
    scope: PolicyScope = PolicyScope.L0
    precedence: int = 0  # Higher = more important
    # Derived from action when not given (policy-check-b): a DENY
    # rule previously carried effect=ALLOW by default, and an
    # explicit contradictory effect registered fine while
    # evaluation followed action -- two verdicts on one rule.
    effect: Optional[PolicyEffect] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    enabled: bool = True

    def __post_init__(self):
        if self.effect is None:
            self.effect = {
                PolicyAction.ALLOW: PolicyEffect.ALLOW,
                PolicyAction.DENY: PolicyEffect.DENY,
            }.get(self.action, PolicyEffect.NOT_APPLICABLE)

    def matches(self, context: Dict[str, Any]) -> bool:
        """Check if all conditions match (enabled only true True)."""
        if self.enabled is not True:
            return False
        if not isinstance(self.conditions, (list, tuple)) \
                or len(self.conditions) > 256:
            return False
        return all(isinstance(c, PolicyCondition) and c.evaluate(context)
                   for c in self.conditions)


@dataclass
class PolicyDecision:
    """Result of policy evaluation."""
    decision: PolicyEffect
    matched_rules: List[PolicyRule]
    denied_rules: List[PolicyRule]
    abstained_rules: List[PolicyRule]
    traceability: List[str]
    context: Dict[str, Any]
    evaluated_at: datetime = field(default_factory=utc_now)
    #: DENY rules that did not apply to this context because one of the
    #: attributes they compare was absent. A rule listed here is a control
    #: that did NOT gate the action -- so its absence from this list must
    #: never be read as "the rule applied and the action passed it".
    unapplied_deny_rules: List["PolicyRule"] = field(default_factory=list)
    #: The context paths that blocked those DENY rules, e.g.
    #: ``["resource.available", "action.estimated_cost"]``. This is the
    #: machine-readable form of "this control did not run".
    #:
    #: Note the deliberate consequence: an *absent* input and an input that
    #: satisfied the policy both leave the rule out of ``denied_rules``, so
    #: ``denied_rules`` alone cannot distinguish them. This list is what
    #: makes the two distinguishable.
    unresolved_operands: List[str] = field(default_factory=list)

    @property
    def is_allowed(self) -> bool:
        # Identity, not ==: PolicyEffect is a str Enum, so a plain
        # "allow" string compared equal and read as allowed.
        return self.decision is PolicyEffect.ALLOW

    @property
    def is_denied(self) -> bool:
        return self.decision is PolicyEffect.DENY


@dataclass
class PolicySet:
    """Named set of policies."""
    id: str
    name: str
    description: str
    rules: List[PolicyRule] = field(default_factory=list)
    # Membership by id, resolved against the CURRENT registry at
    # evaluation (policy-check-b): the rules list is a display
    # snapshot; a snapshot alone kept allowing after the rule was
    # unregistered/disabled in the registry.
    rule_ids: List[str] = field(default_factory=list)
    scope: PolicyScope = PolicyScope.L0
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)


# --------------------------------------------------------------------------- #
# Audit helpers (module-level so they share no instance state with the engine)
# --------------------------------------------------------------------------- #


def _audit_safe_action(context: Dict[str, Any]) -> Dict[str, Any]:
    """Whitelisted extract of the action being judged -- never the full payload.

    A request context can carry attributes/secrets; the audit record must stay
    queryable without becoming a secret dump. Only the action's name and risk
    tier are recorded.
    """
    action = context.get("action")
    if not isinstance(action, dict):
        return {}
    out: Dict[str, Any] = {}
    name = single_line_text(action.get("name"), 128)
    if name:
        out["name"] = name
    risk = action.get("risk_level")
    if isinstance(risk, str):
        cleaned = single_line_text(risk, 32)
        if cleaned:
            out["risk_level"] = cleaned
    elif isinstance(risk, int) and not isinstance(risk, bool) \
            and 0 <= risk <= 100:
        out["risk_level"] = risk
    return out


def _audit_safe_actor(context: Dict[str, Any]) -> Dict[str, Any]:
    """Whitelisted extract of the actor being judged -- type/principal/verified."""
    actor = context.get("actor")
    if not isinstance(actor, dict):
        return {}
    out: Dict[str, Any] = {}
    actor_type = single_line_text(actor.get("type"), 64)
    if actor_type:
        out["type"] = actor_type
    ref = actor.get("principal") or actor.get("id") or actor.get("identity_id")
    principal = single_line_text(ref, 128)
    if principal:
        out["principal"] = principal
    # Only the recomputed real True is verified in the audit record;
    # parse_bool(1) read a caller-shaped 1 as verified.
    out["verified"] = actor.get("verified") is True
    return out


def _audit_safe_rule_meta(rule: "PolicyRule") -> Dict[str, Any]:
    """Whitelisted rule-definition fields for the registration audit record.

    We record the rule's *shape* (id/name/action/scope/precedence/enabled and how
    many conditions), never the condition bodies -- those can reference request
    variables and are not needed to prove "a rule was registered with this
    precedence/action". This is the registration-side mirror of
    ``_audit_safe_action``'s payload-minimisation discipline: the audit store
    must stay queryable without becoming a secret or rule-internals dump.
    """
    try:
        return {
            "id": rule.id,
            "name": single_line_text(rule.name, 128),
            "action": getattr(rule.action, "value", str(rule.action)),
            "scope": getattr(rule.scope, "value", str(rule.scope)),
            "precedence": precedence_or_none(rule.precedence),
            "enabled": rule.enabled is True,
            "condition_count": len(getattr(rule, "conditions", []) or []),
        }
    except Exception:  # pragma: no cover - defensive
        return {"id": getattr(rule, "id", "unknown")}


# Once-per-process warnings so a tampered ``enabled`` flag on a protected rule is
# surfaced without flooding the log on every evaluation.
_protected_disabled_warned: "set" = set()


def _warn_protected_rule_disabled(rule: "PolicyRule") -> None:
    """Warn once per rule id when a protected rule has ``enabled=False``."""
    if rule.id in _protected_disabled_warned:
        return
    _protected_disabled_warned.add(rule.id)
    logger.warning(
        "protected policy rule %r has enabled=False; it is still applied -- "
        "the fail-closed foundation cannot be switched off", rule.id,
    )


def _rule_matches(rule: "PolicyRule", context: Dict[str, Any]) -> bool:
    """Whether ``rule`` matches ``context``.

    Identical to ``PolicyRule.matches`` except the ``enabled`` flag is *ignored*
    for protected rules: the fail-closed / human-sovereign foundation must apply
    even if something flips ``enabled`` to ``False`` (that flag is the one knob
    that would otherwise silently neutralise ``default_deny``). The engine's own
    filter keeps non-protected disabled rules out of the candidate set, so for
    them this behaves exactly like ``rule.matches``.
    """
    if getattr(rule, "id", None) in _PROTECTED_RULE_IDS:
        if rule.enabled is not True:
            _warn_protected_rule_disabled(rule)
        conditions = rule.conditions
        if not isinstance(conditions, (list, tuple)) \
                or len(conditions) > 256:
            return False
        return all(isinstance(c, PolicyCondition) and c.evaluate(context)
                   for c in conditions)
    return rule.matches(context)


def _rule_shape_ok(rule: Any) -> bool:
    """Registration shape judgement (abac check 2026-12-26).

    A garbage precedence crashed evaluation sorting, a garbage
    action crashed traceability, and ``enabled="false"`` applied
    as enabled.  Invalid rules are refused at registration and
    skipped at evaluation (protected rules excepted there).
    """
    if not isinstance(rule, PolicyRule):
        return False
    if grant_id_or_none(rule.id) is None:
        return False
    if not isinstance(rule.name, str) or len(rule.name) > 512:
        return False
    if not isinstance(rule.description, str) \
            or len(rule.description) > 4096:
        return False
    if not isinstance(rule.conditions, (list, tuple)) \
            or len(rule.conditions) > 256:
        return False
    for cond in rule.conditions:
        if not isinstance(cond, PolicyCondition) \
                or not isinstance(cond.attribute, str) \
                or not cond.attribute or len(cond.attribute) > 256 \
                or not isinstance(cond.operator, PolicyOperator) \
                or not isinstance(cond.negate, bool) \
                or not bounded_value_ok(cond.value):
            return False
    if not isinstance(rule.action, PolicyAction):
        return False
    if not isinstance(rule.scope, PolicyScope):
        return False
    if precedence_or_none(rule.precedence) is None:
        return False
    if not isinstance(rule.effect, PolicyEffect):
        return False
    expected_effect = {
        PolicyAction.ALLOW: PolicyEffect.ALLOW,
        PolicyAction.DENY: PolicyEffect.DENY,
    }.get(rule.action, PolicyEffect.NOT_APPLICABLE)
    if rule.effect is not expected_effect:
        return False
    if not isinstance(rule.created_at, datetime) \
            or not isinstance(rule.updated_at, datetime):
        return False
    if not isinstance(rule.enabled, bool):
        return False
    if not isinstance(rule.metadata, dict) or len(rule.metadata) > 256 \
            or not bounded_value_ok(rule.metadata):
        return False
    return True


def _copy_rule(rule: PolicyRule) -> PolicyRule:
    """Deep copy: callers never hold a live alias into the engine."""
    return copy.deepcopy(rule)


def _copy_set(policy_set: PolicySet) -> PolicySet:
    return copy.deepcopy(policy_set)


class PolicyEngine(Kernel):
    """Policy evaluation engine (ABAC) -- the system's policy DECISION POINT.

    This engine evaluates registered rules and returns an ALLOW/DENY verdict
    with traceability. It does NOT, by itself, hard-deny kernel actions: the
    kernel layer records the verdict unless enforcement is armed via
    ``JARVIS_KERNEL_POLICY_ENFORCE`` (see ``src/kernels/_enforcement.py``).
    """
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(self):
        self._rules: Dict[str, PolicyRule] = {}
        self._policy_sets: Dict[str, PolicySet] = {}
        self._lock = threading.RLock()

        # Register built-in policies
        self._register_builtin_policies()

    def _register_builtin_policies(self) -> None:
        """Register built-in system policies."""
        builtin_policies = [
            # Human sovereignty - always allow verified human operators
            PolicyRule(
                id="human_sovereignty",
                name="Human Sovereignty Override",
                description="Verified human operators always allowed for high-risk actions",
                conditions=[
                    PolicyCondition("actor.type", PolicyOperator.EQ, "human"),
                    PolicyCondition("action.risk_level", PolicyOperator.IN, ["HIGH", "CRITICAL"]),
                    # P10: the human claim must be backed by a registered,
                    # ACTIVE identity. A self-declared (unverified)
                    # actor.type == "human" does NOT satisfy this and thus
                    # cannot trigger the override.
                    PolicyCondition("actor.verified", PolicyOperator.EQ, True),
                ],
                action=PolicyAction.ALLOW,
                scope=PolicyScope.L0,
                precedence=1000,
            ),
            # Internal service allow.
            #
            # The kernel layer's own actions are executed by the system's own
            # code, attributed to the built-in internal service identity
            # (Policy C-1). Without this rule the only ALLOW in the built-in
            # set was human_sovereignty, so every kernel action recorded a
            # constant `deny` -- a decision that carried no information.
            #
            # `verified` is recomputed by the engine from the identity kernel
            # (see ``_compute_verified``), never trusted from the caller, so a
            # self-declared ``{"type": "service"}`` actor cannot satisfy this
            # rule.
            #
            # The action list is a plain ``list`` on purpose: the IN operator
            # only accepts list/set/tuple, and a frozenset is not a ``set``.
            PolicyRule(
                id="internal_service_allow",
                name="Internal Service Allow",
                description=(
                    "Verified internal service principals may perform "
                    "pre-approved (non authority-changing, non destructive) "
                    "kernel actions"
                ),
                conditions=[
                    PolicyCondition("actor.type", PolicyOperator.EQ, "service"),
                    PolicyCondition("actor.verified", PolicyOperator.EQ, True),
                    PolicyCondition(
                        "action.name",
                        PolicyOperator.IN,
                        sorted(INTERNAL_SERVICE_ALLOWED_ACTIONS),
                    ),
                ],
                action=PolicyAction.ALLOW,
                scope=PolicyScope.L0,
                precedence=900,
            ),
            # Default deny for unknown
            PolicyRule(
                id="default_deny",
                name="Default Deny",
                description="Deny by default if no explicit allow",
                conditions=[
                    # Match whenever an action is present to decide on.
                    # A missing action.name must NOT let an action slip
                    # through to NOT_APPLICABLE (fail-open) -- any attempted
                    # action without an explicit allow is denied.
                    PolicyCondition("action", PolicyOperator.EXISTS, True),
                ],
                action=PolicyAction.DENY,
                scope=PolicyScope.L7,
                precedence=-1000,
            ),
            # Scope enforcement
            # Right values reference other context attributes with "$";
            # they are resolved at evaluation time, not compared as
            # literal strings.
            PolicyRule(
                id="scope_enforcement",
                name="Scope Enforcement",
                description="Agents cannot exceed their autonomy scope",
                conditions=[
                    # Explicit input requirements: state what this rule needs
                    # rather than silently declining to apply when it is absent.
                    PolicyCondition("agent.scope", PolicyOperator.EXISTS, True),
                    PolicyCondition("action.required_scope", PolicyOperator.EXISTS, True),
                    PolicyCondition("agent.scope", PolicyOperator.LT, "$action.required_scope"),
                ],
                action=PolicyAction.DENY,
                scope=PolicyScope.L0,
                precedence=100,
            ),
            # Capability requirement
            # Deny when the action requires a capability the agent does
            # not hold: NOT (required capability contained in the
            # agent's capability list).
            PolicyRule(
                id="capability_required",
                name="Capability Required",
                description="Actions require matching capability",
                conditions=[
                    PolicyCondition("action.required_capability", PolicyOperator.EXISTS, True),
                    PolicyCondition(
                        "agent.capabilities",
                        PolicyOperator.CONTAINS,
                        "$action.required_capability",
                        negate=True,
                    ),
                ],
                action=PolicyAction.DENY,
                scope=PolicyScope.L1,
                precedence=200,
            ),
            # Resource quota enforcement
            #
            # Scope is L1, not L2. ``AgentPolicy.authorize`` -- the one gate
            # every agent action passes through -- evaluates at L1, and
            # ``evaluate`` keeps only rules whose scope is at or below the
            # requested scope. A rule declared L2 was therefore dropped from
            # the candidate set on the only path that could ever have applied
            # it, which made "Actions cannot exceed resource quotas" a claim
            # no caller could trigger. Resource quota is a per-action guard
            # that sits alongside ``capability_required`` (also L1), so L1 is
            # where it belongs.
            #
            # Precedence 150 is deliberate: it must outrank the app-level
            # low-risk ALLOW (``jarvis_agent_low_risk_allow``, precedence 50)
            # so that an over-budget action is denied rather than waved
            # through as "low risk".
            PolicyRule(
                id="quota_enforcement",
                name="Resource Quota Enforcement",
                description="Actions cannot exceed resource quotas",
                conditions=[
                    # Explicit input requirements. Without these the rule
                    # silently declined to apply whenever the caller omitted
                    # either number, and nothing in the decision said so.
                    PolicyCondition("resource.available", PolicyOperator.EXISTS, True),
                    PolicyCondition("action.estimated_cost", PolicyOperator.EXISTS, True),
                    PolicyCondition("resource.available", PolicyOperator.LT, "$action.estimated_cost"),
                ],
                action=PolicyAction.DENY,
                scope=PolicyScope.L1,
                precedence=150,
            ),
        ]

        for rule in builtin_policies:
            self.register_rule(rule, source="bootstrap")

    def register_rule(
        self, rule: PolicyRule, *, source: str = "register_rule"
    ) -> bool:
        """Register a policy rule and record the registration in the audit chain.

        Why this is audited (the "door is only half locked" gap)
        --------------------------------------------------------
        Before this change an attacker -- or a buggy caller -- could add a
        higher-precedence ALLOW rule with *zero* trace. That is the exact mirror
        image of the unregister gap that :meth:`unregister_rule` now closes: a
        rule that appears without an audit row is the same class of silent
        mutation as one that vanishes without one. Here we make registration a
        durable, queryable event too.

        Semantics
        ---------
        * Returns ``False`` (and records a *duplicate_id* mutation) if a rule with
          the same id already exists. This also incidentally prevents shadowing a
          protected foundation rule (``_PROTECTED_RULE_IDS`` is seeded at bootstrap
          and can never be re-registered) -- the registration-side protection is
          the duplicate-id guard, NOT a separate refusal, because bootstrap itself
          registers ``default_deny``/``human_sovereignty`` through this very
          method; a protected-id refusal here would break engine construction.
        * The change is written to the authoritative audit chain via
          :meth:`_record_rule_mutation`. The write is **best-effort (NOT
          fail-closed)**: a failed audit write never changes the registration
          outcome -- see the module audit-best-effort note.

        ``source`` is the code-path provenance (``"bootstrap"`` /
        ``"define_policy_rule"`` / ``"register_rule"``) so "where did this rule
        come from" is answerable in the chain.
        """
        source = single_line_text(source, 64) or "register_rule"
        if not _rule_shape_ok(rule):
            self._record_rule_mutation(
                grant_id_or_none(getattr(rule, "id", None)) or "invalid",
                added=False, removed=False, reason="invalid_rule",
                source=source,
                rule_meta=_audit_safe_rule_meta(rule)
                if isinstance(rule, PolicyRule) else {},
            )
            return False
        with self._lock:
            if rule.id in self._rules:
                added = False
                reason = "duplicate_id"
            elif len(self._rules) >= 10000:
                added = False
                reason = "registry_full"
            else:
                # Store a copy: mutating the caller's object after
                # registration must not rewrite the access boundary.
                self._rules[rule.id] = _copy_rule(rule)
                added = True
                reason = None
        self._record_rule_mutation(
            rule.id,
            added=added,
            removed=False,
            reason=reason,
            source=source,
            rule_meta=_audit_safe_rule_meta(rule),
        )
        return added

    @kernel_action("policy.unregister_rule", policy=False, audit=False)
    def unregister_rule(self, rule_id: str) -> bool:
        """Unregister a policy rule.

        The fail-closed / human-sovereign foundation (``_PROTECTED_RULE_IDS``)
        can never be removed: an attempt is refused (returns ``False``), logged,
        and recorded as a *blocked* mutation so the tamper attempt is visible in
        the authoritative audit chain. Every non-protected removal is likewise
        recorded, so a rule can never disappear from the engine without a trace.
        """
        if grant_id_or_none(rule_id) is None:
            return False
        with self._lock:
            if rule_id in _PROTECTED_RULE_IDS:
                removed = False
                reason = "protected_rule"
            elif rule_id in self._rules:
                del self._rules[rule_id]
                removed = True
                reason = None
            else:
                # Nothing to remove: no state change, no attack signal worth a row.
                return False

        if reason == "protected_rule":
            # Hard refusal: keep the fail-closed default and the human override.
            logger.warning(
                "refused to unregister protected policy rule %r -- the "
                "fail-closed foundation cannot be switched off", rule_id,
            )
        self._record_rule_mutation(
            rule_id, added=False, removed=removed, reason=reason,
            source="unregister_rule",
        )
        return removed

    def get_rule(self, rule_id: str) -> Optional[PolicyRule]:
        """Get rule by ID (a copy; never a live alias)."""
        if grant_id_or_none(rule_id) is None:
            return None
        with self._lock:
            rule = self._rules.get(rule_id)
            return _copy_rule(rule) if rule is not None else None

    def list_rules(self, enabled_only: bool = True) -> List[PolicyRule]:
        """List all rules."""
        with self._lock:
            rules = [_copy_rule(r) for r in self._rules.values()
                     if _rule_shape_ok(r) or r.id in _PROTECTED_RULE_IDS]
            # Only a real False lists disabled rules; a garbage
            # "false" string previously listed them too.
            if enabled_only is not False:
                rules = [r for r in rules
                         if r.enabled is True
                         or r.id in _PROTECTED_RULE_IDS]
            return sorted(
                rules,
                key=lambda r: precedence_or_none(r.precedence) or 0,
                reverse=True)

    def create_policy_set(
        self,
        id: str,
        name: str,
        description: str,
        rule_ids: List[str],
        scope: PolicyScope = PolicyScope.L0
    ) -> PolicySet:
        """Create a named policy set from rule IDs.

        Unknown rule ids are skipped (existing contract); a garbage
        or duplicate set id is refused instead of silently
        overwriting a set other callers evaluate against.
        """
        if grant_id_or_none(id) is None \
                or not isinstance(name, str) or len(name) > 512 \
                or not isinstance(description, str) \
                or len(description) > 4096 \
                or not isinstance(scope, PolicyScope) \
                or not isinstance(rule_ids, (list, tuple)) \
                or len(rule_ids) > 1000:
            raise ValueError("policy set shape invalid")
        with self._lock:
            if id in self._policy_sets:
                raise ValueError("policy set already exists")
            if len(self._policy_sets) >= 1000:
                raise ValueError("policy set registry full")
            member_ids = []
            for rid in rule_ids:
                if isinstance(rid, str) and rid in self._rules \
                        and rid not in member_ids:
                    member_ids.append(rid)
            rules = [_copy_rule(self._rules[rid]) for rid in member_ids]
            policy_set = PolicySet(
                id=id,
                name=name,
                description=description,
                rules=rules,
                rule_ids=member_ids,
                scope=scope,
            )
            self._policy_sets[id] = policy_set
            return _copy_set(policy_set)

    def get_policy_set(self, set_id: str) -> Optional[PolicySet]:
        """Get policy set by ID (a copy; never a live alias)."""
        if grant_id_or_none(set_id) is None:
            return None
        with self._lock:
            found = self._policy_sets.get(set_id)
            if found is None:
                return None
            refreshed = _copy_set(found)
            member_ids = refreshed.rule_ids or \
                [r.id for r in refreshed.rules if isinstance(r, PolicyRule)]
            refreshed.rule_ids = [rid for rid in member_ids
                                  if rid in self._rules]
            refreshed.rules = [_copy_rule(self._rules[rid])
                               for rid in refreshed.rule_ids]
            return refreshed

    @kernel_action("policy.evaluate", policy=False, audit=False)
    def evaluate(
        self,
        context: Dict[str, Any],
        scope: Optional[PolicyScope] = None,
        policy_set_id: Optional[str] = None
    ) -> PolicyDecision:
        """Evaluate policies against context -- and record the decision.

        Every authorization decision is appended to the authoritative audit
        chain (``_record_decision``) before it is returned, so ALLOW/DENY are no
        longer observable only in memory. The audit write is evidence-only: it
        can never change the decision, and a failed write is reported via the
        CRIT-1C failure counter rather than breaking authorization.

        (The earlier ``@kernel_action`` form was rejected: the action names are
        not in ``KERNEL_ACTION_RISK``, which fails the completeness guard, and
        with ``policy=False`` it recorded no actual verdict. This implementation
        writes the decision directly.)
        """
        decision = self._evaluate_decision(context, scope, policy_set_id)
        self._record_decision(decision)
        return decision

    def _evaluate_decision(
        self,
        context: Dict[str, Any],
        scope: Optional[PolicyScope] = None,
        policy_set_id: Optional[str] = None
    ) -> PolicyDecision:
        """Core evaluation (no audit write).

        LOCK ORDER -- this method must never ask the Identity Kernel for
        anything while holding ``self._lock``. ``_compute_verified`` calls
        ``IdentityManager.get_identity``, which takes the identity lock; the
        nested call is therefore ``policy -> identity``. Member creation is the
        opposite order: ``create_member_account`` holds the identity lock and
        then calls a ``@kernel_action`` method whose adjudication lands here
        (``identity -> policy``). Both locks are ``RLock``, but re-entrancy only
        helps the *same* thread: with two threads the pair deadlocks. Measured
        with two threads (one ``create_member_account``, one
        ``evaluate_policy_simple``): frozen at ``with self._lock`` below after
        one iteration each. Verification is pure input preparation, so it runs
        before the lock is taken.
        """
        if not isinstance(context, dict):
            return PolicyDecision(
                decision=PolicyEffect.DENY, matched_rules=[],
                denied_rules=[], abstained_rules=[],
                traceability=["invalid-context"], context={})
        # Scope: exact PolicyScope or exact L0-L7 text; garbage
        # scope denies instead of crashing / reading not-applicable.
        if scope is not None and not isinstance(scope, PolicyScope):
            if isinstance(scope, str) and scope in PolicyScope.__members__:
                scope = PolicyScope[scope]
            else:
                return PolicyDecision(
                    decision=PolicyEffect.DENY, matched_rules=[],
                    denied_rules=[], abstained_rules=[],
                    traceability=["invalid-scope"],
                    context=dict(context))
        # Ensure the human-verification signal is present on the
        # actor/agent context so the human_sovereignty rule can gate
        # on it (P10). We never trust a caller-supplied "verified"
        # flag: it is recomputed from the identity kernel here.
        # Deep copy: the decision carries this context, and a
        # shallow copy let the caller rewrite the judged context
        # (and the audit extract) after the verdict.
        try:
            context = copy.deepcopy(context)
        except Exception:
            context = dict(context)
        # actor.verified AND agent.verified are reserved signals:
        # each is recomputed from its own identity claim, never
        # trusted from the caller.  Previously agent.verified was
        # only overwritten when actor was a dict, so a bare
        # {"agent": {"verified": true}} satisfied verified rules.
        for key in ("actor", "agent"):
            party = context.get(key)
            if isinstance(party, dict):
                party["verified"] = self._compute_verified(party)
            elif key in context:
                context[key] = {}

        with self._lock:
            if not is_servable(self):
                # Lifecycle gate: PAUSED/STOPPED -> DENY (a sovereign "engine
                # unavailable = deny" verdict, committed in 8be3d0d6). This verdict
                # is still recorded: evaluate() calls _record_decision on the
                # returned decision unconditionally, so the sovereign deny is NOT
                # silent. (The early return here precedes that audited call -- the
                # record is written by the caller, not skipped.)
                return PolicyDecision(
                    decision=PolicyEffect.DENY,
                    matched_rules=[],
                    denied_rules=[],
                    abstained_rules=[],
                    traceability=[
                        f"lifecycle-gate:policy engine is {self.lifecycle.value}"
                    ],
                    context=dict(context),
                )

            # Determine which rules to evaluate.  A named set that
            # does not exist denies: falling back to ALL rules let a
            # typo'd set id evaluate against global ALLOW rules the
            # caller never asked for.
            if policy_set_id is not None:
                if grant_id_or_none(policy_set_id) is None \
                        or policy_set_id not in self._policy_sets:
                    return PolicyDecision(
                        decision=PolicyEffect.DENY, matched_rules=[],
                        denied_rules=[], abstained_rules=[],
                        traceability=["unknown-policy-set"],
                        context=dict(context))
                policy_set = self._policy_sets[policy_set_id]
                member_ids = policy_set.rule_ids or [
                    r.id for r in policy_set.rules
                    if isinstance(r, PolicyRule)]
                # Resolve against the current registry: a rule
                # unregistered/disabled since set creation must
                # not keep deciding from the snapshot.
                rules = [self._rules[rid] for rid in member_ids
                         if rid in self._rules]
            else:
                rules = list(self._rules.values())
            # Stored garbage (direct insertion) never decides;
            # protected rules stay candidates regardless.
            rules = [r for r in rules if _rule_shape_ok(r)
                     or getattr(r, "id", None) in _PROTECTED_RULE_IDS]

            # Filter by scope
            if scope is not None:
                scope_order = {s: i for i, s in enumerate(PolicyScope)}
                rules = [r for r in rules
                         if isinstance(r.scope, PolicyScope)
                         and scope_order[r.scope] <= scope_order[scope]]

            # Filter enabled (only true True). Protected rules cannot
            # be switched off by clearing ``PolicyRule.enabled``.
            rules = [r for r in rules if r.enabled is True
                     or r.id in _PROTECTED_RULE_IDS]
            for r in rules:
                if r.enabled is not True and r.id in _PROTECTED_RULE_IDS:
                    _warn_protected_rule_disabled(r)

            # Sort by precedence (judged; garbage reads 0)
            rules = sorted(
                rules,
                key=lambda r: precedence_or_none(r.precedence) or 0,
                reverse=True)

            matched = []
            denied = []
            abstained = []
            traceability = []
            unapplied_deny_rules: List[PolicyRule] = []
            unresolved_operands: List[str] = []

            # Evaluate rules in precedence order
            for rule in rules:
                if _rule_matches(rule, context):
                    traceability.append(f"RULE:{rule.id}:{rule.action.value}")
                    if rule.action == PolicyAction.ALLOW:
                        matched.append(_copy_rule(rule))
                        # First ALLOW with highest precedence wins (unless DENY with higher precedence)
                        # Check if there's a higher precedence DENY
                        # Equal precedence: DENY wins the tie,
                        # regardless of registration order.
                        higher_deny = any(
                            getattr(r, "action", None) is PolicyAction.DENY
                            and (precedence_or_none(r.precedence) or 0)
                            >= (precedence_or_none(rule.precedence) or 0)
                            for r in rules
                            if _rule_matches(r, context)
                        )
                        if not higher_deny:
                            return PolicyDecision(
                                decision=PolicyEffect.ALLOW,
                                matched_rules=matched,
                                denied_rules=denied,
                                abstained_rules=abstained,
                                traceability=traceability,
                                context=context,
                                unapplied_deny_rules=unapplied_deny_rules,
                                unresolved_operands=unresolved_operands,
                            )
                    elif rule.action == PolicyAction.DENY:
                        denied.append(_copy_rule(rule))
                        # DENY with highest precedence wins immediately
                        return PolicyDecision(
                            decision=PolicyEffect.DENY,
                            matched_rules=matched,
                            denied_rules=denied,
                            abstained_rules=abstained,
                            traceability=traceability,
                            context=context,
                            unapplied_deny_rules=unapplied_deny_rules,
                            unresolved_operands=unresolved_operands,
                        )
                    elif rule.action == PolicyAction.ABSTAIN:
                        abstained.append(_copy_rule(rule))
                else:
                    # A DENY rule that declined to apply because a required
                    # attribute was absent is a control that did NOT run. The
                    # decision must never look like "the rule applied and the
                    # action passed it" -- record the gap explicitly instead.
                    if rule.action == PolicyAction.DENY:
                        missing: List[str] = []
                        for condition in rule.conditions:
                            missing.extend(condition.missing_operands(context))
                        if missing:
                            unapplied_deny_rules.append(_copy_rule(rule))
                            for path in missing:
                                if path not in unresolved_operands:
                                    unresolved_operands.append(path)

            # No explicit ALLOW - check if any DENY matched
            if denied:
                return PolicyDecision(
                    decision=PolicyEffect.DENY,
                    matched_rules=matched,
                    denied_rules=denied,
                    abstained_rules=abstained,
                    traceability=traceability,
                    context=context,
                    unapplied_deny_rules=unapplied_deny_rules,
                    unresolved_operands=unresolved_operands,
                )

            # No applicable rules
            return PolicyDecision(
                decision=PolicyEffect.NOT_APPLICABLE,
                matched_rules=matched,
                denied_rules=denied,
                abstained_rules=abstained,
                traceability=traceability,
                context=context,
                unapplied_deny_rules=unapplied_deny_rules,
                unresolved_operands=unresolved_operands,
            )

    def _record_decision(self, decision: "PolicyDecision") -> Optional[str]:
        """Append the authorization decision to the authoritative audit chain.

        Returns the audit ``event_id``, or ``None`` when no record was written
        (nested evaluation, or the audit channel refused). A ``None`` NEVER
        changes the decision: this is an evidence channel, not a control point.
        """
        if getattr(_evaluation_audit_guard, "active", False):
            # Nested: we are already inside an audit write triggered by an outer
            # evaluation. Recording again would recurse and multiply rows for one
            # decision.
            return None
        _evaluation_audit_guard.active = True
        try:
            from src.kernels.audit import (
                AuditEventType,
                AuditScope,
                log_event,
                record_audit_failure,
            )
        except Exception as exc:  # pragma: no cover - import must never break policy
            logger.warning("policy decision audit unavailable (import failed): %s", exc)
            return None

        actor_shape = _audit_safe_actor(decision.context)
        decisive = decision.denied_rules[0] if decision.denied_rules else (
            decision.matched_rules[0] if decision.matched_rules else None
        )
        is_deny = decision.decision == PolicyEffect.DENY
        if actor_shape.get("principal"):
            principal_id = (
                f"{actor_shape.get('type') or 'actor'}:{actor_shape['principal']}"
            )
        else:
            # NOT identity-resolved: the audit store keys events by principal, and
            # resolving here would risk an adjudication re-entering the engine. The
            # actor's claimed type/principal are recorded in ``judged_actor``
            # instead; this is a known limitation, not a hidden one.
            principal_id = "policy:unattributed"
        details = {
            # The decision itself. This is the fact the HC-01 chain was missing:
            # before this change an ALLOW/DENY existed only in memory.
            "action": POLICY_EVALUATE_ACTION,
            "policy_decision": decision.decision.value,
            # Which rule produced it (the decisive one) plus the full ordered
            # trace of everything that matched -- "why" is as auditable as "what".
            "policy_rule": decisive.id if decisive is not None else "none",
            "policy_traceability": list(decision.traceability),
            # Controls that did NOT run because an operand was absent (P0-3b).
            # Silently dropping these would make "the quota rule never fired"
            # read like "the action passed the quota rule".
            "policy_unapplied_deny_rules": [
                r.id for r in decision.unapplied_deny_rules
            ],
            "policy_unresolved_operands": list(decision.unresolved_operands),
            # Deliberately NOT the whole context: a request payload can carry
            # attributes/secrets. Only the identity of what was judged is recorded.
            "judged_action": _audit_safe_action(decision.context),
            "judged_actor": actor_shape,
        }
        if is_deny:
            details["denial_reason"] = f"policy_deny:{details['policy_rule']}"
        try:
            event = log_event(
                event_type=AuditEventType.POLICY_EVAL,
                principal_id=principal_id,
                scope=AuditScope.L0,
                outcome="denied" if is_deny else "success",
                details=details,
                correlation_id=uuid.uuid4().hex,
            )
            return getattr(event, "event_id", None)
        except Exception as exc:
            # Evidence channel down: the decision still stands and is still
            # returned to the caller. What must never happen is silence -- bump
            # the CRIT-1C failure counter and say so.
            logger.warning(
                "POLICY DECISION NOT RECORDED decision=%s rule=%s action=%s: %s",
                details["policy_decision"], details["policy_rule"],
                details["judged_action"].get("name"), exc,
            )
            try:
                record_audit_failure()
            except Exception:  # pragma: no cover
                pass
            return None
        finally:
            _evaluation_audit_guard.active = False

    def _record_rule_mutation(
        self,
        rule_id: str,
        *,
        added: bool = False,
        removed: bool = False,
        reason: Optional[str] = None,
        source: str = "unknown",
        rule_meta: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        """Append a rule-set insert/removal (or blocked attempt) to the audit chain.

        BEST-EFFORT -- NOT fail-closed (see module audit-best-effort note). If the
        audit channel throws, the rule change still stands and is still returned to
        the caller; we only bump the CRIT-1C failure counter and log. A missing
        audit row must never change an authorization outcome -- this is an evidence
        channel, not a control point.

        ``added`` is True for a successful registration; ``removed`` is True for a
        successful removal; a blocked attempt (protected-rule refusal, or a
        duplicate-id registration) sets neither but carries a ``reason``.
        """
        source = single_line_text(source, 64) or "unknown"
        rule_id = single_line_text(rule_id, 128) or "invalid"
        if getattr(_evaluation_audit_guard, "active", False):
            # Nested: we are already inside an audit write triggered by an outer
            # decision evaluation. Recording again would recurse.
            return None
        _evaluation_audit_guard.active = True
        try:
            from src.kernels.audit import (
                AuditEventType,
                AuditScope,
                log_event,
                record_audit_failure,
            )
        except Exception as exc:  # pragma: no cover - import must never break policy
            logger.warning("policy rule-mutation audit unavailable (import): %s", exc)
            return None

        if added and not removed:
            change = "rule_added"
            outcome = "success"
        elif removed and not added:
            change = "rule_removed"
            outcome = "success"
        else:
            # Blocked attempt: protected-rule refusal (the fail-closed foundation
            # cannot be removed) or a duplicate-id registration.
            change = "blocked_remove" if reason == "protected_rule" else "blocked_add"
            outcome = "blocked" if reason == "protected_rule" else "success"

        details = {
            # The action name mirrors the @kernel_action convention so these rows
            # line up if/when register/unregister are promoted to decorated actions.
            "action": POLICY_REGISTER_RULE_ACTION if added else POLICY_UNREGISTER_RULE_ACTION,
            "policy_rule": rule_id,
            "rule_added": added,
            "rule_removed": removed,
            "rule_change": change,
            "rule_source": source,
            "rule_mutation_reason": reason,
            # Explicit timestamp (in addition to the one log_event stamps) so
            # "when" is answerable directly from the event, not only by chain order.
            "recorded_at": utc_now().isoformat(),
        }
        if rule_meta is not None:
            details["rule_meta"] = rule_meta
        if reason == "protected_rule":
            details["denial_reason"] = "protected_rule"
        try:
            event = log_event(
                event_type=AuditEventType.STATE_CHANGE,
                principal_id="policy:engine",
                scope=AuditScope.L0,
                outcome=outcome,
                details=details,
                correlation_id=uuid.uuid4().hex,
            )
            return getattr(event, "event_id", None)
        except Exception as exc:
            logger.warning(
                "POLICY RULE MUTATION NOT RECORDED rule=%s change=%s reason=%s: %s",
                rule_id, change, reason, exc,
            )
            try:
                record_audit_failure()
            except Exception:  # pragma: no cover
                pass
            return None
        finally:
            _evaluation_audit_guard.active = False

    def evaluate_simple(
        self,
        actor: Dict[str, Any],
        action: Dict[str, Any],
        resource: Optional[Dict[str, Any]] = None,
        scope: Optional[PolicyScope] = None
    ) -> PolicyDecision:
        """Simple evaluation with actor/action/resource.

        The actor dict is mirrored under the "agent" key so the builtin
        scope/capability/quota rules (which read "agent.*") also apply
        on this path. "agent.*" is the canonical key for agent
        attributes; "actor.type" remains the canonical key for the
        human/agent distinction.
        """
        actor = dict(actor) if isinstance(actor, dict) else {}
        actor["verified"] = self._compute_verified(actor)
        action = action if isinstance(action, dict) else {}
        context = {
            "actor": actor,
            "agent": actor,
            "action": action,
            "resource": resource if isinstance(resource, dict) else {},
        }
        decision = self.evaluate(context, scope)
        logger.debug(
            "policy.evaluate_simple action=%s risk=%s is_allowed=%s is_denied=%s",
            action.get("name"),
            action.get("risk_level"),
            decision.is_allowed,
            decision.is_denied,
        )
        return decision

    def _is_verified_human(self, actor: Dict[str, Any]) -> bool:
        """Return True iff the actor is a registered, ACTIVE human (P10).

        A human sovereignty override is only legitimate for an actor whose
        identity has been verified by the Identity Kernel. The actor must
        reference a known identity (by ``id`` / ``identity_id`` /
        ``principal``); that identity must exist, be ACTIVE, and -- since
        Policy C-7 -- be **positively registered as a human**
        (``metadata["kind"] == "human"``). A bare ``actor.type == "human"``
        with no verifiable identity is treated as unverified and cannot
        trigger the override.

        C-7 changed this from a reverse exclusion ("kind is not service") to
        a positive allowlist. The old form **failed open**: the built-in
        ``system`` identity carries no ``kind`` at all, so it counted as a
        verified human and could hold human sovereignty -- recording a machine
        as the approver of a CRITICAL action. Merely not being a service is
        not evidence of being human.
        """
        ref = actor.get("id") or actor.get("identity_id") or actor.get("principal")
        if not ref:
            return False
        try:
            from src.kernels.identity import get_identity_manager, IdentityStatus
        except Exception:
            return False
        try:
            mgr = get_identity_manager()
            ident = mgr.get_identity(ref) or mgr.get_identity_by_principal(ref)
        except Exception:
            return False
        if ident is None:
            return False
        if ident.status != IdentityStatus.ACTIVE:
            return False
        # Positive allowlist (Policy C-7). A *service* identity must never
        # satisfy the human verifier: the actor TYPE selects which verifier
        # runs, but a caller could pass ``{"type": "human", "principal":
        # <service-id>}`` to smuggle the internal service principal past the
        # human-sovereignty gate. Requiring kind == "human" closes that
        # spoofing vector (Policy C-3) *and* the unmarked-machine hole: an
        # identity with no kind marker is no longer assumed human.
        from src.kernels.identity import is_human_identity
        return is_human_identity(ident)

    def _compute_verified(self, actor: Dict[str, Any]) -> bool:
        """Dispatch identity verification by actor type.

        ``human`` actors are verified against a registered ACTIVE human
        identity; ``service`` actors against a registered ACTIVE identity
        explicitly marked as a service. Anything else is unverified.

        Type dispatch matters because the two rules that consume ``verified``
        (``human_sovereignty`` and ``internal_service_allow``) must not be
        satisfiable by one another's identities: a human identity referenced
        by a ``service`` actor fails ``_is_verified_service`` (metadata kind
        mismatch) and vice versa.

        NOTE: only the *type string* selects the verifier. The flag itself is
        always recomputed here, never read from the caller.
        """
        if actor.get("type") == "service":
            return self._is_verified_service(actor)
        return self._is_verified_human(actor)

    def _is_verified_service(self, actor: Dict[str, Any]) -> bool:
        """Return True iff the actor is a registered, ACTIVE *service* identity.

        Same trust model as ``_is_verified_human``: the actor must reference a
        known identity (by ``id`` / ``identity_id`` / ``principal``), that
        identity must exist and be ACTIVE, and it must carry
        ``metadata["kind"] == "service"`` so that a human or agent identity
        cannot be smuggled in behind a ``type: "service"`` claim.

        Verification is revocable: suspending or deactivating the identity
        (or clearing its ``kind`` marker) suppresses every allow granted by
        ``internal_service_allow``.
        """
        ref = actor.get("id") or actor.get("identity_id") or actor.get("principal")
        if not ref:
            return False
        try:
            from src.kernels.identity import get_identity_manager, IdentityStatus
        except Exception:
            return False
        try:
            mgr = get_identity_manager()
            ident = mgr.get_identity(ref) or mgr.get_identity_by_principal(ref)
        except Exception:
            return False
        if ident is None:
            return False
        if ident.status != IdentityStatus.ACTIVE:
            return False
        metadata = ident.metadata if isinstance(ident.metadata, dict) else {}
        return metadata.get("kind") == "service"

    def stats(self) -> Dict[str, Any]:
        """Get engine statistics."""
        with self._lock:
            enabled = sum(1 for r in self._rules.values()
                          if getattr(r, "enabled", None) is True)
            return {
                "total_rules": len(self._rules),
                "enabled_rules": enabled,
                "policy_sets": len(self._policy_sets),
                "by_action": {
                    "allow": sum(1 for r in self._rules.values() if getattr(r, "action", None) is PolicyAction.ALLOW),
                    "deny": sum(1 for r in self._rules.values() if getattr(r, "action", None) is PolicyAction.DENY),
                    "abstain": sum(1 for r in self._rules.values() if getattr(r, "action", None) is PolicyAction.ABSTAIN),
                },
                "by_scope": {s.value: sum(1 for r in self._rules.values() if getattr(r, "scope", None) is s) for s in PolicyScope},
            }


# Global policy engine instance
_global_engine: Optional[PolicyEngine] = None
_global_lock = threading.Lock()


def get_policy_engine() -> PolicyEngine:
    """Get or create the global policy engine."""
    global _global_engine
    if _global_engine is None:
        with _global_lock:
            if _global_engine is None:
                _global_engine = PolicyEngine()
                _global_engine.initialize()  # 存在即 READY：构造完成即视为就绪
    return _global_engine


# Convenience functions
def define_policy_rule(
    id: str,
    name: str,
    description: str,
    conditions: List[Dict[str, Any]],
    action: PolicyAction,
    scope: PolicyScope = PolicyScope.L0,
    precedence: int = 0,
) -> PolicyRule:
    """Define and register a policy rule (invalid shape raises)."""
    if not isinstance(conditions, (list, tuple)) \
            or len(conditions) > 256 \
            or any(not isinstance(c, dict) for c in conditions):
        raise ValueError("policy rule shape invalid")
    try:
        built = [PolicyCondition(**c) for c in conditions]
    except TypeError as exc:
        raise ValueError("policy rule shape invalid") from exc
    rule = PolicyRule(
        id=id, name=name, description=description, conditions=built,
        action=action, scope=scope, precedence=precedence,
    )
    engine = get_policy_engine()
    if not engine.register_rule(rule, source="define_policy_rule"):
        existing = engine.get_rule(id)
        if existing is None:
            raise ValueError("policy rule shape invalid")
        return existing
    return engine.get_rule(id) or _copy_rule(rule)


def evaluate_policy(
    context: Dict[str, Any],
    scope: Optional[PolicyScope] = None,
    policy_set_id: Optional[str] = None
) -> PolicyDecision:
    """Evaluate policies."""
    return get_policy_engine().evaluate(context, scope, policy_set_id)


def evaluate_policy_simple(
    actor: Dict[str, Any],
    action: Dict[str, Any],
    resource: Optional[Dict[str, Any]] = None,
    scope: Optional[PolicyScope] = None
) -> PolicyDecision:
    """Simple policy evaluation."""
    return get_policy_engine().evaluate_simple(actor, action, resource, scope)


def create_policy_set(
    id: str,
    name: str,
    description: str,
    rule_ids: List[str],
    scope: PolicyScope = PolicyScope.L0
) -> PolicySet:
    """Create a policy set."""
    return get_policy_engine().create_policy_set(id, name, description, rule_ids, scope)
