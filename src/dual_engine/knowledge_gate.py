"""Python calling contract for the dual-engine knowledge gate core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Gateway knowledge-injection gate judgement (authoritative
  verdict normalization, legacy union signals, score-anomaly veto,
  gateway score gate with qualified filtering, env threshold
  parsing and the zero-threshold escape) lives ONLY in the
  TypeScript core ``sidecar/src/knowledge-gate.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; covered by the repository
  root LICENSE, no enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/gateway/knowledge_context.py``
  was deleted when this contract landed; that module is now the
  adapter over this client (service search, Space scoping, env
  reading, text assembly, citation sources, logging and rendering
  stay Python single truth; only typed facts -- status/reason enum
  code points, score facts with kind tags, marker truthiness
  booleans, env code points and indices -- cross IPC, never the
  query, fragment text, a document id, user text or a credential).
- If no transport is available the caller must fail closed: the
  call raises and no Python fallback decision path runs when the
  core is down -- no injection verdict is fabricated and nothing
  is injected.

Space: gate judgement is process-global judgement over
already-read facts with no Space of its own, so calls travel
under the ``global_legacy`` envelope bucket. The signed
envelope and params space must match, and the TS core refuses
a payload ``space_id`` / ``knowledge_gate_space_id`` that
disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``knowledge.gate``; the default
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

from src.common.knowledge_value import (
    judged_knowledge_method,
    judged_knowledge_params,
    judged_knowledge_space,
    knowledge_error_parts,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    MissingSpaceError,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"config", "gate"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "knowledge-gate.ts"
)


class KnowledgeGateContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class KnowledgeGateRefusalError(KnowledgeGateContractError):
    """The TS knowledge gate core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_knowledge_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    knowledge-check-d: container space stringified (secret
    included) into the envelope and huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_knowledge_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    knowledge-check-d: unhashable method crashed, unknown
    method echoed, bare params crashed, secret params and
    huge space rode. All judged fail-closed, no echo.
    """
    judged_method = judged_knowledge_method(method, METHODS)
    if judged_method is None:
        raise KnowledgeGateContractError(
            "unknown knowledge gate method")
    judged_space = judged_knowledge_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_knowledge_params(params)
    if judged_params is None:
        raise KnowledgeGateContractError(
            "knowledge gate params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise KnowledgeGateContractError(
            "knowledge gate core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = knowledge_error_parts(response.get("error"), "knowledge gate")
    if parts["name"] == "KnowledgeGateCoreError" and parts["reason"]:
        raise KnowledgeGateRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise KnowledgeGateContractError(
        f"{parts['name']}: {parts['message']}")


class KnowledgeGateClient:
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
                "knowledge gate sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``knowledge.gate`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # knowledge-check-d: garbage envelope rode IPC and
        # touched the sidecar; judge first, zero touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "knowledge gate op has no IPC envelope without a Space")
        space_id = judged_knowledge_space(request.get("space_id"))
        method = judged_knowledge_method(request.get("method"), METHODS)
        params = judged_knowledge_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "knowledge gate op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "knowledge.gate",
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
            if match and match.group(1) == "KnowledgeGateCoreError":
                return {"ok": False, "error": {
                    "name": "KnowledgeGateCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "knowledge gate sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "knowledge gate sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: KnowledgeGateClient | None = None


def default_client() -> KnowledgeGateClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = KnowledgeGateClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_KNOWLEDGE_GATE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> KnowledgeGateClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return KnowledgeGateClient(node_oneshot_transport(default_ts_core_path()))
