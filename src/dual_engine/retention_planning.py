"""Python calling contract for the dual-engine retention planning core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Retention planning judgement (the HD-06 configuration switch
  parse -- JARVIS_RETENTION_POLICY spec to mode + delete
  horizon -- and the capacity-planning estimate / threshold
  warnings) lives ONLY in the TypeScript core
  ``sidecar/src/retention-planning.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/kernels/retention/config.py`` and ``capacity.py`` was
  deleted when this contract landed; those modules are now the
  adapters over this client (environment read, record registry,
  CapacityReport state and warning accumulation stay Python
  single truth; only the operator config spec string, record
  count, average record bytes, storage limit, headroom ratio
  and warn ratio cross IPC, never a record id, never a hold id,
  never a timestamp, never a path, never record content).
- If no transport is available the caller must fail closed:
  parse falls back to the NO_DELETE safe default, estimate
  raises, check_thresholds warns core_unavailable, and no
  Python fallback decision path runs when the core is down --
  nothing is deleted on a fabricated horizon and no capacity
  number is fabricated.

Space: retention callers are global judgements with no Space
of their own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``retention_planning_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``retention.planning``; the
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

METHODS = frozenset({"parse_spec", "estimate", "check_thresholds"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "retention-planning.ts"
)


class RetentionPlanningContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RetentionPlanningRefusalError(RetentionPlanningContractError):
    """The TS retention planning core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.retention_value import judged_retention_space
    return judged_retention_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.retention_value import (
        judged_retention_method, judged_retention_params)
    judged_method = judged_retention_method(method, METHODS)
    if judged_method is None:
        raise RetentionPlanningContractError("unknown retention planning method")
    judged_params = judged_retention_params(params)
    if judged_params is None:
        raise RetentionPlanningContractError("retention planning params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.retention_value import retention_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = retention_error_parts(error, "retention planning core refused")
    if parts["name"] == "RetentionPlanningCoreError" and parts["reason"]:
        raise RetentionPlanningRefusalError(
            parts["reason"], parts["message"])
    raise RetentionPlanningContractError(f"{parts['name']}: {parts['message']}")


class RetentionPlanningClient:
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
                "retention planning sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``retention.planning`` with op = planning method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.retention_value import (
            judged_retention_method, judged_retention_params,
            judged_retention_space, retention_error_parts)
        space_id = judged_retention_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "retention planning op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "retention.planning",
                {
                    "space_id": space_id,
                    "op": judged_retention_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_retention_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "RetentionPlanningCoreError":
                return {"ok": False, "error": retention_error_parts({
                    "name": "RetentionPlanningCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "retention planning core refused")}
            raise SidecarUnavailableError(
                "retention planning sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "retention planning sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RetentionPlanningClient | None = None


def default_client() -> RetentionPlanningClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    validate call fails loudly -- never a fabricated horizon or capacity number."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RetentionPlanningClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_RETENTION_PLANNING_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RetentionPlanningClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RetentionPlanningClient(node_oneshot_transport(default_ts_core_path()))
