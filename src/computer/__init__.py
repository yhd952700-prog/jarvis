"""JARVIS Computer: single authority for computer leases/lifecycle,
the per-Space local-desktop switch, sandbox validation, and the
unified desktop/automation guard, and the Terminal authority
(src.computer.terminal, Hermes port).

Dual engine (Hughes 2026-12-19): Python owns the persistent truth
(lease.py SQLite registry) and persistence/fence/TTL; the Node
sidecar (sidecar/, supervised by src.dual_engine.supervisor) owns
lifecycle/lease decisions (Rakazo core) and the approval face
(OpenMausBot computer-asks/permission-command/safety-floor).
Space/approval are guarded by both engines; sidecar down fails
closed with no Python duplicate transition logic.

Execution backends remain where they live (ai/desktop_control,
automation, plugins/sandbox); this package owns the registry and
the policy they must all check against.  Lease decisions live in the
TS core (sidecar/src/computer-lease.ts, Rakazo port); lease.py is
persistence only.  See lease.py, sandbox_policy.py (OpenClaw TS core
via src.dual_engine), guard.py (merged former dual guards).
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
from .sidecar_client import (
    ComputerSidecarClient,
    SidecarRefused,
    SidecarUnavailable,
    get_default_client,
    reset_default_client,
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
    "ComputerSidecarClient", "SidecarRefused", "SidecarUnavailable",
    "get_default_client", "reset_default_client",
    "ComputerState", "Guard", "LeaseError", "ParamConstraint",
    "SandboxPolicyError", "blocked_bind_reason", "check_page_state",
    "check_url", "damage_recovery", "get_default_registry",
    "is_abandoned_claim", "is_always_ask", "plan_mounts",
    "requires_approval", "reset_default_registry",
    "sanitize_env_vars", "split_bind_spec", "target_matches",
    "validate_sandbox_security",
]
