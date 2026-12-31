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
only."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
)
from .contract import (
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    default_ts_core_path as _default_ts_core_path,
    make_default_client,
    oneshot_client as _oneshot_client,
    sidecar_core_path,
)

METHODS = frozenset(
    {
        "validate_member_grant",
        "validate_member_removal",
        "validate_company_delete",
    }
)

CORE_PATH = sidecar_core_path("member-policy.ts")


class MemberPolicyContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MemberPolicyRefusalError(MemberPolicyContractError, CoreRefusalError):
    """The TS member policy core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="member policy",
    ipc_method="member.policy",
    ts_error_name="MemberPolicyCoreError",
    methods=METHODS,
    contract_error=MemberPolicyContractError,
    refusal_error=MemberPolicyRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_MEMBER_POLICY_TS_CORE",
)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Shapes judged by member_value (member-check-d): garbage
    space/method/params refuse before IPC without echo, secret-
    named params drop; no global_legacy bucket for member
    authorization."""
    from src.common.member_value import (
        judged_member_method, judged_member_params, judged_member_space)
    judged_method = judged_member_method(method, METHODS)
    if judged_method is None:
        raise MemberPolicyContractError("unknown member policy method")
    space = judged_member_space(space_id)
    if space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_member_params(params)
    if judged_params is None:
        raise MemberPolicyContractError(
            "member policy params must be a mapping")
    return {"method": judged_method, "space_id": space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.member_value import member_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = member_error_parts(error)
    if parts["name"] == "MemberPolicyCoreError" and parts["reason"]:
        raise MemberPolicyRefusalError(parts["reason"], parts["message"])
    raise MemberPolicyContractError(f"{parts['name']}: {parts['message']}")


class MemberPolicyClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "member policy sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``member.policy``); judged shapes only (member-check-d):
    garbage space/method/params never reach the sidecar, secret-
    named params drop, exception text never echoes (typed refusal
    mapping kept), malformed outcome fails closed."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.member_value import (
            judged_member_method, judged_member_params,
            judged_member_space, member_error_parts)
        req = request if isinstance(request, Mapping) else {}
        space_id = judged_member_space(req.get("space_id"))
        if space_id is None:
            raise SidecarUnavailableError(
                "member policy op has no IPC envelope without a Space")
        method = judged_member_method(req.get("method"), METHODS)
        params = judged_member_params(req.get("params"))
        if method is None or params is None:
            raise SidecarUnavailableError(
                "member policy op has no IPC envelope for a garbage request")
        try:
            outcome = sidecar.call(
                "member.policy",
                {"space_id": space_id, "op": method, "payload": params},
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == "MemberPolicyCoreError":
                return {"ok": False, "error": member_error_parts({
                    "name": "MemberPolicyCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})}
            raise SidecarUnavailableError(
                "member policy sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "member policy sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MemberPolicyClient | None = None


def default_client() -> MemberPolicyClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, MemberPolicyClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> MemberPolicyClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, MemberPolicyClient)
