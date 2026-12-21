"""Python calling contract for the dual-engine breach window core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Breach notification judgement (deadline derivation -- an
  unset deadline, the Python 0.0 sentinel including False
  and -0.0, computes as detected_at plus the framework
  notification window, GDPR 72 hours / HIPAA 60 days as
  declared by the record class; an explicitly given
  deadline is kept untouched; window membership -- an
  unknown breach is outside the window, a known breach is
  inside only while now < notification_deadline, strictly)
  lives ONLY in the TypeScript core
  ``sidecar/src/breach-window.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/compliance/breach.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (breach records and manager tables with ids,
  descriptions, data/PHI categories, subject counts,
  officer text and notification state stay Python single
  truth; only typed facts -- detected_at /
  notification_deadline / window_seconds / now numeric
  facts and a found boolean -- cross IPC, never a breach
  id, description, category, count or officer text).
- If no transport is available the caller must fail
  closed: record construction and window queries raise
  instead of fabricating a deadline or an all-clear; no
  Python fallback decision path runs when the core is
  down.

Space: breach-window judgement is process-global
judgement over already-read facts with no Space of its
own, so calls travel under the ``global_legacy``
envelope bucket. The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``breach_window_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``breach.window``; the default client is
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

    Structural encoding only (no judgement): bool, finite
    int/float, nan/inf specials, and ``other`` for any
    non-numeric value whose content never crosses IPC.
    """
    if isinstance(value, bool):
        return {"bool": value}
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isnan(number):
            return {"special": "nan"}
        if math.isinf(number):
            return {"special": "inf" if number > 0 else "-inf"}
        return {"value": number}
    return {"other": True}


#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"deadline", "window"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "breach-window.ts"
)


class BreachWindowContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BreachWindowRefusalError(BreachWindowContractError):
    """The TS breach window core refused; ``reason`` is readable."""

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
        raise BreachWindowContractError(
            f"unknown breach window method: {method}")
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
    message = str(error.get("message") or "breach window core refused")
    reason = error.get("reason")
    if name == "BreachWindowCoreError" and isinstance(reason, str) and reason:
        raise BreachWindowRefusalError(reason, message)
    raise BreachWindowContractError(f"{name}: {message}")


class BreachWindowClient:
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
                f"breach window sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``breach.window`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "breach window op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "breach.window",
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
            if match and match.group(1) == "BreachWindowCoreError":
                return {"ok": False, "error": {
                    "name": "BreachWindowCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"breach window sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: BreachWindowClient | None = None


def default_client() -> BreachWindowClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = BreachWindowClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_BREACH_WINDOW_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> BreachWindowClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return BreachWindowClient(node_oneshot_transport(default_ts_core_path()))
