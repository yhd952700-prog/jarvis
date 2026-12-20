"""Python calling contract for the dual-engine license assessment core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Licence judgement (restrictive-first LICENSE text detection,
  evidence phrase, raw SHA-256, runtime blacklist, non-OSI refusal,
  copyleft note obligation, unknown refusal, exact reason texts)
  lives ONLY in the TypeScript core
  ``sidecar/src/license-assessment.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/intel/licenses.py`` was deleted when this contract landed;
  that module is now the adapter over this client (GitHub
  fetching, candidate/proposal assembly and persistence stay
  Python single truth; the public LICENSE text is the judgement
  input and crosses the IPC boundary, never user content).
- If no transport is available the caller must fail closed: the
  adapter raises and the intel scan fails loudly -- no allowed
  verdict is fabricated, no licence is guessed from a repository
  label, and no Python fallback decision path runs when the core
  is down.

Space: intel scanning is global, so calls travel under the
existing ``global_legacy`` bucket, mirroring knowledge
abstention. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``license_space_id`` that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``license.assessment``; the
default client is supervisor-backed (the one supervised sidecar).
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
    "assess",
    "decide",
    "assess_and_decide",
    "unknown",
    "unknown_and_decide",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "license-assessment.ts"
)


class LicenseAssessmentContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class LicenseAssessmentRefusalError(LicenseAssessmentContractError):
    """The TS license assessment core refused; ``reason`` is readable."""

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
        raise LicenseAssessmentContractError(
            f"unknown license assessment method: {method}")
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
    message = str(error.get("message") or "license assessment core refused")
    reason = error.get("reason")
    if name == "LicenseAssessmentError" and isinstance(reason, str) and reason:
        raise LicenseAssessmentRefusalError(reason, message)
    raise LicenseAssessmentContractError(f"{name}: {message}")


class LicenseAssessmentClient:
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
                f"license assessment sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``license.assessment`` with op = assessment method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "license assessment op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "license.assessment",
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
            if match and match.group(1) == "LicenseAssessmentError":
                return {"ok": False, "error": {
                    "name": "LicenseAssessmentError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"license assessment sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: LicenseAssessmentClient | None = None


def default_client() -> LicenseAssessmentClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the intel
    scan fails loudly -- never a fabricated allowed verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = LicenseAssessmentClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_LICENSE_ASSESSMENT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> LicenseAssessmentClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return LicenseAssessmentClient(node_oneshot_transport(default_ts_core_path()))
