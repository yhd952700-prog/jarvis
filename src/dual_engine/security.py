"""Python calling contract for the dual-engine security core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Decisions (sandbox bind/network/seccomp/apparmor validation, mount
  planning, tool allow/deny with glob/group expansion) live ONLY in
  the TypeScript core ``sidecar/src/security/``, ported from OpenClaw
  (MIT, commit 66c4daa). This module deliberately does NOT
  reimplement any of those rules — a second Python copy would be
  exactly the patch-overlap / dual-truth the ruling forbids. The
  former Python implementations (src/computer/sandbox_policy.py
  decision logic, gate.py tool-policy scatter) were deleted when
  this contract landed.
- Python owns persistence, approval and Space membership; it passes
  a config in and stores/acts on the returned verdict.
- If no transport is available the caller must fail closed; there
  is no Python fallback decision path here.

Transport is injected: the persistent sidecar host supplies IPC
methods ``security.sandbox_validate`` / ``security.tool_policy``
with the same envelope. ``node_oneshot_transport`` (shared with
computer.py) is the real, runnable transport for before/without
that host — it spawns Node 24 on the erasable-syntax TS file
directly (no build step, no mock): request
``{method, space_id, params}``, response ``{ok: true, result}`` or
``{ok: false, error: {name, message, reason, kind}}``.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)

METHODS = frozenset(
    {
        "sandbox_validate",
        "mount_plan",
        "blocked_bind_reason",
        "split_bind_spec",
        "sanitize_env",
        "tool_policy_decide",
        "tool_policy_resolve",
    }
)

SECURITY_CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar" / "src" / "security" / "security-dispatch.ts"
)


class SecurityContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SecurityRefusalError(SecurityContractError):
    """The TS security core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str, kind: str | None = None):
        self.reason = reason
        self.kind = kind
        super().__init__(message or reason)


def build_request(
    method: str, space_id: str, params: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise SecurityContractError(f"unknown security method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or "security core refused")
    reason = error.get("reason")
    if name == "SandboxSecurityError" and isinstance(reason, str) and reason:
        kind = error.get("kind")
        raise SecurityRefusalError(
            reason, message, kind if isinstance(kind, str) else None)
    raise SecurityContractError(f"{name}: {message}")


class SecurityClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"security sidecar unavailable: {exc}") from exc
        return unwrap_response(response)

    def sandbox_validate(
        self, space_id: str, config: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self.call("sandbox_validate", space_id, dict(config))

    def tool_policy_decide(
        self, space_id: str, tool: str, **policy: Any
    ) -> dict[str, Any]:
        return self.call(
            "tool_policy_decide", space_id, {"tool": tool, **policy})


_SANDBOX_OPS = frozenset(
    {"sandbox_validate", "mount_plan", "blocked_bind_reason",
     "split_bind_spec", "sanitize_env"})


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope."""
    import re

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        method = str(request["method"])
        space_id = str(request.get("space_id") or "")
        ipc = ("security.sandbox_validate" if method in _SANDBOX_OPS
               else "security.tool_policy")
        try:
            outcome = sidecar.call(
                ipc,
                {"space_id": space_id, "op": method,
                 "payload": dict(request.get("params") or {})},
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "SandboxSecurityError":
                return {"ok": False, "error": {
                    "name": "SandboxSecurityError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"security sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SecurityClient | None = None


def default_client() -> SecurityClient:
    """Default client on the one supervised sidecar (shared with the
    computer lease core; no second supervisor, no one-shot default)."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SecurityClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client
