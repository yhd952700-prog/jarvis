"""Python calling contract for the dual-engine verification verdict core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- S78 verdict judgement (success-flag extraction precedence;
  no-criteria verified/failed/unknown mapping; criteria
  explicit-failure short-circuit; matched-score thresholds
  >= 1.0 verified / >= 0.7 partial / else failed; matched
  count int(round(score * criteria_count)) half-even) lives
  ONLY in the TypeScript core
  ``sidecar/src/verification-verdict.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/ai/verification.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (result/criteria/output content, execution-kernel matching,
  mismatch detail lines, reason text rendering and the S79
  experience store stay Python single truth; only typed
  facts -- is-dict/has-success/success-truthiness/has-failed/
  failed-truthiness/has-criteria booleans and the float()
  conversion outcome of the kernel score plus the criteria
  count -- cross IPC, never result content, a criteria key
  or value, an owner name, a path or a credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no verdict is fabricated.

Space: verification verdict is process-global judgement
over already-matched facts with no Space of its own, so
calls travel under the ``global_legacy`` envelope bucket.
The signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``verification_verdict_space_id`` that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``verification.verdict``;
the default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.verdict_value import (
    judged_verdict_envelope,
    judged_verdict_method,
    judged_verdict_outcome,
    judged_verdict_params,
    judged_verdict_refusal,
    judged_verdict_space,
    verdict_error_parts,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"precheck", "verdict"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "verification-verdict.ts"
)


class VerificationVerdictContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class VerificationVerdictRefusalError(VerificationVerdictContractError):
    """The TS verification verdict core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    verdict-check: a container space stringified (secret
    fields included) into the envelope and a huge space rode;
    garbage now reads the global bucket."""
    return judged_verdict_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    verdict-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_verdict_method(method, METHODS)
    if judged_method is None:
        raise VerificationVerdictContractError(
            "unknown verification verdict method")
    judged_space = judged_verdict_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_verdict_params(params, judged_space)
    if judged_params is None:
        raise VerificationVerdictContractError(
            "verification verdict params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # verdict-check-b: shadow ok/error fields hid the true
    # value; ok beside error read success. Judged envelope.
    fields = judged_verdict_envelope(response)
    if fields is None:
        raise VerificationVerdictContractError(
            "verification verdict core refused: malformed response")
    if fields.get("ok") is True:
        return fields.get("result")
    parts = verdict_error_parts(fields.get("error"))
    if parts["name"] == "VerificationVerdictCoreError" and parts["reason"]:
        raise VerificationVerdictRefusalError(
            parts["reason"], parts["message"])
    raise VerificationVerdictContractError(
        f"{parts['name']}: {parts['message']}")


class VerificationVerdictClient:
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
                "verification verdict sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``verification.verdict`` with op = precheck/verdict method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # verdict-check: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # sidecar exceptions echoed raw. Garbage raises before
        # the call (zero sidecar touch); exceptions keep only
        # the type name, typed TS refusal maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "verification verdict op has no IPC envelope "
                "without a Space")
        space_id = judged_verdict_space(request.get("space_id"))
        method = judged_verdict_method(request.get("method"), METHODS)
        params = judged_verdict_params(request.get("params"), space_id)
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "verification verdict op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "verification.verdict",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = getattr(exc, "message", None)
            if type(message) is not str:
                message = str(exc)
            refusal = judged_verdict_refusal(message)
            if refusal is not None:
                return {"ok": False, "error": {
                    "name": "VerificationVerdictCoreError",
                    "reason": refusal[0],
                    "message": refusal[1]}}
            raise SidecarUnavailableError(
                "verification verdict sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        ok, result = judged_verdict_outcome(outcome)
        if not ok:
            raise SidecarUnavailableError(
                "verification verdict sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": result}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: VerificationVerdictClient | None = None


def default_client() -> VerificationVerdictClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = VerificationVerdictClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_VERIFICATION_VERDICT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> VerificationVerdictClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return VerificationVerdictClient(node_oneshot_transport(default_ts_core_path()))
