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

from src.common.contract_value import (
    contract_error_parts,
    judged_contract_method,
    judged_contract_params,
    judged_contract_space,
)
from src.common.failure_value import failure_text_or_empty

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

_REFUSAL_RE = re.compile(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", re.S)


def envelope_space_id(space_id: Any = None) -> str:
    """Envelope Space for a call: judged space, else global bucket.

    Container/huge/multi-word garbage reads the global bucket;
    its repr (secret fields included) never rides the envelope.
    """
    return judged_contract_space(space_id) or GLOBAL_SPACE


def sidecar_core_path(filename: str) -> Path:
    """In-repo TS core path for a contract module."""
    return Path(__file__).resolve().parents[2] / "sidecar" / "src" / filename


class CoreContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CoreRefusalError(CoreContractError):
    """The TS core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str):
        self.reason = failure_text_or_empty(reason, 128) or "refused"
        super().__init__(
            failure_text_or_empty(message) or self.reason)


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
    """Structural contract validation only; semantics are the TS core's.

    Garbage shapes fail closed neutrally: unhashable/unknown
    methods never echo, bare-string params never crash or
    char-split, secret-named params drop, and a missing/garbage
    Space stays MissingSpaceError.
    """
    judged_method = judged_contract_method(method, spec.methods)
    if judged_method is None:
        raise spec.contract_error(f"unknown {spec.label} method")
    judged_space = judged_contract_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_contract_params(params)
    if judged_params is None:
        raise spec.contract_error(f"invalid {spec.label} params")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(spec: CoreContract, response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise spec.contract_error(f"{spec.label} core malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = contract_error_parts(
        response.get("error"), f"{spec.label} core refused")
    if parts["name"] == spec.ts_error_name and parts["reason"]:
        raise spec.refusal_error(parts["reason"], parts["message"])
    raise spec.contract_error(f"{parts['name']}: {parts['message']}")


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
            # Judged-aware transports (database-7cc438cf229b)
            # receive the already-judged request and must not
            # re-walk params (201-row history skeleton judged
            # twice per read); plain transports keep the
            # re-judging envelope path.
            if getattr(self._transport,
                       "_jarvis_judged_transport", False):
                response = self._transport(request, _judged=True)
            else:
                response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"{spec.label} sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(spec, response)


def sidecar_transport(spec: CoreContract, sidecar: Any,
                      *, _judged: bool = False) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``spec.ipc_method`` with op = core method. A TS refusal is
    mapped back to the envelope; transport failure raises and the
    caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # Garbage envelopes fail closed with zero sidecar touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                f"{spec.label} op has no IPC envelope without a Space"
            )
        space_id = judged_contract_space(request.get("space_id"))
        method = judged_contract_method(
            request.get("method"), spec.methods)
        # _judged only from CoreClient.call's build_request in
        # this process; params already walked once there. The
        # envelope shape/method/space still fail closed here.
        params = request.get("params") if _judged else \
            judged_contract_params(request.get("params"))
        if _judged and type(params) is not dict:
            params = None
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                f"{spec.label} op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                spec.ipc_method,
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw = getattr(exc, "message", None)
            message = raw if isinstance(raw, str) else str(exc)
            match = _REFUSAL_RE.match(message) \
                if len(message) <= 4096 else None
            if match and match.group(1) == spec.ts_error_name:
                return {"ok": False, "error": {
                    "name": spec.ts_error_name,
                    "reason": failure_text_or_empty(
                        match.group(2), 128),
                    "message": failure_text_or_empty(match.group(3))
                    or f"{spec.label} core refused"}}
            raise SidecarUnavailableError(
                f"{spec.label} sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                f"{spec.label} sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def supervisor_transport(
    spec: CoreContract, request: dict[str, Any],
    *, _judged: bool = False,
) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(
        spec, ensure_default_supervisor(), _judged=_judged)(request)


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
