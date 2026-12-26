"""Sandbox validation adapter: contract only, no decision logic.

The single sandbox-validation authority is the TypeScript security
core in ``sidecar/src/security/`` (OpenClaw validate-sandbox-security
/ mount-plan / network-mode / sanitize-env-vars / bind-spec ports,
MIT @66c4daa), reached through ``src.dual_engine.security``. This
module used to hold a Python reimplementation of those rules; it was
deleted when the TS core landed, because two implementations of the
same security predicate are exactly the dual-authority / patch
overlap the dual-engine ruling forbids. What remains is the stable
Python surface plugins/sandbox and Computer callers already use,
translated to/from the TS verdict. If the sidecar core is
unavailable this fails closed (``sidecar_unavailable``); there is no
Python fallback decision path.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from src.dual_engine.computer import (
    MissingSpaceError,
    SidecarUnavailableError,
    require_space_id,
)
from src.dual_engine.security import (
    SecurityClient,
    SecurityRefusalError,
    default_client,
)

# Space binding (dual-engine third batch, 2026-12-19): every entry
# point requires the caller's real space_id. The former fabricated
# "sandbox-local" routing label is deleted -- a validation verdict
# must be attributable to a real Space, and a missing/blank space_id
# fails closed (``missing_space_id``) before anything is sent to the
# TS core. ``require_space_id`` in src.dual_engine.computer is the
# single space_id shape authority; this adapter does not re-decide it.


class SandboxPolicyError(ValueError):
    """Validation denial with a machine-readable ``reason``."""

    def __init__(self, reason: str, message: str = ""):
        self.reason = reason
        super().__init__(message or reason)


@dataclass(frozen=True)
class BindMount:
    host_path: str
    container_path: str
    read_only: bool = True

    def to_spec(self) -> str:
        return (f"{self.host_path}:{self.container_path}"
                + (":ro" if self.read_only else ":rw"))


@dataclass
class EnvSanitization:
    allowed: Dict[str, str] = field(default_factory=dict)
    blocked: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def _call(method: str, params: Mapping[str, object],
          *, space_id: Optional[str] = None,
          client: Optional[SecurityClient] = None):
    try:
        bound_space = require_space_id(space_id)
    except MissingSpaceError as exc:
        raise SandboxPolicyError("missing_space_id", str(exc)) from exc
    try:
        return (client or default_client()).call(
            method, bound_space, dict(params))
    except SecurityRefusalError as exc:
        raise SandboxPolicyError(exc.reason, str(exc)) from exc
    except SidecarUnavailableError as exc:
        raise SandboxPolicyError("sidecar_unavailable", str(exc)) from exc


def split_bind_spec(spec: str, *, space_id: str,
                    allow_windows_container_path: bool = False
                    ) -> Optional[Tuple[str, str, str]]:
    """OpenClaw splitSandboxBindSpec, decided by the TS core."""
    result = _call("split_bind_spec", {
        "spec": str(spec or ""),
        "allow_windows_container_path": allow_windows_container_path,
    }, space_id=space_id)
    parsed = result.get("parsed")
    return tuple(parsed) if parsed else None


def blocked_bind_reason(bind: str, *, space_id: str,
                        home_dir: Optional[str] = None
                        ) -> Optional[str]:
    """None when the bind source is safe, else ``kind:path``."""
    result = _call("blocked_bind_reason",
                   {"bind": str(bind or ""), "home_dir": home_dir},
                   space_id=space_id)
    return result.get("reason")


def _mounts(rows: Sequence[Mapping[str, object]]) -> List[BindMount]:
    mounts = []
    for row in rows or []:
        if not isinstance(row, Mapping):
            continue
        host, container = row.get("host_path"), row.get("container_path")
        if not isinstance(host, str) or not isinstance(container, str):
            continue
        # Only a real False makes a mount writable; a stored "false"
        # string must never flip a mount to rw (policy-check).
        mounts.append(BindMount(
            host_path=host, container_path=container,
            read_only=row.get("read_only") is not False))
    return mounts


def plan_mounts(binds: Sequence[str], *,
                allowed_roots: Sequence[str] = (),
                home_dir: Optional[str] = None,
                space_id: str) -> List[BindMount]:
    """Prepare + validate a mount plan in the TS core."""
    from src.common.policy_value import str_entries

    result = _call("mount_plan", {
        # A bare string is one bind/root, never its characters.
        "binds": str_entries(binds),
        "allowed_roots": str_entries(allowed_roots),
        "home_dir": home_dir,
    }, space_id=space_id)
    return _mounts(result.get("mounts") or [])


def sanitize_env_vars(env: Mapping[str, Optional[str]], *,
                      space_id: str,
                      strict: bool = False) -> EnvSanitization:
    """Secret-shaped env names never enter a sandbox (TS core)."""
    result = _call("sanitize_env", {
        "env": {str(k): (None if v is None else str(v))
                for k, v in dict(env or {}).items()},
        "strict": strict,
    }, space_id=space_id)
    return EnvSanitization(
        allowed=dict(result.get("allowed") or {}),
        blocked=list(result.get("blocked") or []),
        warnings=list(result.get("warnings") or []),
    )


def validate_sandbox_security(config: Mapping[str, object], *,
                              allowed_roots: Sequence[str] = (),
                              home_dir: Optional[str] = None,
                              space_id: str
                              ) -> Dict[str, object]:
    """Validate a sandbox config dict before any backend runs it.

    Recognised keys: binds, env, network_mode, privileged, cap_add,
    devices, seccomp_profile, apparmor_profile, backend. Returns
    {mounts: [BindMount], env: {...}, blocked_env: [...]}.
    Raises SandboxPolicyError on the first hard violation, or
    ``sidecar_unavailable`` when the TS core cannot be reached.
    """
    from src.common.policy_value import str_entries

    cfg = dict(config or {})
    cfg["allowed_roots"] = str_entries(allowed_roots)
    if home_dir is not None:
        cfg["home_dir"] = home_dir
    result = _call("sandbox_validate", cfg, space_id=space_id)
    return {
        "mounts": _mounts(result.get("mounts") or []),
        "env": dict(result.get("env") or {}),
        "blocked_env": list(result.get("blocked_env") or []),
        "env_warnings": list(result.get("env_warnings") or []),
    }


__all__ = [
    "BindMount", "EnvSanitization",
    "SandboxPolicyError", "blocked_bind_reason", "plan_mounts",
    "sanitize_env_vars", "split_bind_spec", "validate_sandbox_security",
]
