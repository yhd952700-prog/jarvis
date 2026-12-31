"""Python calling contract for the dual-engine benchmark judgement core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- CLI benchmark judgement (list type/status filtering,
  started_at descending stable order and pagination
  slicing, compare missing order / empty error / best /
  fastest / winner, report type filtering with average
  and per-type aggregation, baseline presence) lives
  ONLY in the TypeScript core
  ``sidecar/src/benchmark-judgement.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/cli/benchmark_commands.py`` was deleted when this
  contract landed; that module is now the adapter over this
  client (run registry, baseline mutation, timestamps and
  rendering stay Python single truth; only typed facts --
  type/status enum strings, score/duration numbers,
  started_at code points, presence booleans and indices --
  cross IPC, never a run id, a name, metrics, a
  description, user text or a credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no benchmark verdict is fabricated.

Space: benchmark judgement is process-global judgement over
already-read facts with no Space of its own, so calls
travel under the ``global_legacy`` envelope bucket. The
signed envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``benchmark_judgement_space_id`` that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``benchmark.judgement``;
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

METHODS = frozenset({"list", "compare", "report", "baseline"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "benchmark-judgement.ts"
)


class BenchmarkJudgementContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BenchmarkJudgementRefusalError(BenchmarkJudgementContractError):
    """The TS benchmark judgement core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit real space, else global; garbage refuses."""
    from src.common.benchmark_value import envelope_space
    space = envelope_space(space_id, GLOBAL_SPACE)
    if space is None:
        raise BenchmarkJudgementContractError(
            "benchmark judgement space must be real text")
    return space


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.benchmark_value import method as _judged_method
    from src.common.benchmark_value import params as _judged_params
    judged_method = _judged_method(method, METHODS)
    if judged_method is None:
        raise BenchmarkJudgementContractError(
            "unknown benchmark judgement method")
    judged_params = _judged_params(params)
    if judged_params is None:
        raise BenchmarkJudgementContractError(
            "benchmark judgement params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(envelope_space_id(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.benchmark_value import error_parts
    parts = error_parts(response)
    if parts is None:
        return response.get("result")  # type: ignore[union-attr]
    name, message, reason = parts
    if name == "BenchmarkJudgementCoreError" and reason:
        raise BenchmarkJudgementRefusalError(reason, message)
    raise BenchmarkJudgementContractError(f"{name}: {message}")


class BenchmarkJudgementClient:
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
                "benchmark judgement sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``benchmark.judgement`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.benchmark_value import (
            envelope_space as _judged_space,
            error_parts as _error_parts,
            method as _judged_method, params as _judged_params)
        space_id = _judged_space(
            request.get("space_id"), "") \
            if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "benchmark judgement op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "benchmark.judgement",
                {
                    "space_id": space_id,
                    "op": _judged_method(
                        request.get("method"), METHODS) or "",
                    "payload": _judged_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "BenchmarkJudgementCoreError":
                _parts = _error_parts({"ok": False, "error": {
                    "name": "BenchmarkJudgementCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}})
                _name, _message, _reason = _parts
                return {"ok": False, "error": {
                    "name": _name, "reason": _reason,
                    "message": _message}}
            raise SidecarUnavailableError(
                "benchmark judgement sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "benchmark judgement sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: BenchmarkJudgementClient | None = None


def default_client() -> BenchmarkJudgementClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = BenchmarkJudgementClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_BENCHMARK_JUDGEMENT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> BenchmarkJudgementClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return BenchmarkJudgementClient(node_oneshot_transport(default_ts_core_path()))
