"""Python calling contract for the dual-engine budget policy core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Budget judgement (policy validation bounds, window bounds,
  status/threshold/unpriced evaluation, incident suggestion,
  recommended action, incident-resolution validation, USD->micro
  conversion) lives ONLY in the TypeScript core
  ``sidecar/src/budget-policy.ts``, ported from Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77). This module
  deliberately does NOT reimplement any of those rules — the former
  Python engine in ``src/integrations/paperclip/budget_policy.py``
  was deleted when this contract landed; that module is now a
  shape/adapter layer over this client.
- Python owns persistence, approval creation and Space membership;
  it passes a policy snapshot in and stores/acts on the verdict.
  Amounts cross the wire as decimal strings so 10**18-scale
  token/micro amounts never lose precision in JSON.
- If no transport is available the caller must fail closed; there
  is no Python fallback decision path here. A budget verdict is
  never fabricated (in particular never a silent "ok") when the
  core is down.

Space: a policy with an explicit ``space_id`` is judged under that
Space; an explicitly unbound policy (``space_id`` "") uses the
existing ``global_legacy`` bucket (src/ai/runtime_scope.py
GLOBAL_SPACE) as its envelope, mirroring routines. The signed
envelope and params space must match, and the TS core refuses a
policy space that disagrees with the envelope.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``budget.policy``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security cores). ``node_oneshot_transport`` remains an
explicit test transport only.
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

#: Envelope bucket for explicitly unbound policies; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset(
    {
        "validate_policy",
        "evaluate",
        "evaluate_usd",
        "window_bounds",
        "validate_incident_resolution",
        "usd_to_micro",
    }
)

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "budget-policy.ts"
)


class BudgetContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BudgetRefusalError(BudgetContractError):
    """The TS budget core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(policy_space_id: Any) -> str:
    """Envelope Space for a policy: explicit space, else global."""
    space = str(policy_space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise BudgetContractError(f"unknown budget policy method: {method}")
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
    message = str(error.get("message") or "budget policy core refused")
    reason = error.get("reason")
    if name == "BudgetPolicyError" and isinstance(reason, str) and reason:
        raise BudgetRefusalError(reason, message)
    raise BudgetContractError(f"{name}: {message}")


class BudgetClient:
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
                f"budget policy sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``budget.policy`` with op = budget method. A TS refusal is
    mapped back to the envelope; transport failure raises and the
    caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "budget policy op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "budget.policy",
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
            if match and match.group(1) == "BudgetPolicyError":
                return {"ok": False, "error": {
                    "name": "BudgetPolicyError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"budget policy sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: BudgetClient | None = None


def default_client() -> BudgetClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and budget
    judgement fails closed."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = BudgetClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (os.environ.get("JARVIS_DUAL_ENGINE_BUDGET_TS_CORE") or "").strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> BudgetClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return BudgetClient(node_oneshot_transport(default_ts_core_path()))
