"""Python calling contract for the dual-engine ops fleet core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Ops-console fleet-view judgement (fleet_ids: bot_id
  falls back to name, then empty; fleet_rows: display
  name falls back to bot_id, pump state falls back to
  paused/idle by the store paused fact, probation state
  falls back to promoted, a probation lookup failure
  means promoted with no level and zero pending, row
  count) lives ONLY in the TypeScript core
  ``sidecar/src/ops-fleet.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement
  any of those rules -- the former Python judgement in
  ``src/ai/ops_console.py`` fleet_view was deleted when
  this contract landed; that module is now the adapter
  over this client (bot records, pump status, ops store
  and probation lookup stay Python single truth; only
  typed facts -- truthiness plus identity-encoded codes
  of the str() forms, paused/taken-over/probation-error
  booleans -- cross IPC, never a bot id, bot name, pump
  state text, probation level/pending value, current
  item id or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no fleet view is fabricated.

Space: the ops console is for the local owner with no Space
of its own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``ops_fleet_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``ops.fleet``; the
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
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"fleet_ids", "fleet_rows"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "ops-fleet.ts"
)


class OpsFleetContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class OpsFleetRefusalError(OpsFleetContractError):
    """The TS ops fleet core refused; ``reason`` is readable."""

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
        raise OpsFleetContractError(
            f"unknown ops fleet method: {method}")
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
    message = str(error.get("message") or "ops fleet core refused")
    reason = error.get("reason")
    if name == "OpsFleetCoreError" and isinstance(reason, str) and reason:
        raise OpsFleetRefusalError(reason, message)
    raise OpsFleetContractError(f"{name}: {message}")


class OpsFleetClient:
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
                f"ops fleet sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``ops.fleet`` with op = fleet_ids/fleet_rows method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "ops fleet op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "ops.fleet",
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
            if match and match.group(1) == "OpsFleetCoreError":
                return {"ok": False, "error": {
                    "name": "OpsFleetCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"ops fleet sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: OpsFleetClient | None = None


def default_client() -> OpsFleetClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = OpsFleetClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_OPS_GUARD_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> OpsFleetClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return OpsFleetClient(node_oneshot_transport(default_ts_core_path()))
