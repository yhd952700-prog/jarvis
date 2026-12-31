"""Python calling contract for the dual-engine support ticket core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Support ticket judgement (create validation with field caps
  and default category, list status validation/filter/order,
  and the open/in_progress/closed transition table) lives
  ONLY in the TypeScript core ``sidecar/src/support-ticket.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/support/tickets.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (the JSON store, ticket ids, timestamps and history
  assembly stay Python single truth; only subject/category
  empty booleans, status enum values and created_at
  string-sort ranks cross IPC, never a subject, body,
  category or reporter text, never a ticket id, never a file
  path, never a credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no ticket verdict is fabricated.

Space: the ticket store is global (owner-gated at the HTTP
face) with no Space of its own, so calls travel under the
existing ``global_legacy`` bucket, mirroring the other
judgement cores. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id`` /
``support_ticket_space_id`` that disagrees. The bucket grants
nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``support.ticket``; the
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

from src.common.ticket_value import (
    judged_ticket_method,
    judged_ticket_params,
    judged_ticket_space,
    ticket_error_parts,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"create", "check_status", "list", "transition"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "support-ticket.ts"
)


class SupportTicketContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SupportTicketRefusalError(SupportTicketContractError):
    """The TS support ticket core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    ticket-check: a container space stringified (secret fields
    included) into the envelope and a huge space rode; garbage
    now reads the global bucket."""
    return judged_ticket_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    ticket-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_ticket_method(method, METHODS)
    if judged_method is None:
        raise SupportTicketContractError(
            "unknown support ticket method")
    judged_space = judged_ticket_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_ticket_params(params)
    if judged_params is None:
        raise SupportTicketContractError(
            "support ticket params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise SupportTicketContractError(
            "support ticket core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = ticket_error_parts(response.get("error"))
    if parts["name"] == "SupportTicketCoreError" and parts["reason"]:
        raise SupportTicketRefusalError(parts["reason"], parts["message"])
    raise SupportTicketContractError(
        f"{parts['name']}: {parts['message']}")


class SupportTicketClient:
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
                "support ticket sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``support.ticket`` with op = ticket method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # ticket-check: garbage envelope fields rode IPC
        # construction (secret included), a non-mapping
        # outcome crashed, sidecar exceptions echoed raw.
        # Garbage raises before the call (zero sidecar touch);
        # exceptions keep only the type name, typed TS refusal
        # maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "support ticket op has no IPC envelope without a Space"
            )
        space_id = judged_ticket_space(request.get("space_id"))
        method = judged_ticket_method(request.get("method"), METHODS)
        params = judged_ticket_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "support ticket op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "support.ticket",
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
            if match and match.group(1) == "SupportTicketCoreError":
                return {"ok": False, "error": {
                    "name": "SupportTicketCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "support ticket sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "support ticket sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SupportTicketClient | None = None


def default_client() -> SupportTicketClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    ticket call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SupportTicketClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SUPPORT_TICKET_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SupportTicketClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SupportTicketClient(node_oneshot_transport(default_ts_core_path()))
