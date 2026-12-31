"""Python calling contract for the dual-engine ops guard core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Ops-console owner-clean / export-format / batch-merge
  judgement (owner_clean: first forbidden developer-metric
  key in DFS pre-order, dict key before its value, only
  dict/list traversed; export_format: str(fmt).lower()
  == "csv" chooses CSV else JSON; batch: max(1,
  int(max_batch)) clamp, flush at max_batch, empty flush
  no-op, one result per prompt) lives ONLY in the
  TypeScript core ``sidecar/src/ops-guard.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/ai/ops_console.py`` assert_owner_clean /
  export_drilldown / BatchMerger was deleted when this
  contract landed; that module is now the adapter over
  this client (payload, drilldown rows, prompt queue and
  caller stay Python single truth; only typed facts --
  identity-encoded payload key codes with forbidden key
  codes, the system format string, queue/result counts
  and the int(max_batch) conversion outcome -- cross IPC,
  never a payload key/value, prompt, result or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no clean verdict, export or
  batch decision is fabricated.

Space: the ops console is for the local owner with no Space
of its own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``ops_guard_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``ops.guard``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)
from src.common.gate_value import (
    gate_error_parts,
    judged_gate_method,
    judged_gate_params,
    judged_gate_space,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"owner_clean", "export_format", "batch_init",
                     "batch_add", "batch_flush", "batch_validate"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "ops-guard.ts"
)


class OpsGuardContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class OpsGuardRefusalError(OpsGuardContractError):
    """The TS ops guard core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    gate-check-c: a container space must never repr-ride
    into the IPC envelope and a huge space never rides;
    garbage reads the global bucket.
    """
    return judged_gate_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    gate-check-c: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes;
    missing/garbage Space still MissingSpaceError.
    """
    judged_method = judged_gate_method(method, METHODS)
    if judged_method is None:
        raise OpsGuardContractError(
            "unknown ops guard method")
    judged_space = judged_gate_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_gate_params(params)
    if judged_params is None:
        raise OpsGuardContractError(
            "ops guard params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # gate-check-c: non-mapping response/error crashed and
    # container error reprs (secret included) rode the raised
    # error; judged parts, true TS refusal stays typed.
    if not isinstance(response, Mapping):
        raise OpsGuardContractError(
            "ops guard core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = gate_error_parts(response.get("error"), "ops guard")
    if parts["name"] == "OpsGuardCoreError" and parts["reason"]:
        raise OpsGuardRefusalError(
            parts["reason"], parts["message"])
    raise OpsGuardContractError(
        f"{parts['name']}: {parts['message']}")


class OpsGuardClient:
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
                "ops guard sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``ops.guard`` with op = owner_clean/export_format/batch_* method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # gate-check-c: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # and sidecar exceptions echoed raw. Garbage raises
        # before the call (zero sidecar touch); exceptions
        # keep only the type name, except a typed TS refusal
        # mapped to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "ops guard op has no IPC envelope "
                "without a Space")
        space_id = judged_gate_space(request.get("space_id"))
        method = judged_gate_method(request.get("method"), METHODS)
        params = judged_gate_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "ops guard op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "ops.guard",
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
            if match and match.group(1) == "OpsGuardCoreError":
                return {"ok": False, "error": {
                    "name": "OpsGuardCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "ops guard sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "ops guard sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: OpsGuardClient | None = None


def default_client() -> OpsGuardClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = OpsGuardClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_OPS_GUARD_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> OpsGuardClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return OpsGuardClient(node_oneshot_transport(default_ts_core_path()))
