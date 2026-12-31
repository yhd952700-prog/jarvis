"""Python calling contract for the dual-engine selfupgrade state core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Self-upgrade state-machine judgement (the twelve known
  states and the six transient states; crash recovery -- a
  snapshot left in a transient state counts one failure;
  failure increments the consecutive-failure counter and
  locks at the cap, LOCKED at or past it, FAILED below;
  success lands DONE with the counter cleared; unlock
  requires a stated reason and lands IDLE cleared; enter
  refuses an unknown state) lives ONLY in the TypeScript
  core ``sidecar/src/selfupgrade-state.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/selfupgrade/state.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (snapshot persistence, history, journal and
  known-good records stay Python single truth; only typed
  facts -- the state enum string, consecutive-failure and
  cap numeric facts, detail/reason presence booleans --
  cross IPC, never an attempt id, last-error/detail/reason
  text, history entry or path).
- If no transport is available the caller must fail
  closed: state transitions and crash recovery raise
  instead of fabricating a state; no Python fallback
  decision path runs when the core is down.

Space: selfupgrade-state judgement is process-global
judgement over already-read facts with no Space of its
own, so calls travel under the ``global_legacy``
envelope bucket. The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``selfupgrade_state_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``selfupgrade.state``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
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


def numeric_fact(value: Any) -> dict[str, Any]:
    """Encode a Python value as a typed numeric fact.

    Structural encoding only (no judgement): exact bool, finite
    exact int/float, nan/inf specials, and ``other`` for any
    non-numeric or subclass value whose content never crosses
    IPC. Huge ints are capped structurally (state-check): the
    cap preserves every at-or-past-threshold comparison the TS
    core makes, instead of float() overflowing the adapter.
    """
    if type(value) is bool:
        return {"bool": value}
    if type(value) is int:
        return {"value": float(max(-(10 ** 15), min(10 ** 15, value)))}
    if type(value) is float:
        if math.isnan(value):
            return {"special": "nan"}
        if math.isinf(value):
            return {"special": "inf" if value > 0 else "-inf"}
        return {"value": value + 0.0}
    return {"other": True}


def state_fact(value: Any) -> dict[str, Any]:
    """Encode a Python state value as a typed state fact.

    Structural encoding only (no judgement): an exact string
    crosses as the internal state enum fact; any other hashable
    value is ``other`` (never a known/transient state); an
    unhashable value is ``unhashable``. Subclass hooks never run
    (state-check). Content of non-string values never crosses.
    """
    if type(value) is str:
        return {"kind": "text", "text": value}
    try:
        hash(value)
    except Exception:  # noqa: BLE001 - evil __hash__ reads unhashable
        return {"kind": "unhashable"}
    return {"kind": "other"}


#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset(
    {"recover", "enter", "success", "failure", "unlock"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "selfupgrade-state.ts"
)


class SelfupgradeStateContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SelfupgradeStateRefusalError(SelfupgradeStateContractError):
    """The TS selfupgrade state core refused; ``reason`` is readable."""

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
        raise SelfupgradeStateContractError(
            f"unknown selfupgrade state method: {method}")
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
    message = str(error.get("message") or "selfupgrade state core refused")
    reason = error.get("reason")
    if name == "SelfupgradeStateCoreError" and isinstance(reason, str) and reason:
        raise SelfupgradeStateRefusalError(reason, message)
    raise SelfupgradeStateContractError(f"{name}: {message}")


class SelfupgradeStateClient:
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
                f"selfupgrade state sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``selfupgrade.state`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "selfupgrade state op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "selfupgrade.state",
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
            if match and match.group(1) == "SelfupgradeStateCoreError":
                return {"ok": False, "error": {
                    "name": "SelfupgradeStateCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"selfupgrade state sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SelfupgradeStateClient | None = None


def default_client() -> SelfupgradeStateClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SelfupgradeStateClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SELFUPGRADE_STATE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SelfupgradeStateClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SelfupgradeStateClient(node_oneshot_transport(default_ts_core_path()))
