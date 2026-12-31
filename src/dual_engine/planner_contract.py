"""Python calling contract for the dual-engine planner contract core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Planner contract judgement (capability-existence layer,
  required-input layer, default input-requirements table,
  fail-open introspection verdict) lives ONLY in the TypeScript
  core ``sidecar/src/planner-contract.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/planner_contract.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (decomposition, registry introspection and the error surface
  stay Python single truth; only capability ids, required-input
  key names and input presence flags cross IPC, never a task
  name, a goal id, an input value, user content or a
  credential).
- If no transport is available the caller must fail closed: the
  adapter raises -- no passing verdict is fabricated and no
  Python fallback decision path runs when the core is down.

Space: planner callers are global judgements with no Space of
their own, so calls travel under the existing ``global_legacy``
bucket, mirroring the other judgement cores. The signed envelope
and params space must match, and the TS core refuses a payload
``space_id`` / ``planner_contract_space_id`` that disagrees. The
bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``planner.contract``; the default
client is supervisor-backed (the one supervised sidecar).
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

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"validate"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "planner-contract.ts"
)


class PlannerContractContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class PlannerContractRefusalError(PlannerContractContractError):
    """The TS planner contract core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit judged space, else global bucket.

    Container/overlong garbage reads the global bucket, never a
    str() repr (secrets included) into the IPC envelope."""
    from src.common.planner_value import judged_planner_space
    return judged_planner_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.planner_value import (
        judged_planner_method, judged_planner_params)
    judged_method = judged_planner_method(method, METHODS)
    if judged_method is None:
        raise PlannerContractContractError(
            "unknown planner contract method")
    judged_params = judged_planner_params(params)
    if judged_params is None:
        raise PlannerContractContractError(
            "planner contract params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.planner_value import planner_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = planner_error_parts(error, "planner contract core refused")
    if parts["name"] == "PlannerContractCoreError" and parts["reason"]:
        raise PlannerContractRefusalError(parts["reason"], parts["message"])
    raise PlannerContractContractError(
        f"{parts['name']}: {parts['message']}")


class PlannerContractClient:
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
                "planner contract sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``planner.contract`` with op = validate method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.planner_value import (
            judged_planner_method, judged_planner_params,
            judged_planner_space, planner_error_parts)
        space_id = judged_planner_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "planner contract op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "planner.contract",
                {
                    "space_id": space_id,
                    "op": judged_planner_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_planner_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "PlannerContractCoreError":
                parts = planner_error_parts({
                    "name": "PlannerContractCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "planner contract core refused")
                return {"ok": False, "error": parts}
            raise SidecarUnavailableError(
                "planner contract sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "planner contract sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: PlannerContractClient | None = None


def default_client() -> PlannerContractClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    validate call fails loudly -- never a fabricated passing verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = PlannerContractClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_PLANNER_CONTRACT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> PlannerContractClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return PlannerContractClient(node_oneshot_transport(default_ts_core_path()))
