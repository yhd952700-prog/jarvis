"""Python calling contract for the dual-engine golden regression core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Golden-regression judgement (case-set validation order;
  status baseline-score typing with blocked/reasons
  recomputed against the current baseline; run verdict --
  missing outputs, scorer unavailable/failed, invalid
  score, weighted score, must-pass failures, regression
  against baseline minus tolerance, no-baseline, blocked
  and baseline eligibility; generation-failure verdict;
  baseline-setting eligibility; provider presence/mock
  and empty-answer refusal) lives ONLY in the TypeScript
  core ``sidecar/src/golden-regression.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/evaluation/golden_regression.py`` was deleted when
  this contract landed; that module is now the adapter
  over this client (the case set -- prompts, references,
  regexes -- model outputs, the llm_eval scorer and the
  baseline ledger stay Python single truth; only typed
  facts -- metric enum facts, id group indices and
  empty/unhashable flags, weight/threshold/score/
  baseline/tolerance numeric facts, must-pass/presence/
  match booleans -- cross IPC, never a prompt, a
  reference, a regex, an output, a model name or ledger
  text; verdicts return indices / reason codes / scores
  mapped back locally).
- If no transport is available the caller must fail
  closed: construction, status, run and
  baseline-setting raise and fabricate no score, pass or
  baseline; no Python fallback decision path runs when
  the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``golden_regression_space_id``
that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``golden.regression``; the default client is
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

    Structural encoding only (no judgement): bool (the
    baseline/last-score isinstance quirk counts it as a
    number while a bool case score is invalid -- the TS
    core decides per site), finite int/float, nan/inf
    specials (a huge int that overflows float encodes as
    the matching infinity), and ``other`` for any
    non-numeric value whose content never crosses IPC.
    """
    if isinstance(value, bool):
        return {"kind": "bool", "value": value}
    if isinstance(value, (int, float)):
        try:
            number = float(value)
        except OverflowError:
            # Kept distinct: comparison sites read it as the
            # matching infinity, float() sites (baseline
            # score) raised OverflowError in Python.
            return {"kind": "special",
                    "special": "overflow_inf" if value > 0
                    else "overflow_-inf"}
        if math.isnan(number):
            return {"kind": "special", "special": "nan"}
        if math.isinf(number):
            return {"kind": "special",
                    "special": "inf" if number > 0 else "-inf"}
        return {"kind": "number", "value": number}
    return {"kind": "other"}


def metric_fact(value: Any) -> dict[str, Any]:
    """Encode a metric value as a typed enum fact.

    Structural encoding only: a string crosses as its
    text (the supported-set membership judgement is the
    TS core's); anything else is ``other`` and never
    equals a supported metric, matching tuple membership
    in the deleted Python judgement.
    """
    if isinstance(value, str):
        return {"kind": "text", "text": value}
    return {"kind": "other"}


#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({
    "validate_cases", "status", "missing", "validate_score",
    "run", "generation_failure", "set_baseline", "provider",
    "provider_answer",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "golden-regression.ts"
)


class GoldenRegressionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class GoldenRegressionRefusalError(GoldenRegressionContractError):
    """The TS golden regression core refused; ``reason`` is readable."""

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
        raise GoldenRegressionContractError("unknown golden regression method")
    try:
        clean_params = golden_params(params)
    except TypeError as exc:
        raise GoldenRegressionContractError(str(exc)) from exc
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": clean_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.golden_value import golden_unwrap_error

    judged = golden_unwrap_error(
        response, "golden regression core refused")
    if judged is None:
        return response.get("result")
    name, message, reason = judged
    if name == "GoldenRegressionCoreError" and reason:
        raise GoldenRegressionRefusalError(reason, message)
    raise GoldenRegressionContractError(f"{name}: {message}")


class GoldenRegressionClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"golden regression sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``golden.regression`` with op = judgement method.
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
                "golden regression op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "golden.regression",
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
            if match and match.group(1) == "GoldenRegressionCoreError":
                return {"ok": False, "error": {
                    "name": "GoldenRegressionCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"golden regression sidecar unavailable: {message}") from exc
        if not isinstance(outcome, dict) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "golden regression sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: GoldenRegressionClient | None = None


def default_client() -> GoldenRegressionClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = GoldenRegressionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_GOLDEN_REGRESSION_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> GoldenRegressionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return GoldenRegressionClient(
        node_oneshot_transport(default_ts_core_path()))
