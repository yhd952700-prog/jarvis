"""Python calling contract for the dual-engine radar assessment core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Opportunity / risk radar verdict judgement (series favourable /
  adverse / watch, schedule overlap pairs, file disappeared /
  changed / event, goal overdue/stalled conversion) lives ONLY
  in the TypeScript core ``sidecar/src/radar-assessment.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/opportunity_radar.py`` was deleted when this contract
  landed; that module is now the adapter over this client (the
  signal ledger, fingerprinting, forecast / z-score cores,
  finding construction and plan text stay Python single truth;
  signal labels, Space ids, goal ids and file paths never cross
  IPC, only integer codes, interval indices with epoch facts,
  flags and the confidence number, never a name, an id, user
  content or a credential).
- If no transport is available the caller must fail closed: the
  adapter raises and the scan records an error finding -- no
  verdict is fabricated and no Python fallback decision path
  runs when the core is down. Plans only prepare; the
  requires_approval judgement never bypasses approval.

Space: signal calls travel under the signal's own Space; goal
conversion has no single Space and travels under the existing
``global_legacy`` bucket, mirroring the other judgement cores.
The signed envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``radar_assessment_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``radar.assessment``; the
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

METHODS = frozenset({"series", "schedule", "file", "goals"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "radar-assessment.ts"
)


class RadarAssessmentContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RadarAssessmentRefusalError(RadarAssessmentContractError):
    """The TS radar assessment core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Container/overlong garbage reads the global bucket, never a
    str() repr (secrets included) into the IPC envelope."""
    from src.common.radar_value import judged_radar_space
    return judged_radar_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.radar_value import (
        judged_radar_method, judged_radar_params)
    judged_method = judged_radar_method(method, METHODS)
    if judged_method is None:
        raise RadarAssessmentContractError("unknown radar assessment method")
    judged_params = judged_radar_params(params)
    if judged_params is None:
        raise RadarAssessmentContractError("radar assessment params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.radar_value import radar_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = radar_error_parts(error, "radar assessment core refused")
    if parts["name"] == "RadarAssessmentCoreError" and parts["reason"]:
        raise RadarAssessmentRefusalError(parts["reason"], parts["message"])
    raise RadarAssessmentContractError(f"{parts['name']}: {parts['message']}")


class RadarAssessmentClient:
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
                "radar assessment sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``radar.assessment`` with op = assessment method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.radar_value import (
            judged_radar_method, judged_radar_params,
            judged_radar_space, radar_error_parts)
        space_id = judged_radar_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "radar assessment op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "radar.assessment",
                {
                    "space_id": space_id,
                    "op": judged_radar_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_radar_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "RadarAssessmentCoreError":
                return {"ok": False, "error": radar_error_parts({
                    "name": "RadarAssessmentCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "radar assessment core refused")}
            raise SidecarUnavailableError(
                "radar assessment sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "radar assessment sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RadarAssessmentClient | None = None


def default_client() -> RadarAssessmentClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    assessment call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RadarAssessmentClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_RADAR_ASSESSMENT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RadarAssessmentClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RadarAssessmentClient(node_oneshot_transport(default_ts_core_path()))
