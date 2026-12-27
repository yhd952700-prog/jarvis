"""Python calling contract for the dual-engine plugin migration core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Legacy-plugin migratability judgement (network/credential
  gate, third-party hard dependency, subprocess, fixed-path
  write, stateful data blockers in that order, plus the
  migratable notes selection) lives ONLY in the TypeScript
  core ``sidecar/src/plugin-migration.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/gateway/plugin_migration.py`` was deleted when this
  contract landed; that module is now the adapter over this
  client (AST analysis, inventory and conversion stay Python
  single truth; only presence booleans cross IPC, never a
  plugin name, import/call/attribute name, source text, file
  path or credential -- reason texts are refilled locally
  from the verdict kind).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no migratability verdict is
  fabricated (inventory/convert raise instead of guessing).

Space: the legacy plugin tree is global with no Space of its
own, so calls travel under the existing ``global_legacy``
bucket, mirroring the other judgement cores. The signed
envelope and params space must match, and the TS core refuses
a payload ``space_id`` / ``plugin_migration_space_id`` that
disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``plugin.migration``; the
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

from src.common.migration_value import (
    error_parts,
    method_or_none,
    params_or_none,
    space_or_none,
)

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

METHODS = frozenset({"classify"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "plugin-migration.ts"
)


class PluginMigrationContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class PluginMigrationRefusalError(PluginMigrationContractError):
    """The TS plugin migration core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return space_or_none(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged = method_or_none(method, METHODS)
    if judged is None:
        raise PluginMigrationContractError(
            "unknown plugin migration method")
    judged_params = params_or_none(params)
    if judged_params is None:
        raise PluginMigrationContractError(
            "plugin migration params must be an object")
    if space_or_none(space_id) is None:
        raise PluginMigrationContractError(
            "plugin migration space_id is required")
    return {
        "method": judged,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise PluginMigrationContractError(
            "plugin migration core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    name, message, reason = error_parts(response.get("error"))
    if name == "PluginMigrationCoreError" and reason:
        raise PluginMigrationRefusalError(reason, message)
    raise PluginMigrationContractError(f"{name}: {message}")


class PluginMigrationClient:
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
                f"plugin migration sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``plugin.migration`` with op = migration method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "plugin migration op has no IPC envelope")
        space_id = space_or_none(request.get("space_id")) or ""
        if params_or_none(request.get("params")) is None:
            raise SidecarUnavailableError(
                "plugin migration params must be an object")
        if not space_id:
            raise SidecarUnavailableError(
                "plugin migration op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "plugin.migration",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": params_or_none(request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "PluginMigrationCoreError":
                return {"ok": False, "error": {
                    "name": "PluginMigrationCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"plugin migration sidecar unavailable: {message}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "plugin migration sidecar returned a malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: PluginMigrationClient | None = None


def default_client() -> PluginMigrationClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    migration call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = PluginMigrationClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_PLUGIN_MIGRATION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> PluginMigrationClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return PluginMigrationClient(node_oneshot_transport(default_ts_core_path()))
