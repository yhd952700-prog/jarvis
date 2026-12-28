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
from pathlib import Path
from types import MappingProxyType
from typing import Any

from src.common.decision_value import (
    decision_error_parts,
    decision_kind_fact,
    judged_decision_method,
    judged_decision_params,
    judged_decision_space,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)


def kind_fact(value: Any) -> dict[str, Any]:
    """Encode a kind value as a typed enum fact.

    Exact bounded text crosses (decision_value); evil/huge
    text never crosses IPC, a list/dict crosses as
    ``unhashable``, anything else is ``other``.
    """
    return decision_kind_fact(value)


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

    Identity judgement: a non-string/evil/huge space never
    repr-ifies into an envelope identity; garbage fails closed.
    """
    judged = judged_decision_space(space_id)
    if judged is None:
        raise DecisionTwinContractError("space_id shape is invalid")
    return judged


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    decision-check 2026-12-27: secret params rode, evil params
    hooks ran, huge space accepted. All judged.
    """
    judged_method = judged_decision_method(method, METHODS)
    if judged_method is None:
        raise DecisionTwinContractError(
            "unknown decision twin method")
    judged_space = judged_decision_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_decision_params(params)
    if judged_params is None:
        raise DecisionTwinContractError(
            "decision twin params must be an object")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Plain dict only: an evil Mapping subclass never runs hooks.
    if type(response) not in (dict, MappingProxyType):
        raise DecisionTwinContractError(
            "decision twin response shape is invalid")
    if response.get("ok") is True:
        return response.get("result")
    parts = decision_error_parts(response.get("error"))
    if parts["name"] == "DecisionTwinCoreError" and parts["reason"]:
        raise DecisionTwinRefusalError(
            parts["reason"], parts["message"])
    raise DecisionTwinContractError(
        f"{parts['name']}: {parts['message']}")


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
                "decision twin sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``decision.twin`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # decision-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first.
        if type(request) not in (dict, MappingProxyType):
            raise SidecarUnavailableError(
                "decision twin op has no IPC envelope without a Space")
        space_id = judged_decision_space(request.get("space_id"))
        method = judged_decision_method(request.get("method"), METHODS)
        params = judged_decision_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "decision twin op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "decision.twin",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            # twin-check-c: an evil message property/str hook ran
            # and echoed secret; refusal text rode unbounded.
            # Exact bounded text only, message never echoes.
            try:
                raw = getattr(exc, "message", None)
            except Exception:
                raw = None
            message = raw[:256] if type(raw) is str else ""
            match = re.match(
                r"^(\w+)(?:\[([a-z_]{1,64})\])?: ", message)
            if match and match.group(1) == "DecisionTwinCoreError":
                return {"ok": False, "error": {
                    "name": "DecisionTwinCoreError",
                    "reason": match.group(2),
                    "message": "decision twin core refused"}}
            raise SidecarUnavailableError(
                "decision twin sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) not in (dict, MappingProxyType) \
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
