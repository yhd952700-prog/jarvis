"""Python calling contract for the dual-engine model discovery core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Model-list discovery judgement (request-target path
  selection per provider; auth header-name selection;
  timeout clamp; failure reason/detail selection
  including the rejected-target class-B special
  detail; HTTP status classification; response shape
  and item parsing -- google methods filter and
  models/ prefix strip, ollama name|model, generic
  id; dedup preserving order; empty-list verdict)
  lives ONLY in the TypeScript core
  ``sidecar/src/model-discovery.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/ai/model_discovery.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (the base URL, the API key, the HTTP
  request, the target safety check, the provider-id
  normalisation core, the upstream-error classifier
  and the failure message texts stay Python single
  truth; only typed facts -- provider enum, base
  suffix match booleans, key presence, status code,
  classifier kind enum, item shape/presence/match
  booleans and dedup group indices -- cross IPC, never
  a base URL, a model name, a key or response text;
  verdicts return paths / reason codes / kept indices
  mapped back locally).
- If no transport is available the caller must fail
  closed: no request is sent and the manual-entry
  failure is returned; no Python fallback decision
  path runs when the core is down, and no model list
  is fabricated.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``model_discovery_space_id``
that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``model.discovery``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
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


def numeric_fact(value: Any) -> dict[str, Any]:
    """Encode a Python value as a typed numeric fact.

    Structural encoding only (no judgement): bool,
    finite int/float, nan/inf specials (a huge int
    that overflows float encodes as the matching
    infinity), and ``other`` for any non-numeric value
    whose content never crosses IPC.
    """
    if type(value) is bool:
        return {"kind": "bool", "value": value}
    if type(value) in (int, float):
        try:
            number = float(value)
        except OverflowError:
            return {"kind": "special",
                    "special": "overflow_inf" if value > 0
                    else "overflow_-inf"}
        if math.isnan(number):
            return {"kind": "special", "special": "nan"}
        if math.isinf(number):
            return {"kind": "special",
                    "special": "inf" if number > 0 else "-inf"}
        return {"kind": "number", "value": number}
    return {"kind": "other"}


def decode_numeric(fact: Any) -> float:
    """Decode a TS numeric verdict fact back to a float."""
    if type(fact) is dict and set(fact) == {"kind", "value"} \
            and fact["kind"] == "number" \
            and type(fact["value"]) in (int, float) \
            and math.isfinite(fact["value"]):
        return float(fact["value"])
    if type(fact) is dict and set(fact) == {"kind", "special"} \
            and fact["kind"] == "special":
        special = fact["special"]
        if special == "nan":
            return math.nan
        if special == "inf":
            return math.inf
        if special == "-inf":
            return -math.inf
    raise ModelDiscoveryContractError("malformed numeric verdict")


#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({
    "plan", "timeout", "event", "failure", "status",
    "parse_shape", "parse_items",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "model-discovery.ts"
)


class ModelDiscoveryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ModelDiscoveryRefusalError(ModelDiscoveryContractError):
    """The TS model discovery core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.model_value import judged_model_space

    return judged_model_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.model_value import (
        judged_model_method, judged_model_params)

    judged_method = judged_model_method(method, METHODS)
    if judged_method is None:
        raise ModelDiscoveryContractError(
            "unknown model discovery method")
    judged_params = judged_model_params(params if params is not None
                                        else {})
    if judged_params is None:
        raise ModelDiscoveryContractError(
            "model discovery params refused")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if type(response) is dict and response.get("ok") is True \
            and set(response) <= {"ok", "result"}:
        return response.get("result")
    error = response.get("error") if type(response) is dict else None
    if type(error) is dict \
            and error.get("name") == "ModelDiscoveryCoreError":
        reason = error.get("reason")
        if type(reason) is str and 0 < len(reason) <= 100 \
                and all(c.isalnum() or c in "_-" for c in reason):
            raise ModelDiscoveryRefusalError(
                reason, "model discovery core refused")
    raise ModelDiscoveryContractError("model discovery core refused")


class ModelDiscoveryClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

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
                "model discovery sidecar unavailable: "
                + type(exc).__name__) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``model.discovery`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        raw_space = request.get("space_id") \
            if type(request) is dict else None
        space_id = raw_space if type(raw_space) is str else ""
        if not space_id:
            raise SidecarUnavailableError(
                "model discovery op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "model.discovery",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": request.get("params")
                    if type(request.get("params")) is dict else {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw_message = getattr(exc, "message", None)
            message = raw_message if type(raw_message) is str else ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "ModelDiscoveryCoreError":
                return {"ok": False, "error": {
                    "name": "ModelDiscoveryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "model discovery sidecar unavailable: "
                + type(exc).__name__) from exc
        if type(outcome) is not dict or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "model discovery sidecar outcome refused")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ModelDiscoveryClient | None = None


def default_client() -> ModelDiscoveryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ModelDiscoveryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_MODEL_DISCOVERY_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ModelDiscoveryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ModelDiscoveryClient(
        node_oneshot_transport(default_ts_core_path()))
