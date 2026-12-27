"""Python calling contract for the dual-engine ops token report core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Ops token report judgement (per-Bot unit-cost buckets, weekly
  aggregation with waste points, fleet ranking / downgrade
  suggestion) lives ONLY in the TypeScript core
  ``sidecar/src/ops-token-report.ts``, validator judgement form after
  Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/ops_console.py`` was deleted when this contract
  landed; that module is now the adapter over this client (the
  usage rows stay Python single truth; Bot/model names are
  identity-encoded to integer codes and day strings to
  lexicographic ranks in Python, so only codes, ranks and numeric
  facts cross the IPC boundary, never a name, user content or a
  credential).
- If no transport is available the caller must fail closed: the
  adapter raises and the report call fails loudly -- no report
  is fabricated and no Python fallback decision path runs when
  the core is down.

Space: ops report callers are global judgements with no Space of
their own, so calls travel under the existing ``global_legacy``
bucket, mirroring the other judgement cores. The signed envelope
and params space must match, and the TS core refuses a payload
``space_id`` / ``ops_space_id`` that disagrees. The bucket grants
nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``ops.token_report``; the default
client is supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test transport
only.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.token_value import (
    judged_token_method,
    judged_token_params,
    judged_token_space,
    token_error_parts,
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

METHODS = frozenset({"unit_cost", "weekly", "ranking"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "ops-token-report.ts"
)


class OpsTokenReportContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class OpsTokenReportRefusalError(OpsTokenReportContractError):
    """The TS ops token report core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Judged (token-check-e): a container/huge space previously
    str()-ified its repr (secrets included) into the envelope;
    garbage now reads the global bucket.
    """
    return judged_token_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Judged (token-check-e): unhashable/unknown method, bare or
    secret-named params and container space fail closed without
    echoing the garbage.
    """
    judged_method = judged_token_method(method, METHODS)
    if judged_method is None:
        raise OpsTokenReportContractError(
            "unknown ops token report method")
    judged_params = judged_token_params(params)
    if judged_params is None:
        raise OpsTokenReportContractError(
            "ops token report params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_token_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Judged (token-check-e): non-mapping response/error crashed,
    # container error name/message rode repr into the raise.
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = token_error_parts(error, "ops token report core refused")
    if parts["name"] == "OpsTokenReportCoreError" and parts["reason"]:
        raise OpsTokenReportRefusalError(parts["reason"], parts["message"])
    raise OpsTokenReportContractError(
        f"{parts['name']}: {parts['message']}")


class OpsTokenReportClient:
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
                "ops token report sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            # Only the type name crosses; raw text may carry secrets.
            raise SidecarUnavailableError(
                "ops token report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``ops.token_report`` with op = report method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # Judged (token-check-e): garbage envelope never reaches
        # the sidecar; container space/method/params previously
        # rode str() reprs into IPC.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "ops token report op has no IPC envelope without a Space"
            )
        space_id = judged_token_space(request.get("space_id"))
        method = judged_token_method(request.get("method"), METHODS)
        params = judged_token_params(request.get("params"))
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "ops token report op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "ops.token_report",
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
            if match and match.group(1) == "OpsTokenReportCoreError":
                return {"ok": False, "error": {
                    "name": "OpsTokenReportCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "ops token report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "ops token report sidecar unavailable: malformed outcome"
            )
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: OpsTokenReportClient | None = None


def default_client() -> OpsTokenReportClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    report call fails loudly -- never a fabricated report."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = OpsTokenReportClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_OPS_TOKEN_REPORT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> OpsTokenReportClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return OpsTokenReportClient(node_oneshot_transport(default_ts_core_path()))
