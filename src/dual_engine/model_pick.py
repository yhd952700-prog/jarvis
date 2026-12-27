"""Python calling contract for the dual-engine model pick core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Auto-pick judgement (pinned grade normalising to hard;
  light turns picking the cheapest priced candidate or
  the first when none is priced; hard turns using the
  default/reference model; the reference fallback to the
  most expensive priced candidate; savings estimation
  with unknown prices never reported as zero; the empty
  pool verdict) lives ONLY in the TypeScript core
  ``sidecar/src/model-pick.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/ai/auto_pick.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (user text, difficulty grading over that text, token
  estimation, candidate discovery, the model config store
  and every model id/name stay Python single truth; only
  typed facts -- the difficulty enum, the estimated token
  count and per-candidate price conversion facts -- cross
  IPC, never user text, a model id/name, a path or a
  credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no pick verdict is fabricated.

Space: model pick is process-global catalogue judgement
with no Space of its own, so calls travel under the
``global_legacy`` envelope bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``model_pick_space_id`` that
disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``model.pick``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)
from src.common.model_value import (
    judged_model_method,
    judged_model_params,
    judged_model_space,
    model_error_parts,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"pick", "reference"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "model-pick.ts"
)


class ModelPickContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ModelPickRefusalError(ModelPickContractError):
    """The TS model pick core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket."""
    return judged_model_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    model-check-b: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_model_method(method, METHODS)
    if judged_method is None:
        raise ModelPickContractError("unknown model pick method")
    judged_space = judged_model_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_model_params(params)
    if judged_params is None:
        raise ModelPickContractError(
            "model pick params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ModelPickContractError(
            "model pick core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = model_error_parts(
        response.get("error"), "model pick core refused")
    if parts["name"] == "ModelPickCoreError" and parts["reason"]:
        raise ModelPickRefusalError(parts["reason"], parts["message"])
    raise ModelPickContractError(
        f"{parts['name']}: {parts['message']}")


class ModelPickClient:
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
                "model pick sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``model.pick`` with op = pick/reference method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # model-check-b: garbage envelope fields rode IPC
        # construction (secret included), a non-mapping
        # outcome crashed, sidecar exceptions echoed raw.
        # Garbage raises before the call (zero sidecar
        # touch); exceptions keep only the type name, typed
        # TS refusal maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "model pick op has no IPC envelope without a Space"
            )
        space_id = judged_model_space(request.get("space_id"))
        method = judged_model_method(request.get("method"), METHODS)
        params = judged_model_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "model pick op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "model.pick",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "ModelPickCoreError":
                return {"ok": False, "error": {
                    "name": "ModelPickCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "model pick sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "model pick sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ModelPickClient | None = None


def default_client() -> ModelPickClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ModelPickClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_MODEL_PICK_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ModelPickClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ModelPickClient(node_oneshot_transport(default_ts_core_path()))
