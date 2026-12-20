"""Python calling contract for the dual-engine natural schedule core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Natural-language schedule judgement (Chinese/English routine
  time phrases -> 5-field cron + description, refusal hints)
  lives ONLY in the TypeScript core
  ``sidecar/src/natural-schedule.ts``, schedule judgement form
  after Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  packages/core/src/routines/schedule.ts; packages/core
  package.json license=Apache-2.0, root LICENSE/NOTICE, no
  enterprise/ee/AGPL/BSL/SSPL paths). Preset -> cron
  construction reuses ``cronFromPreset`` from
  ``sidecar/src/routines-schedule.ts`` inside the TS core, so
  cron construction keeps one authority. This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/tasks/natural_schedule.py``
  (including the ``_fields_cron`` bypass that constructed cron
  for weekend/monthly/weekday-list/hourly-minute shapes
  outside the TS core) was deleted when this contract landed;
  that module is now the adapter over this client.
- If no transport is available the caller must fail closed:
  the adapter raises and ``src.tasks.natural_schedule`` maps
  it to a 503 ``NaturalScheduleUnavailable`` -- never a
  fabricated cron and no Python fallback decision path when
  the core is down. An unrecognised phrase keeps the historic
  ``ValueError`` refusal semantics (gateway 422).

Space: routine create passes its validated ``space_id``,
update passes the routine's current ``space_id``; an
explicitly unbound call (staged creation draft, service
call) uses the existing ``global_legacy`` bucket as its
envelope, mirroring routines. The signed envelope and params
space must match, and the TS core refuses a payload
``space_id`` / ``routine_space_id`` that disagrees. The
bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``routines.natural``; the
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
    "parse_natural_schedule",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "natural-schedule.ts"
)


class NaturalScheduleContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class NaturalScheduleRefusalError(NaturalScheduleContractError):
    """The TS natural schedule core refused; ``reason`` is machine-readable."""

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
        raise NaturalScheduleContractError(
            f"unknown natural schedule method: {method}")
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
    message = str(error.get("message") or "natural schedule core refused")
    reason = error.get("reason")
    if name == "NaturalScheduleError" and isinstance(reason, str) and reason:
        raise NaturalScheduleRefusalError(reason, message)
    raise NaturalScheduleContractError(f"{name}: {message}")


class NaturalScheduleClient:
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
                f"natural schedule sidecar unavailable: {exc}") from exc
        return unwrap_response(response)

    def parse(self, space_id: str, text: str) -> dict[str, str]:
        result = self.call(
            "parse_natural_schedule", space_id, {"text": text})
        return {
            "cron": str(result["cron"]),
            "description": str(result["description"]),
        }


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``routines.natural`` with op = natural schedule method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "natural schedule op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "routines.natural",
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
            if match and match.group(1) == "NaturalScheduleError":
                return {"ok": False, "error": {
                    "name": "NaturalScheduleError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"natural schedule sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: NaturalScheduleClient | None = None


def default_client() -> NaturalScheduleClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy/
    message-pages/skill-draft/workflow-definition cores; no second
    supervisor, no one-shot default). Node missing / sidecar down
    raises and the caller refuses the schedule — never a
    fabricated cron."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = NaturalScheduleClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_NATURAL_SCHEDULE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> NaturalScheduleClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return NaturalScheduleClient(node_oneshot_transport(default_ts_core_path()))
