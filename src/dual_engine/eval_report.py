"""Python calling contract for the dual-engine eval report core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Evaluation report judgement (window filter, outcome and
  feedback-type distributions, success / average-score / replan /
  escalation / human-checkpoint rates, top failure feedback,
  per-goal rollup, healthy flag) lives ONLY in the TypeScript
  core ``sidecar/src/evaluation-report.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/eval_report.py`` was deleted when this contract
  landed; that module is now the adapter over this client (the
  evaluation history stays Python single truth; feedback text
  and goal ids are identity-encoded to integer codes and
  timestamps to epoch facts in Python, so only codes, epochs,
  scores and flags cross the IPC boundary, never feedback text,
  a goal id, user content or a credential).
- If no transport is available the caller must fail closed: the
  adapter raises and the report call fails loudly -- no report
  is fabricated and no Python fallback decision path runs when
  the core is down.

Space: report callers are global judgements with no Space of
their own, so calls travel under the existing ``global_legacy``
bucket, mirroring the other judgement cores. The signed envelope
and params space must match, and the TS core refuses a payload
``space_id`` / ``eval_report_space_id`` that disagrees. The
bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``evaluation.report``; the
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

from src.common.quality_value import (
    error_parts,
    method_or_none,
    outcome_or_none,
    params_or_none,
    space_or_none,
)

from src.common.report_value import (
    judged_report_method,
    judged_report_params,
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

METHODS = frozenset({"report"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "evaluation-report.ts"
)


class EvalReportContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class EvalReportRefusalError(EvalReportContractError):
    """The TS eval report core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    Garbage space shapes fail closed (quality_value): a container
    never repr-rides into the envelope and never widens to global.
    """
    space = space_or_none(space_id, GLOBAL_SPACE)
    if space is None:
        raise EvalReportContractError("invalid eval report space")
    return space


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged = method_or_none(method, METHODS)
    judged_params = params_or_none(params)
    if judged is None or judged_params is None:
        raise EvalReportContractError("unknown eval report method or params")
    return {
        "method": judged,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    parts = error_parts(response)
    if parts is None:
        if isinstance(response, Mapping) and response.get("ok") is True:
            return response.get("result")
        raise EvalReportContractError("invalid eval report response")
    name, message, reason, _params = parts
    if name == "EvalReportCoreError" and reason:
        raise EvalReportRefusalError(reason, message)
    raise EvalReportContractError(f"{name}: {message}")


class EvalReportClient:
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
                "eval report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``evaluation.report`` with op = report method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = space_or_none(
            request.get("space_id")
            if isinstance(request, Mapping) else None,
            "") or ""
        method = judged_report_method(
            request.get("method")
            if isinstance(request, Mapping) else None, METHODS)
        params = judged_report_params(
            request.get("params")
            if isinstance(request, Mapping) else None)
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "eval report op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "evaluation.report",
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
            if match and match.group(1) == "EvalReportCoreError":
                return {"ok": False, "error": {
                    "name": "EvalReportCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "eval report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        judged = outcome_or_none(outcome)
        if judged is None and not (
                isinstance(outcome, Mapping)
                and outcome.get("outcome") is None):
            raise SidecarUnavailableError(
                "eval report sidecar returned invalid outcome")
        return {"ok": True, "result": judged}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: EvalReportClient | None = None


def default_client() -> EvalReportClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    report call fails loudly -- never a fabricated report."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = EvalReportClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_EVAL_REPORT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> EvalReportClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return EvalReportClient(node_oneshot_transport(default_ts_core_path()))
