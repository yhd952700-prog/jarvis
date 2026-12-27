"""Python calling contract for the dual-engine connectivity status core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Connectivity judgement (probe result shaping: online /
  method / detail-kind / int(elapsed_ms) latency with its
  OverflowError/ValueError surface; monitor cache freshness:
  not force and a cached result exists and age < max_age;
  probe target choice: env host else default, int(env port
  or default) with ValueError falling back to the default
  port and any other conversion error propagating) lives
  ONLY in the TypeScript core
  ``sidecar/src/connectivity-status.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/ai/connectivity.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (the probe callable / TCP socket, monotonic timing, cache
  state, env values and exception text stay Python single
  truth; only typed facts -- has-probe / outcome-kind /
  truthiness booleans, elapsed/age/max-age float-kind facts,
  host truthiness and the int(port) conversion outcome --
  cross IPC, never a host name, port text, exception text
  or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no online/offline verdict is
  fabricated (a core failure on the default TCP probe path
  propagates, it is not masked as offline).

Space: connectivity is a process-global fact with no Space
of its own, so calls travel under the ``global_legacy``
envelope bucket. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id`` /
``connectivity_status_space_id`` that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``connectivity.status``;
the default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.connection_value import (
    connection_error_parts,
    judged_connection_method,
    judged_connection_params,
    judged_connection_space,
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

METHODS = frozenset({"probe", "cache", "target"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "connectivity-status.ts"
)


class ConnectivityStatusContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ConnectivityStatusRefusalError(ConnectivityStatusContractError):
    """The TS connectivity status core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_connection_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    connect-check: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode;
    garbage reads the global bucket, never repr.
    """
    return judged_connection_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    connect-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_connection_method(method, METHODS)
    if judged_method is None:
        raise ConnectivityStatusContractError(
            "unknown connectivity status method")
    judged_space = judged_connection_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_connection_params(params)
    if judged_params is None:
        raise ConnectivityStatusContractError(
            "connectivity status params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ConnectivityStatusContractError(
            "connectivity status core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = connection_error_parts(
        response.get("error"),
        label="connectivity status core refused")
    if parts["name"] == "ConnectivityStatusCoreError" and parts["reason"]:
        raise ConnectivityStatusRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ConnectivityStatusContractError(
        f"{parts['name']}: {parts['message']}")


class ConnectivityStatusClient:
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
                "connectivity status sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``connectivity.status`` with op = probe/cache/target method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # connect-check: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed, and
        # sidecar exceptions echoed raw. Garbage raises before
        # the call (zero sidecar touch); exceptions keep only
        # the type name, except a typed TS refusal mapped to
        # the envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "connectivity status op has no IPC envelope "
                "without a Space")
        space_id = judged_connection_space(request.get("space_id"))
        method = judged_connection_method(request.get("method"), METHODS)
        params = judged_connection_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "connectivity status op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "connectivity.status",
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
            if match and match.group(1) == "ConnectivityStatusCoreError":
                return {"ok": False, "error": {
                    "name": "ConnectivityStatusCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "connectivity status sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "connectivity status sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ConnectivityStatusClient | None = None


def default_client() -> ConnectivityStatusClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ConnectivityStatusClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_CONNECTIVITY_STATUS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ConnectivityStatusClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ConnectivityStatusClient(node_oneshot_transport(default_ts_core_path()))
