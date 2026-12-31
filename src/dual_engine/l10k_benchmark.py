"""Python calling contract for the dual-engine l10k benchmark core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- L10K judgement (register validation, record anti-cheat
  verdict order, VHL ratio, baseline aggregation with
  main/held-out isolation) lives ONLY in the TypeScript core
  ``sidecar/src/l10k-benchmark.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/l10k.py`` was deleted when this contract landed;
  that module is now the adapter over this client (the
  registry state, audit trail and id allocation stay Python
  single truth; only level codes, flags and numeric facts
  cross IPC, never a task name, an id, user content or a
  credential).
- If no transport is available the caller must fail closed: the
  adapter raises -- no verdict is fabricated and no Python
  fallback decision path runs when the core is down.

Space: l10k callers are global judgements with no Space of
their own, so calls travel under the existing ``global_legacy``
bucket, mirroring the other judgement cores. The signed envelope
and params space must match, and the TS core refuses a payload
``space_id`` / ``l10k_benchmark_space_id`` that disagrees. The
bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``l10k.benchmark``; the default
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

METHODS = frozenset({"register", "record", "vhl", "baseline"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "l10k-benchmark.ts"
)


class L10kBenchmarkContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class L10kBenchmarkRefusalError(L10kBenchmarkContractError):
    """The TS l10k benchmark core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit real space, else global bucket."""
    from src.common.benchmark_value import judged_l10k_space
    return judged_l10k_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.benchmark_value import (
        judged_l10k_method, judged_l10k_params, judged_l10k_space)
    judged_method = judged_l10k_method(method, METHODS)
    if judged_method is None:
        raise L10kBenchmarkContractError("unknown l10k benchmark method")
    judged_params = judged_l10k_params(params)
    if judged_params is None:
        raise L10kBenchmarkContractError(
            "l10k benchmark params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_l10k_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.benchmark_value import l10k_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = l10k_error_parts(error)
    if parts["name"] == "L10kBenchmarkCoreError" and parts["reason"]:
        raise L10kBenchmarkRefusalError(parts["reason"], parts["message"])
    raise L10kBenchmarkContractError(
        f"{parts['name']}: {parts['message']}")


class L10kBenchmarkClient:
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
                "l10k benchmark sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``l10k.benchmark`` with op = l10k method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.benchmark_value import (
            judged_l10k_method, judged_l10k_params, judged_l10k_space,
            l10k_error_parts)
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "l10k benchmark op has no IPC envelope without a Space")
        space_id = judged_l10k_space(request.get("space_id"))
        op = judged_l10k_method(request.get("method"), METHODS)
        payload = judged_l10k_params(request.get("params"))
        if not space_id or op is None or payload is None:
            raise SidecarUnavailableError(
                "l10k benchmark op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "l10k.benchmark",
                {"space_id": space_id, "op": op, "payload": payload},
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "L10kBenchmarkCoreError":
                parts = l10k_error_parts({
                    "name": "L10kBenchmarkCoreError",
                    "reason": match.group(2), "message": match.group(3)})
                return {"ok": False, "error": {
                    "name": parts["name"], "reason": parts["reason"],
                    "message": parts["message"]}}
            raise SidecarUnavailableError(
                "l10k benchmark sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "l10k benchmark sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: L10kBenchmarkClient | None = None


def default_client() -> L10kBenchmarkClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    l10k call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = L10kBenchmarkClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_L10K_BENCHMARK_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> L10kBenchmarkClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return L10kBenchmarkClient(node_oneshot_transport(default_ts_core_path()))
