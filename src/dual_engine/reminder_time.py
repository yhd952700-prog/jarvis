"""Python calling contract for the dual-engine reminder time core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Reminder natural-language time judgement (Chinese reminder
  phrases -> absolute run instant + repeat rule + title, or the
  registered clarification question) lives ONLY in the TypeScript
  core ``sidecar/src/reminder-time.ts``, schedule judgement form
  after Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  packages/core/src/routines/schedule.ts; root package.json
  license=Apache-2.0, root LICENSE/NOTICE, no
  enterprise/ee/AGPL/BSL/SSPL paths). Wall-clock conversion reuses
  ``wallTime``/``instantOfWallTime`` from
  ``sidecar/src/routines-schedule.ts`` inside the TS core, so
  wall-clock judgement keeps one authority. This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/tasks/reminder_time.py`` was
  deleted when this contract landed; that module is now the
  adapter over this client (``local_timezone`` environment
  resolution stays there as shape/seam, the adapter passes an
  IANA zone name or a fixed offset, never a judgement).
- If no transport is available the caller must fail closed:
  the adapter raises and ``src.tasks.reminder_time`` maps it to
  a 503 ``ReminderTimeUnavailable`` -- never a fabricated run
  time and no Python fallback decision path when the core is
  down. An ambiguous phrase keeps the historic
  ``NeedsClarification`` refusal semantics (gateway 422).

Space: reminder create passes its validated ``space_id``,
update passes the reminder's current ``space_id``; an
explicitly unbound call (chat tool, teach flow, service call)
uses the existing ``global_legacy`` bucket as its envelope,
mirroring routines. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id`` /
``reminder_space_id`` that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``reminders.parse``; the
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

METHODS = frozenset({
    "parse_reminder",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "reminder-time.ts"
)


class ReminderTimeContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ReminderTimeRefusalError(ReminderTimeContractError):
    """The TS reminder time core refused; ``reason`` is machine-readable."""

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
        raise ReminderTimeContractError(
            f"unknown reminder time method: {method}")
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
    message = str(error.get("message") or "reminder time core refused")
    reason = error.get("reason")
    if name == "ReminderTimeError" and isinstance(reason, str) and reason:
        raise ReminderTimeRefusalError(reason, message)
    raise ReminderTimeContractError(f"{name}: {message}")


class ReminderTimeClient:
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
                f"reminder time sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``reminders.parse`` with op = reminder time method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "reminder time op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "reminders.parse",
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
            if match and match.group(1) == "ReminderTimeError":
                return {"ok": False, "error": {
                    "name": "ReminderTimeError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"reminder time sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ReminderTimeClient | None = None


def default_client() -> ReminderTimeClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy/
    message-pages/skill-draft/workflow-definition/natural-schedule
    cores; no second supervisor, no one-shot default). Node
    missing / sidecar down raises and the caller refuses the
    reminder — never a fabricated run time."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ReminderTimeClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_REMINDER_TIME_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ReminderTimeClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ReminderTimeClient(node_oneshot_transport(default_ts_core_path()))
