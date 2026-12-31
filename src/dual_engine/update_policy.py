"""Python calling contract for the dual-engine update policy core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Update policy judgement (off/notify/auto normalisation, the
  allow-unsigned truthy table and the three-phase auto-update
  decision) lives ONLY in the TypeScript core
  ``sidecar/src/update-policy.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/upgrade/autoupdate.py`` was deleted when this contract
  landed; that module is now the adapter over this client (the
  release manifest, signature verification, download and install
  stay Python single truth; only the operator policy value, the
  allow-unsigned value, the check status enum, a has-release
  boolean and a signature-verified boolean cross IPC, never a
  version string, never a manifest URL, never a signature, never
  a file path, never a credential).
- If no transport is available the caller must fail closed: the
  call raises and no Python fallback decision path runs when the
  core is down -- no policy verdict is fabricated.

Space: update policy callers are global judgements with no
Space of their own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement cores.
The signed envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``update_policy_space_id`` that disagrees. The bucket grants
nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``update.policy``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.policy_value import (
    mapping_or_empty,
    single_line_text,
    text_or_empty,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"normalize", "allow_unsigned", "decide"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "update-policy.ts"
)


class UpdatePolicyContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class UpdatePolicyRefusalError(UpdatePolicyContractError):
    """The TS update policy core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    # policy-check-c: a container space id must never repr into the
    # envelope bucket; non-string reads as the global bucket.
    return text_or_empty(space_id).strip() or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if not isinstance(method, str) or method not in METHODS:
        raise UpdatePolicyContractError(
            "unknown update policy method: "
            f"{single_line_text(method, 64) or type(method).__name__}")
    if params is not None and not isinstance(params, Mapping):
        raise UpdatePolicyContractError(
            "update policy params must be a mapping")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # policy-check-c: garbage response/error shapes are a typed
    # contract refusal, never an AttributeError crash.
    response = mapping_or_empty(response)
    if response.get("ok") is True:
        return response.get("result")
    error = mapping_or_empty(response.get("error"))
    name = single_line_text(error.get("name"), 128) or "Error"
    message = (single_line_text(error.get("message"), 512)
               or "update policy core refused")
    reason = error.get("reason")
    if name == "UpdatePolicyCoreError" and isinstance(reason, str) and reason:
        raise UpdatePolicyRefusalError(reason, message)
    raise UpdatePolicyContractError(f"{name}: {message}")


class UpdatePolicyClient:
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
                f"update policy sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``update.policy`` with op = planning method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        request = mapping_or_empty(request)
        space_id = text_or_empty(request.get("space_id")).strip()
        if not space_id:
            raise SidecarUnavailableError(
                "update policy op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "update.policy",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(mapping_or_empty(
                        request.get("params"))),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "UpdatePolicyCoreError":
                return {"ok": False, "error": {
                    "name": "UpdatePolicyCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"update policy sidecar unavailable: {message}") from exc
        outcome = mapping_or_empty(outcome)
        if "outcome" not in outcome:
            raise SidecarUnavailableError(
                "update policy sidecar returned a malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: UpdatePolicyClient | None = None


def default_client() -> UpdatePolicyClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    validate call fails loudly -- never a fabricated policy verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = UpdatePolicyClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_UPDATE_POLICY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> UpdatePolicyClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return UpdatePolicyClient(node_oneshot_transport(default_ts_core_path()))
