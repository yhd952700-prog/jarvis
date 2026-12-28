"""Policy C-4 — deployment-side kernel enforcement control.

The environment variable's **library default is OFF**: with it unset, nothing is
enforced. That is a statement about *this module*, not about the deployment --
the production manifest overrides the default and arms ``CRITICAL``
(``docker-compose.prod.yml:69``). "Default OFF" below therefore describes what an
unset variable does, not what production runs. Reading the two as the same thing
is how "record-only" gets mistaken for a deployment fact.

Rationale
---------
Turning "Policy Controlled" from *recorded* (L1) into *enforced* (L2) for the
43 kernel actions is a **deployment** decision, not a matter of editing 43
decorator call sites. Scattering ``enforce=True`` across the kernel layer would:

* make the rollout un-greppable and un-auditable (43 places to get right);
* make a partial rollout impossible to express;
* remove the single control point an operator needs to turn enforcement off
  during an incident.

So the 43 production sites keep ``enforce=False`` (the AST guard in
``scripts/verify_c2_enforcement.py`` still asserts this, and still should), and
this module provides the one explicit, reversible control point.

Selection syntax (env ``JARVIS_KERNEL_POLICY_ENFORCE``)
-------------------------------------------------------
===========================  ==========================================
value                        effect
===========================  ==========================================
``""`` (unset)               nothing enforced -- L1 (library default; prod arms CRITICAL)
``CRITICAL``                 every CRITICAL action
``HIGH,CRITICAL``            every HIGH and CRITICAL action, minus exemptions
``capability.retire``        exactly that action
``CRITICAL,memory.auto_cleanup``  a mix of tiers and explicit action names
===========================  ==========================================

Audited exemptions (C-6)
------------------------
A tier name expands to every action of that tier *except* the ones listed in
:data:`EXEMPT_ACTIONS`. An exemption is not a policy judgement -- it is a
recorded **call-site measurement**: an action that production code actually
invokes on a normal path may not be armed, because arming it would convert a
working flow into a "wait for a human" (an availability regression, not a
security gain). Each exemption carries its evidence and the condition under
which it should be revisited. Naming an exempt action explicitly in the spec
raises (fail-loud) rather than silently arming or silently ignoring it.

Fail-loud, never fail-silent
----------------------------
A token that is neither a tier name nor a known kernel action raises
``ValueError`` at read time; a LOW/MEDIUM action name raises too (the C-3
channel never escalates those, so such an entry would be an inert entry that
*looks* like enforcement). A typo therefore breaks the request loudly instead
of leaving the system quietly unenforced.

Enforcement never weakens OD-010
--------------------------------
This switch only decides *whether* the C-2 gate is armed. The verdict itself
still comes from the policy engine, which re-verifies the human identity from
the Identity Kernel. With enforcement armed and no approval grant, a
HIGH/CRITICAL kernel action raises ``PolicyDeferredError`` ("wait for a human"),
not a silent allow.
"""

from __future__ import annotations

import logging
import os
from typing import Dict, FrozenSet, Optional

from src.common.singleton import ReloadableCache

logger = logging.getLogger("jarvis.kernel.enforcement")

#: Environment variable holding the enforcement selection.
ENV_VAR = "JARVIS_KERNEL_POLICY_ENFORCE"

#: Actions that a tier expansion must NOT arm, with the measurement that put
#: them here. Keyed by kernel action name; the value is the recorded reason.
#:
#: The bar for an entry: production code (``src/``, excluding tests) reaches the
#: action on a path that runs during normal operation, so arming it would break
#: a working flow. Speculative future call sites do *not* qualify -- those are
#: caught by ``scripts/verify_armed_actions_are_inert.py`` in CI at the moment
#: they are written, which is the intended time to have the conversation.
EXEMPT_ACTIONS: Dict[str, str] = {
    "capability.register": (
        "Live startup call site: get_capability_registry() lazily calls "
        "_register_builtin_capabilities() -> CapabilityRegistry.register() to "
        "install the 12 built-in kernel capabilities. Arming it makes "
        "PolicyDeferredError escape the registry bootstrap, so every consumer of "
        "the capability kernel fails. Measured 2026-09-12 (Round 75) by arming "
        "it alone in a fresh process: probe 'capability.bootstrap' raises. "
        "Revisit if the bootstrap is given an exempt internal path."
    ),
}

_cache: ReloadableCache[FrozenSet[str]] = ReloadableCache()
reload = _cache.reload


def parse_spec(spec: str) -> FrozenSet[str]:
    """Resolve a selection string to the concrete set of enforced actions.

    Args:
        spec: comma-separated tier names (``HIGH`` / ``CRITICAL``) and/or kernel
            action names. Empty/whitespace means "nothing enforced".

    Raises:
        ValueError: on an unknown token, an action name that is not
            enforcement-gated (LOW/MEDIUM), or an action name listed in
            :data:`EXEMPT_ACTIONS`.
    """
    from src.common.kernel_value import spec_token_normalized, spec_tokens_or_none
    from src.kernels._risk_classification import (
        ENFORCED_TIERS,
        KERNEL_ACTION_RISK,
        RiskTier,
        get_action_risk,
    )

    tokens = spec_tokens_or_none(spec)
    if tokens is None:
        # Fail loud with the documented error type; exact bounded
        # strings only, never echo the spec back.
        raise ValueError(f"{ENV_VAR}: spec must be a bounded string")
    if not tokens:
        return frozenset()

    tier_by_name = {t.value.upper(): t for t in RiskTier}
    gated_tiers = {t for t in ENFORCED_TIERS}
    selected: set = set()

    for raw in tokens:
        # Fullwidth operator spellings fold like tier judgement does;
        # invisible/bidi filler stays unknown and fail-loud.
        token = spec_token_normalized(raw)
        if not token:
            continue
        upper = token.upper()
        if upper in tier_by_name:
            tier = tier_by_name[upper]
            if tier not in gated_tiers:
                raise ValueError(
                    f"{ENV_VAR}: tier {upper} is not enforcement-gated "
                    f"(only {sorted(t.value for t in gated_tiers)} can be enforced)"
                )
            selected.update(
                a
                for a in list(KERNEL_ACTION_RISK)
                if (get_action_risk(a) is not None
                    and get_action_risk(a).tier is tier
                    and a not in EXEMPT_ACTIONS)
            )
            continue
        rec = get_action_risk(token)
        if rec is None and token.lower() != token:
            rec = get_action_risk(token.lower())
            if rec is not None:
                token = token.lower()
        if rec is not None:
            if token in EXEMPT_ACTIONS:
                raise ValueError(
                    f"{ENV_VAR}: action {token!r} is exempt from enforcement"
                )
            tier = rec.tier
            if tier not in gated_tiers:
                raise ValueError(
                    f"{ENV_VAR}: action {token!r} is {tier.value}, which the C-3 "
                    "channel never escalates -- enforcing it would be inert"
                )
            selected.add(token)
            continue
        raise ValueError(f"{ENV_VAR}: unknown tier or kernel action")

    return frozenset(selected)


def enforced_actions() -> FrozenSet[str]:
    """The set of actions currently selected for enforcement (empty = off)."""
    spec = os.environ.get(ENV_VAR, "")
    return _cache.get(spec, lambda: parse_spec(spec))


def is_enforced(action: str, tier: Optional[str] = None) -> bool:
    """True iff ``action`` is currently selected for kernel enforcement.

    ``tier`` is optional and only ever *narrows* the answer: LOW/MEDIUM can
    never be enforced, whatever the configuration says.
    """
    from src.common.kernel_value import action_name_or_none, risk_tier_or_none

    if action_name_or_none(action) is None:
        return False
    if tier is not None:
        # Judged tier: a stored lower/fullwidth/padded spelling closes
        # the same gate the enum closes, never silently disarms.
        if risk_tier_or_none(tier) not in ("HIGH", "CRITICAL"):
            return False
    return action in enforced_actions()


def describe() -> Dict[str, object]:
    """Operational snapshot of the enforcement configuration (audit/dashboard)."""
    from src.common.kernel_value import enforcement_text_echo, spec_echo

    spec = os.environ.get(ENV_VAR, "")
    try:
        actions = sorted(enforced_actions())
        error: Optional[str] = None
    except ValueError as exc:
        actions = []
        error = enforcement_text_echo(
            str(exc), 512, "invalid enforcement configuration")
    return {
        "env_var": ENV_VAR,
        # Known-shape echo only: raw env text (secret-shaped, bidi,
        # giant) must not ride into dashboards/audit snapshots.
        "spec": spec_echo(spec),
        "enabled": bool(actions),
        "enforced_actions": actions,
        "count": len(actions),
        "exempt_actions": sorted(EXEMPT_ACTIONS),
        "config_error": error,
    }
