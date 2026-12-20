"""Python calling contract for the dual-engine bot patrol core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Bot stall judgement (protected / terminal / ok / stalled with
  reason, progress-snapshot fingerprint) and restart-guardrail
  judgement (window cap, probation stricter cap, escalation window,
  exponential backoff) live ONLY in the TypeScript core
  ``sidecar/src/bot-patrol.ts``, heartbeat watchdog decision form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/db/src/schema/heartbeat_run_watchdog_decisions.ts,
  doc/TASK-WATCHDOG.md; packages/db and packages/shared
  package.json license=MIT, root LICENSE MIT, no upstream root
  NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/ai/bot_patrol.py`` was deleted
  when this contract landed; that module is now the adapter over
  this client (persisted patrol state, pumps, audit and
  notifications stay Python single truth).
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.ai.bot_patrol`` records a patrol error
  entry and restarts nothing -- never a fabricated verdict and no
  Python fallback decision path when the core is down.

Space: a pump bound to a Space passes its ``space_id`` as the
envelope; an explicitly unbound pump uses the existing
``global_legacy`` bucket, mirroring routines. The signed envelope
and params space must match, and the TS core refuses a payload
``space_id`` / ``bot_space_id`` that disagrees. The bucket grants
nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``bot.patrol``; the default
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

METHODS = frozenset({
    "assess_pump",
    "restart_guard",
    "goal_watch",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "bot-patrol.ts"
)


class BotPatrolContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BotPatrolRefusalError(BotPatrolContractError):
    """The TS bot patrol core refused; ``reason`` is machine-readable."""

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
        raise BotPatrolContractError(
            f"unknown bot patrol method: {method}")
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
    message = str(error.get("message") or "bot patrol core refused")
    reason = error.get("reason")
    if name == "BotPatrolError" and isinstance(reason, str) and reason:
        raise BotPatrolRefusalError(reason, message)
    raise BotPatrolContractError(f"{name}: {message}")


class BotPatrolClient:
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
                f"bot patrol sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``bot.patrol`` with op = bot patrol method. A TS refusal is
    mapped back to the envelope; transport failure raises and the
    caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "bot patrol op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "bot.patrol",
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
            if match and match.group(1) == "BotPatrolError":
                return {"ok": False, "error": {
                    "name": "BotPatrolError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"bot patrol sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: BotPatrolClient | None = None


def default_client() -> BotPatrolClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy/
    message-pages/skill-draft/workflow-definition/natural-schedule/
    reminder-time cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the patrol
    restarts nothing — never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = BotPatrolClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_BOT_PATROL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> BotPatrolClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return BotPatrolClient(node_oneshot_transport(default_ts_core_path()))
