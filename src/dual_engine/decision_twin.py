"""Python calling contract for the dual-engine decision twin core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Decision-twin entry judgement (add gate order: explicit
  consent exactly True first, then the known-kind set, then
  non-empty stripped entry, then the 500-character cap;
  delete by id match with the clear-key verdict only when
  the last row goes; clear count; summary three-kind
  counts with unknown kinds in the total only and an
  unhashable stored kind refusing) lives ONLY in the
  TypeScript core ``sidecar/src/decision-twin.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in ``src/ai/decision_twin.py``
  was deleted when this contract landed; that module is
  now the adapter over this client (memory-kernel ledger
  rows stay Python single truth; only typed facts -- a
  consent-is-true boolean, a kind enum fact, the stripped
  entry length, per-row kind enum facts and per-row
  id-match booleans -- cross IPC, never entry text, an
  entry id or relationship content; verdicts return
  reasons / kept row indices mapped back locally).
- If no transport is available the caller must fail
  closed: add/delete/clear/summary raise and record,
  delete and fabricate nothing; no Python fallback
  decision path runs when the core is down.

Space: calls travel under the real Space envelope when
bound, else the ``global_legacy`` bucket (unbound legacy
calls). The signed envelope and params space must match,
and the TS core refuses a payload ``space_id`` /
``decision_twin_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``decision.twin``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from enum import Enum
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)


def kind_fact(value: Any) -> dict[str, Any]:
    """Encode a kind value as a typed enum fact.

    Structural encoding only (no judgement): a string, or
    an Enum whose value is a string, crosses as the enum
    value text; a list/dict crosses as ``unhashable``
    (the deleted Python summary judgement raised TypeError
    on dict membership for those); anything else is
    ``other`` and never equals a known kind. Content of
    non-string values never crosses IPC.
    """
    if isinstance(value, Enum):
        value = value.value
    if isinstance(value, str):
        return {"kind": "text", "text": value}
    if isinstance(value, (list, dict)):
        return {"kind": "unhashable"}
    return {"kind": "other"}


#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"add", "delete", "clear", "summary"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "decision-twin.ts"
)


class DecisionTwinContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DecisionTwinRefusalError(DecisionTwinContractError):
    """The TS decision twin core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Identity judgement (twin-check): a non-string space never
    repr-ifies into an envelope identity; garbage fails closed.
    """
    if space_id is None:
        return GLOBAL_SPACE
    if not isinstance(space_id, str):
        raise DecisionTwinContractError("space_id shape is invalid")
    space = space_id.strip()
    if not space:
        return GLOBAL_SPACE
    if len(space) > 128 or any(
            ch.isspace() or not ch.isprintable() for ch in space):
        raise DecisionTwinContractError("space_id shape is invalid")
    return space


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if not isinstance(method, str) or method not in METHODS:
        raise DecisionTwinContractError(
            "unknown decision twin method")
    if params is not None and not isinstance(params, Mapping):
        raise DecisionTwinContractError(
            "decision twin params must be an object")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise DecisionTwinContractError(
            "decision twin response shape is invalid")
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error")
    if not isinstance(error, Mapping):
        raise DecisionTwinContractError(
            "decision twin error shape is invalid")
    name = error.get("name")
    message = error.get("message")
    if not isinstance(name, str) or not name \
            or not isinstance(message, str) or not message:
        raise DecisionTwinContractError(
            "decision twin error shape is invalid")
    reason = error.get("reason")
    if name == "DecisionTwinCoreError" and isinstance(reason, str) and reason:
        raise DecisionTwinRefusalError(reason, message)
    raise DecisionTwinContractError(f"{name}: {message}")


class DecisionTwinClient:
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
                f"decision twin sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``decision.twin`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "decision twin op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "decision.twin",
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
            if match and match.group(1) == "DecisionTwinCoreError":
                return {"ok": False, "error": {
                    "name": "DecisionTwinCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"decision twin sidecar unavailable: {message}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "decision twin sidecar outcome shape is invalid")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DecisionTwinClient | None = None


def default_client() -> DecisionTwinClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DecisionTwinClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_DECISION_TWIN_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DecisionTwinClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DecisionTwinClient(node_oneshot_transport(default_ts_core_path()))
