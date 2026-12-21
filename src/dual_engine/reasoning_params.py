"""Python calling contract for the dual-engine reasoning params core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Reasoning-depth parameter judgement (only the exact
  "hard" route grade carries params; per-provider
  model-family support and parameter mapping for
  OpenAI / Anthropic / Google / DeepSeek / Moonshot /
  Ollama; the compact ledger label) lives ONLY in the
  TypeScript core ``sidecar/src/reasoning-params.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/ai/reasoning_params.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (the provider classes, request-body
  construction and usage accounting stay Python single
  truth; only typed facts -- the str(value or "") forms
  of provider / model / grade, public vendor catalogue
  metadata -- cross IPC, never user content, a principal
  name or a credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no params/label verdict is
  fabricated.

Space: reasoning params are process-global catalogue
judgement with no Space of their own, so calls travel
under the ``global_legacy`` envelope bucket. The signed
envelope and params space must match, and the TS core
refuses a payload ``space_id`` /
``reasoning_params_space_id`` that disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``reasoning.params``;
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

METHODS = frozenset({"params", "label"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "reasoning-params.ts"
)


class ReasoningParamsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ReasoningParamsRefusalError(ReasoningParamsContractError):
    """The TS reasoning params core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise ReasoningParamsContractError(
            f"unknown reasoning params method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or "reasoning params core refused")
    reason = error.get("reason")
    if name == "ReasoningParamsCoreError" and isinstance(reason, str) and reason:
        raise ReasoningParamsRefusalError(reason, message)
    raise ReasoningParamsContractError(f"{name}: {message}")


class ReasoningParamsClient:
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
                f"reasoning params sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``reasoning.params`` with op = params/label method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "reasoning params op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "reasoning.params",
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
            if match and match.group(1) == "ReasoningParamsCoreError":
                return {"ok": False, "error": {
                    "name": "ReasoningParamsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"reasoning params sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ReasoningParamsClient | None = None


def default_client() -> ReasoningParamsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ReasoningParamsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_REASONING_PARAMS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ReasoningParamsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ReasoningParamsClient(node_oneshot_transport(default_ts_core_path()))
