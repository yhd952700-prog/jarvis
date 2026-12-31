"""Python calling contract for the dual-engine
knowledge chunk judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Knowledge chunk judgement (fixed-window offsets
  with overlap normalisation, sentence-boundary
  grouping, heading hierarchy stack, paragraph /
  table / code block division, grouping size cap,
  overlong hard cut, short parent-body merge, and
  cross-page sentence stitching) lives ONLY in the
  TypeScript core
  ``sidecar/src/knowledge-chunk-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/knowledge/chunker.py`` was deleted when
  this contract landed; that call site is now a
  thin adapter extracting typed facts (lengths,
  line-prefix probes, heading character-class
  strings, equality tokens, suffix character
  classes). Document text and heading titles never
  cross IPC; chunk bodies and titles are refilled
  locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  chunk verdict is fabricated and nothing is
  ingested.

Space: knowledge chunk judgement travels under the
global_legacy envelope (ingest chunking is
owner-global at this seam). The signed envelope and
params space must match, and the TS core refuses a
payload ``space_id`` / ``knowledge_chunk_space_id``
that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``knowledge.chunk``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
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

METHODS = frozenset({
    "text", "sentences", "structured_blocks",
    "structured_group", "structured_merge", "paged",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "knowledge-chunk-judgement.ts"
)


class KnowledgeChunkContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class KnowledgeChunkRefusalError(KnowledgeChunkContractError):
    """The TS knowledge chunk core refused; ``reason`` is readable."""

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
        raise KnowledgeChunkContractError(
            "unknown knowledge chunk method")
    judged_space = judged_knowledge_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_knowledge_params(params)
    if judged_params is None:
        raise KnowledgeChunkContractError(
            "knowledge chunk params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise KnowledgeChunkContractError(
            "knowledge chunk core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = knowledge_error_parts(response.get("error"), "knowledge chunk")
    if parts["name"] == "KnowledgeChunkCoreError" and parts["reason"]:
        raise KnowledgeChunkRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise KnowledgeChunkContractError(
        f"{parts['name']}: {parts['message']}")


class KnowledgeChunkClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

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
                "knowledge chunk sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``knowledge.chunk`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # knowledge-check-d: garbage envelope rode IPC and
        # touched the sidecar; judge first, zero touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "knowledge chunk op has no IPC envelope without a Space")
        space_id = judged_knowledge_space(request.get("space_id"))
        method = judged_knowledge_method(request.get("method"), METHODS)
        params = judged_knowledge_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "knowledge chunk op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "knowledge.chunk",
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
            if match and match.group(1) == \
                    "KnowledgeChunkCoreError":
                return {"ok": False, "error": {
                    "name": "KnowledgeChunkCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "knowledge chunk sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "knowledge chunk sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: KnowledgeChunkClient | None = None


def default_client() -> KnowledgeChunkClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = KnowledgeChunkClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_KNOWLEDGE_CHUNK_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> KnowledgeChunkClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return KnowledgeChunkClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: KnowledgeChunkClient | None = None


def resident_test_client() -> KnowledgeChunkClient:
    """Explicit resident test transport against the in-repo
    TS core: one Node driver process per Python process,
    JSON lines in/out. Production uses the supervised
    sidecar transport."""
    global _resident_client
    if _resident_client is not None:
        return _resident_client
    import atexit
    import json
    import subprocess
    import threading

    core_uri = default_ts_core_path().as_uri()
    driver = (
        'import { createInterface } from "node:readline";'
        f'import {{ dispatchKnowledgeChunk }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchKnowledgeChunk(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason } }) + '\\n');"
        "  }"
        "}"
    )
    node = os.environ.get("JARVIS_NODE_BIN") or "node"
    proc = subprocess.Popen(
        [node, "--input-type=module", "-e", driver],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    atexit.register(proc.terminate)
    lock = threading.Lock()

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        with lock:
            if proc.poll() is not None or proc.stdin is None \
                    or proc.stdout is None:
                raise SidecarUnavailableError(
                    "knowledge chunk resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "knowledge chunk resident test driver closed")
            return json.loads(line)

    _resident_client = KnowledgeChunkClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, envelope_space_id(space_id), params)
