"""Python calling contract for the dual-engine verification checklist core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Delivery-verification checklist judgement (seven items derived
  from landed evidence, manual check only filling pending and
  never overriding passed/failed evidence, summary counts, check
  action) lives ONLY in the TypeScript core
  ``sidecar/src/verification-checklist.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; covered by the repository
  root LICENSE, no enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/gateway/verification.py`` was
  deleted when this contract landed; that module is now the
  adapter over this client (workflow/audit stores, chain
  verification execution, item labels/sources, evidence text,
  actor/comment rendering and timestamps stay Python single
  truth; only typed facts -- status enum strings, timestamp
  facts, event action strings, counts and indices -- cross IPC,
  never a run id, a step name, evidence text, the checking
  actor, a comment, user text or a credential).
- If no transport is available the caller must fail closed: the
  call raises and no Python fallback decision path runs when the
  core is down -- no checklist verdict is fabricated.

Space: checklist judgement is process-global judgement over
already-read facts with no Space of its own, so calls travel
under the ``global_legacy`` envelope bucket. The signed
envelope and params space must match, and the TS core refuses
a payload ``space_id`` / ``verification_checklist_space_id``
that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``verification.checklist``; the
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

METHODS = frozenset({"checklist"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "verification-checklist.ts"
)


class VerificationChecklistContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class VerificationChecklistRefusalError(VerificationChecklistContractError):
    """The TS verification checklist core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise VerificationChecklistContractError(
            f"unknown verification checklist method: {method}")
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
    message = str(error.get("message") or "verification checklist core refused")
    reason = error.get("reason")
    if name == "VerificationChecklistCoreError" and isinstance(reason, str) and reason:
        raise VerificationChecklistRefusalError(reason, message)
    raise VerificationChecklistContractError(f"{name}: {message}")


class VerificationChecklistClient:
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
                f"verification checklist sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``verification.checklist`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "verification checklist op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "verification.checklist",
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
            if match and match.group(1) == "VerificationChecklistCoreError":
                return {"ok": False, "error": {
                    "name": "VerificationChecklistCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"verification checklist sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: VerificationChecklistClient | None = None


def default_client() -> VerificationChecklistClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = VerificationChecklistClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_VERIFICATION_CHECKLIST_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> VerificationChecklistClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return VerificationChecklistClient(node_oneshot_transport(default_ts_core_path()))
