"""Python calling contract for the dual-engine deletion proof core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Deletion-receipt judgement (residual tiering -- unknown
  when the residual map is absent or any category is
  unmeasured, present when any measured category is
  positive, zero otherwise, irrecoverable claim only on
  residual zero; verification reason aggregation in fixed
  order -- schema, digest, Space binding, principal
  binding, audit event presence/lookup/digest/proof-id/
  hash; status aggregation -- proof filtering, per-tier
  counts, latest tier) lives ONLY in the TypeScript core
  ``sidecar/src/deletion-proof.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/reliability/deletion_proof.py`` was deleted when
  this contract landed; that module is now the adapter
  over this client (proof construction with ids/source/
  actor/principal/Space text/counts/retained notes,
  canonical-JSON digesting, the audit ledger write/
  lookup/query and return shaping stay Python single
  truth; only typed facts -- schema string, residual
  value facts, digest/binding/audit match booleans,
  audit action/tier enum strings -- cross IPC, never a
  proof id, digest, audit event id/hash, Space id,
  principal, actor/source text, count or retained note).
- If no transport is available the caller must fail
  closed: no proof is issued, verification reports
  not-ok, and status raises instead of fabricating zero
  counts; no Python fallback decision path runs when
  the core is down.

Space: deletion-proof judgement is process-global
judgement over already-read facts with no Space of its
own, so calls travel under the ``global_legacy``
envelope bucket. The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``deletion_proof_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``deletion.proof``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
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

METHODS = frozenset({"tier", "verify", "status"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "deletion-proof.ts"
)


class DeletionProofContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DeletionProofRefusalError(DeletionProofContractError):
    """The TS deletion proof core refused; ``reason`` is readable."""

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
        raise DeletionProofContractError(
            f"unknown deletion proof method: {method}")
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
    message = str(error.get("message") or "deletion proof core refused")
    reason = error.get("reason")
    if name == "DeletionProofCoreError" and isinstance(reason, str) and reason:
        raise DeletionProofRefusalError(reason, message)
    raise DeletionProofContractError(f"{name}: {message}")


class DeletionProofClient:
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
                f"deletion proof sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``deletion.proof`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "deletion proof op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "deletion.proof",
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
            if match and match.group(1) == "DeletionProofCoreError":
                return {"ok": False, "error": {
                    "name": "DeletionProofCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"deletion proof sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DeletionProofClient | None = None


def default_client() -> DeletionProofClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DeletionProofClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_DELETION_PROOF_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DeletionProofClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DeletionProofClient(node_oneshot_transport(default_ts_core_path()))
