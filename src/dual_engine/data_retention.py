"""Python calling contract for the dual-engine data retention core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Retention judgement (environment settings validation with the
  exact messages, the four cutoff values, brief file/run expiry
  classification) lives ONLY in the TypeScript core
  ``sidecar/src/data-retention.ts``, bounded-memory retention
  judgement form after Hermes Agent (MIT, commit
  f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785, tools/memory_tool.py,
  tools/memory_tool_store.py; root LICENSE MIT covers tools/, no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/data_retention.py`` was deleted when this contract landed;
  that module is now the adapter over this client (env/path shape
  extraction, SQLite deletes, file deletes and the daily schedule
  stay Python single truth).
- If no transport is available the caller must fail closed: the
  adapter raises and the daily cleanup job fails loudly and
  retries -- nothing is deleted and no Python fallback decision
  path runs when the core is down.

Space: the daily cleanup is global (all Spaces), so the call
travels under the existing ``global_legacy`` bucket, mirroring
routines/audit reconcile. The signed envelope and params space
must match, and the TS core refuses a payload ``space_id`` /
``retention_space_id`` that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``data.retention``; the default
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
    "settings",
    "plan",
    "briefs",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "data-retention.ts"
)


class DataRetentionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DataRetentionRefusalError(DataRetentionContractError):
    """The TS data retention core refused; ``reason`` is readable."""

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
        raise DataRetentionContractError(
            f"unknown data retention method: {method}")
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
    message = str(error.get("message") or "data retention core refused")
    reason = error.get("reason")
    if name == "DataRetentionError" and isinstance(reason, str) and reason:
        raise DataRetentionRefusalError(reason, message)
    raise DataRetentionContractError(f"{name}: {message}")


class DataRetentionClient:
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
                f"data retention sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``data.retention`` with op = retention method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "data retention op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "data.retention",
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
            if match and match.group(1) == "DataRetentionError":
                return {"ok": False, "error": {
                    "name": "DataRetentionError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"data retention sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DataRetentionClient | None = None


def default_client() -> DataRetentionClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy/
    message-pages/skill-draft/workflow-definition/natural-schedule/
    reminder-time/bot-patrol/audit-reconcile cores; no second
    supervisor, no one-shot default). Node missing / sidecar down
    raises and the daily cleanup fails loudly, deleting nothing —
    never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DataRetentionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_DATA_RETENTION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DataRetentionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DataRetentionClient(node_oneshot_transport(default_ts_core_path()))
