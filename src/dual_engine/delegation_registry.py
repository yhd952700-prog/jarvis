"""Python calling contract for the dual-engine delegation registry core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Delegation admission judgement (missing parent/child
  attribution, parent/child Space mismatch even when the
  declared Space is empty, declared-Space mismatch checked
  parent before child, Space derivation declared -> parent
  -> child -> unbound bucket, cycle, depth cap, spawn
  pause last) lives ONLY in the TypeScript core
  ``sidecar/src/delegation-registry.ts``, registry model
  after Hermes Agent (MIT, commit
  f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785,
  agent/subagents/registry.py +
  agent/delegation_registry.py; covered by the repository
  root LICENSE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of
  those rules -- the former Python judgement in
  ``src/ai/delegation_registry.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (active/recent tables, the lock, the chain
  contextvar, ids, goal/task text, timestamps and
  error-message rendering stay Python single truth; only
  typed facts -- presence booleans, Space equality
  booleans, cycle booleans, chain length, depth cap and
  the spawn-paused flag -- cross IPC, never an agent id, a
  Space id, the goal, the task id or a credential).
- If no transport is available the caller must fail closed:
  register raises DelegationRejected and no Python fallback
  decision path runs when the core is down -- no delegation
  is admitted on a fabricated verdict.

Space: admission judgement is process-global judgement over
already-read facts with no Space of its own, so calls travel
under the ``global_legacy`` envelope bucket. The signed
envelope and params space must match, and the TS core refuses
a payload ``space_id`` / ``delegation_registry_space_id``
that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``delegation.registry``; the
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

from src.common.delegate_value import (
    delegate_envelope_space,
    delegate_error_parts,
    delegate_method_or_none,
    delegate_params_or_none,
    delegate_refusal_reason,
)
from src.common.failure_value import failure_space_or_none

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

METHODS = frozenset({"register"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "delegation-registry.ts"
)


class DelegationRegistryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DelegationRegistryRefusalError(DelegationRegistryContractError):
    """The TS delegation registry core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = delegate_refusal_reason(reason)
        super().__init__(
            delegate_error_parts({"message": message})["message"]
            if isinstance(message, str) and message.strip()
            else self.reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return delegate_envelope_space(space_id)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = delegate_method_or_none(method, METHODS)
    if judged_method is None:
        raise DelegationRegistryContractError(
            "unknown delegation registry method")
    judged_params = delegate_params_or_none(params)
    if judged_params is None:
        raise DelegationRegistryContractError(
            "delegation registry params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(failure_space_or_none(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise DelegationRegistryContractError(
            "delegation registry core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = delegate_error_parts(response.get("error"))
    if parts["name"] == "DelegationRegistryCoreError" and parts["reason"]:
        raise DelegationRegistryRefusalError(
            parts["reason"], parts["message"])
    raise DelegationRegistryContractError(
        f"{parts['name']}: {parts['message']}")


class DelegationRegistryClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "delegation registry sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "delegation registry sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``delegation.registry`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "delegation registry op has no IPC envelope without a Space"
            )
        space_id = failure_space_or_none(request.get("space_id"))
        if not space_id:
            raise SidecarUnavailableError(
                "delegation registry op has no IPC envelope without a Space"
            )
        judged_method = delegate_method_or_none(
            request.get("method"), METHODS)
        judged_params = delegate_params_or_none(request.get("params"))
        if judged_method is None or judged_params is None:
            raise SidecarUnavailableError(
                "delegation registry op is malformed")
        try:
            outcome = sidecar.call(
                "delegation.registry",
                {
                    "space_id": space_id,
                    "op": judged_method,
                    "payload": judged_params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw_message = getattr(exc, "message", exc)
            message = raw_message if isinstance(raw_message, str) \
                else type(exc).__name__
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "DelegationRegistryCoreError":
                return {"ok": False, "error": {
                    "name": "DelegationRegistryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "delegation registry sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "delegation registry sidecar returned a malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DelegationRegistryClient | None = None


def default_client() -> DelegationRegistryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DelegationRegistryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_DELEGATION_REGISTRY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DelegationRegistryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DelegationRegistryClient(node_oneshot_transport(default_ts_core_path()))
