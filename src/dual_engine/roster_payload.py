"""Python calling contract for the dual-engine roster payload core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Dashboard roster aggregation judgement (capability-registry
  kernel -> display domain and layer phase -> display band
  grouping with Python phase-number parsing; provider
  required-env catalogue, configured / is-mock / active-mock
  judgement and registered/configured counts; roster totals)
  lives ONLY in the TypeScript core
  ``sidecar/src/roster-payload.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/ai/roster_payload.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (registry file/YAML, employee store, provider registry and
  env presence reads, provider instance and all rendering
  stay Python single truth; only typed facts -- public
  kernel/provider-type strings, registry phase text, env
  presence booleans, honesty-mode typed fact and counts --
  cross IPC, never an employee name/id, a key value, a model
  name, a path or a credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no roster verdict is fabricated.

Space: roster aggregation is process-global judgement
over already-read facts with no Space of its own, so
calls travel under the ``global_legacy`` envelope bucket.
The signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``roster_payload_space_id`` that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``roster.payload``;
the default client is supervisor-backed (the one supervised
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

METHODS = frozenset({"registry", "provider_catalogue", "providers", "totals"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "roster-payload.ts"
)


class RosterPayloadContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RosterPayloadRefusalError(RosterPayloadContractError):
    """The TS roster payload core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.roster_value import judged_text
    return judged_text(space_id, 256) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise RosterPayloadContractError("unknown roster payload method")
    if params is not None and not isinstance(params, Mapping):
        raise RosterPayloadContractError("roster payload params must be a mapping")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.roster_value import judged_text
    if not isinstance(response, Mapping):
        raise RosterPayloadContractError("roster payload core refused")
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error")
    if not isinstance(error, Mapping):
        error = {}
    name = judged_text(error.get("name"), 128) or "Error"
    message = judged_text(error.get("message"), 512) or "roster payload core refused"
    reason = error.get("reason")
    if name == "RosterPayloadCoreError" and isinstance(reason, str) and reason:
        raise RosterPayloadRefusalError(reason, message)
    raise RosterPayloadContractError(f"{name}: {message}")


class RosterPayloadClient:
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
                f"roster payload sidecar unavailable: {type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``roster.payload`` with op = registry/provider_catalogue/providers/totals method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "roster payload op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "roster.payload",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            from src.common.roster_value import judged_text as _jt
            message = _jt(getattr(exc, "message", None), 512) or type(exc).__name__
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "RosterPayloadCoreError":
                return {"ok": False, "error": {
                    "name": "RosterPayloadCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "roster payload sidecar unavailable") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError("roster payload sidecar unavailable")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RosterPayloadClient | None = None


def default_client() -> RosterPayloadClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RosterPayloadClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_ROSTER_PAYLOAD_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RosterPayloadClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RosterPayloadClient(node_oneshot_transport(default_ts_core_path()))
