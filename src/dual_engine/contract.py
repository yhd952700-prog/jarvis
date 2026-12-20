"""Single authority for dual-engine TS-core calling contracts.

Twenty core contract modules (budget / member_policy / vendor_preset
/ ...) previously copied the same calling-contract logic verbatim:
request building, response unwrapping with typed refusal, the
client facade, the sidecar IPC transport adapter, the supervisor
default client, the TS core path override and the one-shot test
transport. The only real differences are data -- label, IPC method,
TS error name, method set, env override name, core filename and the
per-core error classes -- bound once per module in a
:class:`CoreContract` spec. Judgement itself lives only in the TS
cores; this module never decides locally and every transport
failure fails closed (never a fabricated verdict).

Deliberately separate: ``computer`` / ``routines`` / ``security``
contracts (spaceless methods, routine_space_id, sandbox ops --
different shapes), the supervisor/envelope本体 (module-global
routing), and ``src.ai.runtime_scope.GLOBAL_SPACE`` (AI-layer leaf;
dual_engine does not import the AI layer back, so the
``global_legacy`` bucket name is owned here for the dual-engine
side and mirrored there).
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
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

_REFUSAL_RE = re.compile(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", re.S)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def sidecar_core_path(filename: str) -> Path:
    """In-repo TS core path for a contract module."""
    return Path(__file__).resolve().parents[2] / "sidecar" / "src" / filename


class CoreContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CoreRefusalError(CoreContractError):
    """The TS core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


@dataclass(frozen=True)
class CoreContract:
    """Per-core binding for the shared calling contract."""

    label: str
    ipc_method: str
    ts_error_name: str
    methods: frozenset
    contract_error: type
    refusal_error: type
    core_path: Path
    env_var: str


def build_request(
    spec: CoreContract,
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in spec.methods:
        raise spec.contract_error(f"unknown {spec.label} method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(spec: CoreContract, response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or f"{spec.label} core refused")
    reason = error.get("reason")
    if name == spec.ts_error_name and isinstance(reason, str) and reason:
        raise spec.refusal_error(reason, message)
    raise spec.contract_error(f"{name}: {message}")


class CoreClient:
    """Typed-ish facade over a core contract; every call is one dispatch."""

    SPEC: CoreContract

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        spec = self.SPEC
        request = build_request(spec, method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"{spec.label} sidecar unavailable: {exc}") from exc
        return unwrap_response(spec, response)


def sidecar_transport(spec: CoreContract, sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``spec.ipc_method`` with op = core method. A TS refusal is
    mapped back to the envelope; transport failure raises and the
    caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                f"{spec.label} op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                spec.ipc_method,
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = _REFUSAL_RE.match(message)
            if match and match.group(1) == spec.ts_error_name:
                return {"ok": False, "error": {
                    "name": spec.ts_error_name,
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"{spec.label} sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def supervisor_transport(
    spec: CoreContract, request: dict[str, Any]
) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(spec, ensure_default_supervisor())(request)


def make_default_client(
    spec: CoreContract, client_cls: type, transport: Transport
) -> Any:
    """Default client on the one supervised sidecar (shared with the
    computer/security cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and judgement
    fails closed. Caching stays per contract module."""
    from src.dual_engine.computer import default_supervisor

    return client_cls(transport, supervisor=default_supervisor())


def default_ts_core_path(spec: CoreContract) -> Path:
    override = (os.environ.get(spec.env_var) or "").strip()
    if override:
        return Path(override)
    return spec.core_path


def oneshot_client(spec: CoreContract, client_cls: type) -> Any:
    """Explicit one-shot test transport against the in-repo TS core."""
    return client_cls(node_oneshot_transport(default_ts_core_path(spec)))
