"""Python calling contract for the dual-engine knowledge abstention core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Relevance-abstention judgement (calibrated profiles, operator
  declaration completeness, env threshold parsing, absolute floor /
  cross-document gap / strong match / lexical rescue / degenerate
  zero-vector decision, reason vocabulary and calibration metadata)
  lives ONLY in the TypeScript core
  ``sidecar/src/knowledge-abstention.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/knowledge/abstention.py`` was deleted when this contract
  landed; that module is now the adapter over this client (env
  shape extraction, embedding, vector/FTS search and hit assembly
  stay Python single truth; chunk ids and scores cross the IPC
  boundary, never chunk content).
- If no transport is available the caller must fail closed: the
  adapter raises and the knowledge search fails loudly -- no
  confident/no_relevant verdict is fabricated and no Python
  fallback decision path runs when the core is down.

Space: knowledge search travels under its bound Space when scoped,
else the existing ``global_legacy`` bucket, mirroring
routines/audit reconcile. The signed envelope and params space
must match, and the TS core refuses a payload ``space_id`` /
``knowledge_space_id`` that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``knowledge.abstention``; the
default client is supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test transport
only."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import os
import re

from src.common.knowledge_value import (
    judged_knowledge_method,
    judged_knowledge_params,
    judged_knowledge_space,
    knowledge_error_parts,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)
from .contract import (
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    GLOBAL_SPACE,
    make_default_client,
    sidecar_core_path,
)

# 公开再导出面：调用方/测试经本模块导入 GLOBAL_SPACE /
# envelope_space_id（见 src/ai、src/intel、
# tests/test_dual_engine_*）；envelope_space_id 本模块判定
# 定义于下，显式登记防误删（见文件尾 _PUBLIC_RE_EXPORTS）。

METHODS = frozenset({
    "resolve_config",
    "config_from_env",
    "identity",
    "assess",
    "status",
})

CORE_PATH = sidecar_core_path("knowledge-abstention.ts")


class KnowledgeAbstentionContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class KnowledgeAbstentionRefusalError(KnowledgeAbstentionContractError, CoreRefusalError):
    """The TS knowledge abstention core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.params = judged_knowledge_params(params) or {}
        super().__init__(reason, message)


_SPEC = CoreContract(
    label="knowledge abstention",
    ipc_method="knowledge.abstention",
    ts_error_name="KnowledgeAbstentionError",
    methods=METHODS,
    contract_error=KnowledgeAbstentionContractError,
    refusal_error=KnowledgeAbstentionRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_KNOWLEDGE_ABSTENTION_TS_CORE",
)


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
        raise KnowledgeAbstentionContractError(
            "unknown knowledge abstention method")
    judged_space = judged_knowledge_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_knowledge_params(params)
    if judged_params is None:
        raise KnowledgeAbstentionContractError(
            "knowledge abstention params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise KnowledgeAbstentionContractError(
            "knowledge abstention core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = knowledge_error_parts(
        response.get("error"), "knowledge abstention")
    if parts["name"] == "KnowledgeAbstentionError" and parts["reason"]:
        raise KnowledgeAbstentionRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise KnowledgeAbstentionContractError(
        f"{parts['name']}: {parts['message']}")


class KnowledgeAbstentionClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "knowledge abstention sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``knowledge.abstention``); garbage envelope raises
    before the call (zero sidecar touch), a TS refusal maps
    back to the envelope, other failures keep only the type
    name. Never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "knowledge abstention op has no IPC envelope "
                "without a Space")
        space_id = judged_knowledge_space(request.get("space_id"))
        method = judged_knowledge_method(request.get("method"), METHODS)
        params = judged_knowledge_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "knowledge abstention op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "knowledge.abstention",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == "KnowledgeAbstentionError":
                return {"ok": False, "error": {
                    "name": "KnowledgeAbstentionError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "knowledge abstention sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "knowledge abstention sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: KnowledgeAbstentionClient | None = None


def default_client() -> KnowledgeAbstentionClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, KnowledgeAbstentionClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    override = (os.environ.get(_SPEC.env_var) or "").strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> KnowledgeAbstentionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return KnowledgeAbstentionClient(
        node_oneshot_transport(default_ts_core_path()))


_PUBLIC_RE_EXPORTS = (GLOBAL_SPACE, envelope_space_id)
