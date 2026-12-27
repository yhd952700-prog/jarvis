"""Python calling contract for the dual-engine aggregate result core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Orchestration aggregate judgement (per-task completed /
  cancelled-skipped / failed status, outcome counts,
  overall completed / failed / partial verdict, per-label
  and total usage int() conversion, old weird-type error
  order) lives ONLY in the TypeScript core
  ``sidecar/src/aggregate-result.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in ``src/ai/orchestration.py``
  aggregate was deleted when this contract landed; that
  module is now the adapter over this client (task
  records, goal text, outputs, errors, model names and
  the by_label table stay Python single truth; only typed
  facts cross IPC -- completed/cancelled booleans,
  metadata/label/usage shape and error markers, numeric
  kind/value facts; verdict statuses and usage integers
  map back locally).
- If no transport is available the caller must fail
  closed with RuntimeError instead of fabricating an
  aggregate outcome; no Python fallback decision path
  runs when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``aggregate_result_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``orchestration.aggregate``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.outcome_value import (
    judged_outcome_method,
    judged_outcome_params,
    judged_outcome_space,
    outcome_error_parts,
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

METHODS = frozenset({"aggregate"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "aggregate-result.ts"
)


class AggregateResultContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AggregateResultRefusalError(AggregateResultContractError):
    """The TS aggregate result core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    outcome-check: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_outcome_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    outcome-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode, huge
    space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_outcome_method(method, METHODS)
    if judged_method is None:
        raise AggregateResultContractError(
            "unknown aggregate result method")
    judged_space = judged_outcome_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_outcome_params(params)
    if judged_params is None:
        raise AggregateResultContractError(
            "aggregate result params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise AggregateResultContractError(
            "aggregate result core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = outcome_error_parts(response.get("error"))
    if parts["name"] == "AggregateResultCoreError" and parts["reason"]:
        raise AggregateResultRefusalError(parts["reason"], parts["message"])
    raise AggregateResultContractError(
        f"{parts['name']}: {parts['message']}")


class AggregateResultClient:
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
                "aggregate result sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``orchestration.aggregate`` with op = judgement method (aggregate).
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # outcome-check: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type name,
        # except a typed TS refusal mapped back to the envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "aggregate result op has no IPC envelope without a Space"
            )
        space_id = judged_outcome_space(request.get("space_id"))
        method = judged_outcome_method(request.get("method"), METHODS)
        params = judged_outcome_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "aggregate result op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "orchestration.aggregate",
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
            if match and match.group(1) == "AggregateResultCoreError":
                return {"ok": False, "error": {
                    "name": "AggregateResultCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "aggregate result sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "aggregate result sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: AggregateResultClient | None = None


def default_client() -> AggregateResultClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = AggregateResultClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_AGGREGATE_RESULT_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> AggregateResultClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return AggregateResultClient(
        node_oneshot_transport(default_ts_core_path()))
