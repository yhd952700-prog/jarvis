"""JARVIS Computer: single authority for computer leases/lifecycle,
the per-Space local-desktop switch, sandbox validation, and the
unified desktop/automation guard, and the Terminal authority
(src.computer.terminal, Hermes port).

Execution backends remain where they live (ai/desktop_control,
automation, plugins/sandbox); this package owns the registry and
the policy they must all check against.  Lease decisions live in the TS core
(sidecar/src/computer-lease.ts, Rakazo port); lease.py is persistence only.
See lease.py, sandbox_policy.py (contract adapter to the TS security core), guard.py
(merged former dual guards).
"""
from .guard import (
    ALWAYS_ASK_KINDS,
    APPROVAL_REQUIRED_KINDS,
    ActionRule,
    Guard,
    ParamConstraint,
    check_page_state,
    check_url,
    is_always_ask,
    requires_approval,
    target_matches,
)
from .lease import (
    ComputerLease,
    ComputerLeaseRegistry,
    ComputerState,
    LeaseError,
    damage_recovery,
    get_default_registry,
    is_abandoned_claim,
    reset_default_registry,
)
from .sandbox_policy import (
    BindMount,
    SandboxPolicyError,
    blocked_bind_reason,
    plan_mounts,
    sanitize_env_vars,
    split_bind_spec,
    validate_sandbox_security,
)

__all__ = [
    "ALWAYS_ASK_KINDS", "APPROVAL_REQUIRED_KINDS", "ActionRule",
    "BindMount", "ComputerLease", "ComputerLeaseRegistry",
    "ComputerState", "Guard", "LeaseError", "ParamConstraint",
    "SandboxPolicyError", "blocked_bind_reason", "check_page_state",
    "check_url", "damage_recovery", "get_default_registry",
    "is_abandoned_claim", "is_always_ask", "plan_mounts",
    "requires_approval", "reset_default_registry",
    "sanitize_env_vars", "split_bind_spec", "target_matches",
    "validate_sandbox_security",
]
