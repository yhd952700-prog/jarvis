"""Python calling contract for the dual-engine member policy core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Space member-management authorization judgement (who may add a
  member, change a role, remove a member, or delete the company)
  lives ONLY in the TypeScript core
  ``sidecar/src/member-policy.ts``, form ported from Rakazo
  (Apache-2.0, commit 1cf4ae3349e602973d8212eb30edb941a26698b3,
  packages/core/src/account/organizations.ts
  canManageOrganizationMembers / canDeleteOrganization) with the
  JARVIS P1 two-surface rules carried over. This module
  deliberately does NOT reimplement any of those rules — the
  former Python judgement in
  ``src/company_space/member_policy.py`` was deleted when this
  contract landed; that module is now the adapter/shapes over
  this client.
- Python owns membership persistence and target-existence
  visibility; it passes a role snapshot in and enforces the
  verdict. A policy refusal is a verdict, not an error.
- If no transport is available the caller must fail closed: the
  adapter raises a 503 ``MemberPolicyError`` — never a fabricated
  allow and no Python fallback decision path when the core is
  down.

Space: every call carries the real Space being managed; there is
no ``global_legacy`` bucket for member authorization (unlike
budget/account-email) — an unbound call is refused before IPC.
The signed envelope and params space must match, and the TS core
refuses a payload space that disagrees with the envelope.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``member.policy``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget/account-email cores).
``node_oneshot_transport`` remains an explicit test transport
only.
"""

from __future__ import annotations

import os
import re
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
        "validate_member_grant",
        "validate_member_removal",
        "validate_company_delete",
    }
)

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "member-policy.ts"
)


class MemberPolicyContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MemberPolicyRefusalError(MemberPolicyContractError):
    """The TS member policy core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise MemberPolicyContractError(
            f"unknown member policy method: {method}")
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
    message = str(error.get("message") or "member policy core refused")
    reason = error.get("reason")
    if name == "MemberPolicyCoreError" and isinstance(reason, str) and reason:
        raise MemberPolicyRefusalError(reason, message)
    raise MemberPolicyContractError(f"{name}: {message}")


class MemberPolicyClient:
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
                f"member policy sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``member.policy`` with op = member policy method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "member policy op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "member.policy",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "MemberPolicyCoreError":
                return {"ok": False, "error": {
                    "name": "MemberPolicyCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"member policy sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MemberPolicyClient | None = None


def default_client() -> MemberPolicyClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email cores; no second
    supervisor, no one-shot default). Node missing / sidecar down
    raises and the caller fails closed — never a fabricated
    allow."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MemberPolicyClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_MEMBER_POLICY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MemberPolicyClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MemberPolicyClient(node_oneshot_transport(default_ts_core_path()))
