"""Python calling contract for the dual-engine workflow definition core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Workflow definition judgement (node/edge/condition/trigger
  normalisation, branch constraints, Kahn DAG cycle check,
  parallel-branch approval refusal) lives ONLY in the TypeScript
  core ``sidecar/src/workflow-definition.ts``, validator form after
  Paperclip (MIT, Copyright (c) 2025 Paperclip AI, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module deliberately does
  NOT reimplement any of those rules -- the former Python judgement
  in ``src/workflow/definition.py`` was deleted when this contract
  landed; that module is now the adapter over this client (shape
  constants, graph query helpers, runtime condition evaluation over
  live variables, builtin template shape).
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.workflow.definition`` maps it to
  ``DefinitionError`` 503 -- never a fabricated definition and no
  Python fallback decision path when the core is down.

Space: definition callers are principal-scoped and carry no real
``space_id``; an explicitly unbound call uses the existing
``global_legacy`` bucket as its envelope, mirroring skill-package.
A caller with a real Space passes it. The signed envelope and
params space must match, and the TS core refuses a payload /
definition / variables space that disagrees with the envelope.
The bucket grants nothing.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``workflow.definition``; the default
client is supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test transport only.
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

METHODS = frozenset({
    "normalise_definition",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "workflow-definition.ts"
)


class WorkflowDefinitionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class WorkflowDefinitionRefusalError(WorkflowDefinitionContractError):
    """The TS workflow definition core refused; ``reason`` is machine-readable."""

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
        raise WorkflowDefinitionContractError(
            f"unknown workflow definition method: {method}")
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
    message = str(error.get("message") or "workflow definition core refused")
    reason = error.get("reason")
    if name == "WorkflowDefinitionError" and isinstance(reason, str) and reason:
        raise WorkflowDefinitionRefusalError(reason, message)
    raise WorkflowDefinitionContractError(f"{name}: {message}")


class WorkflowDefinitionClient:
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
                f"workflow definition sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``workflow.definition`` with op = workflow definition method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "workflow definition op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "workflow.definition",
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
            if match and match.group(1) == "WorkflowDefinitionError":
                return {"ok": False, "error": {
                    "name": "WorkflowDefinitionError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"workflow definition sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: WorkflowDefinitionClient | None = None


def default_client() -> WorkflowDefinitionClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy/
    message-pages/skill-draft cores; no second supervisor, no
    one-shot default). Node missing / sidecar down raises and the
    caller refuses the definition — never a fabricated plan."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = WorkflowDefinitionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_WORKFLOW_DEFINITION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> WorkflowDefinitionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return WorkflowDefinitionClient(node_oneshot_transport(default_ts_core_path()))
