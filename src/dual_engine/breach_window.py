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
        try:
            number = float(value)
        except (OverflowError, ValueError):
            return {"other": True}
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
    """Envelope Space for a call: judged space, else global bucket.

    A container space id never stringifies (secret fields included)
    into the envelope; garbage reads the global bucket.
    """
    from src.common.deadline_value import judged_deadline_space

    return judged_deadline_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Garbage method/space/params fail closed neutrally (never echo,
    never crash on unhashable/bare-string shapes); secret-named
    params drop before anything crosses IPC.
    """
    from src.common.deadline_value import (
        judged_deadline_method,
        judged_deadline_params,
        judged_deadline_space,
    )

    judged_method = judged_deadline_method(method, METHODS)
    judged_space = judged_deadline_space(space_id)
    judged_params = judged_deadline_params(params)
    if judged_method is None or judged_space is None \
            or judged_params is None:
        raise BreachWindowContractError(
            "unknown breach window method or malformed request")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.deadline_value import deadline_error_parts

    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    parts = deadline_error_parts(
        response.get("error") if isinstance(response, Mapping) else None,
        "breach window core refused")
    if parts["name"] == "BreachWindowCoreError" and parts["reason"]:
        raise BreachWindowRefusalError(parts["reason"], parts["message"])
    raise BreachWindowContractError(
        f"{parts['name']}: {parts['message']}")


class BreachWindowClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "breach window sidecar unavailable: TypeError")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "breach window sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``breach.window`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.deadline_value import (
            judged_deadline_method,
            judged_deadline_params,
            judged_deadline_space,
        )

        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "breach window op has no IPC envelope without a Space"
            )
        space_id = judged_deadline_space(request.get("space_id"))
        method = judged_deadline_method(request.get("method"), METHODS)
        params = judged_deadline_params(request.get("params"))
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "breach window op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "breach.window",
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
            if match and match.group(1) == "BreachWindowCoreError":
                return {"ok": False, "error": {
                    "name": "BreachWindowCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "breach window sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "breach window sidecar unavailable: malformed outcome")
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
