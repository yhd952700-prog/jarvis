"""Python calling contract for the dual-engine golden gate core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Golden-regression gate normalisation judgement (bool
  verdict, empty/unknown shape fail-closed, no-baseline
  registered-unverified allow, blocked before
  allowed=False, last-run blocked before last-run passed,
  baseline derivation baseline_set -> has_baseline ->
  baseline presence -> baseline_score presence,
  baseline-set-without-a-pass fail-closed, passed/allowed
  fallthrough, unknown last) lives ONLY in the TypeScript
  core ``sidecar/src/golden-gate.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/evaluation/golden_gate.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (the golden ledger, the status provider,
  shape extraction, detail/reason text and context stay
  Python single truth; only typed facts -- raw-kind enum,
  state/status enum strings, tri-state flags and presence
  booleans -- cross IPC, never detail/reason free text, a
  score, a timestamp, a case name or a credential; the
  verdict carries a reason_code + use_detail flag and
  Python renders the exact message locally).
- If no transport is available the caller must fail closed:
  the gate returns unknown/blocked and no Python fallback
  decision path runs when the core is down -- no passed or
  no-baseline verdict is fabricated.

Space: gate judgement is process-global judgement over
already-read facts with no Space of its own, so calls travel
under the ``global_legacy`` envelope bucket. The signed
envelope and params space must match, and the TS core refuses
a payload ``space_id`` / ``golden_gate_space_id``
that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``golden.gate``; the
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

METHODS = frozenset({"normalize"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "golden-gate.ts"
)


class GoldenGateContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class GoldenGateRefusalError(GoldenGateContractError):
    """The TS golden gate core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.golden_value import golden_envelope_space

    return golden_envelope_space(space_id, GLOBAL_SPACE)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.golden_value import golden_params

    if not isinstance(method, str) or method not in METHODS:
        raise GoldenGateContractError("unknown golden gate method")
    try:
        clean_params = golden_params(params)
    except TypeError as exc:
        raise GoldenGateContractError(str(exc)) from exc
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": clean_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.golden_value import golden_unwrap_error

    judged = golden_unwrap_error(
        response, "golden gate core refused")
    if judged is None:
        return response.get("result")
    name, message, reason = judged
    if name == "GoldenGateCoreError" and reason:
        raise GoldenGateRefusalError(reason, message)
    raise GoldenGateContractError(f"{name}: {message}")


class GoldenGateClient:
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
                f"golden gate sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``golden.gate`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.golden_value import golden_identity

        space_id = golden_identity(
            request.get("space_id")) if isinstance(
                request, dict) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "golden gate op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "golden.gate",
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
            if match and match.group(1) == "GoldenGateCoreError":
                return {"ok": False, "error": {
                    "name": "GoldenGateCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"golden gate sidecar unavailable: {message}") from exc
        if not isinstance(outcome, dict) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "golden gate sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: GoldenGateClient | None = None


def default_client() -> GoldenGateClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = GoldenGateClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_GOLDEN_GATE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> GoldenGateClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return GoldenGateClient(node_oneshot_transport(default_ts_core_path()))
