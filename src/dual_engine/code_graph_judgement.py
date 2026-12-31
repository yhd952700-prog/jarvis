"""Python calling contract for the dual-engine
code graph judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Code graph judgement (space non-empty gate,
  status built/available/count inclusion, not-built
  load gate, concept non-empty gate, node dedupe
  by id with last node at first position, label/id
  substring match selection, link source/target
  selection, callers calls-relation + target
  filter, build preflight root -> executable ->
  space order and success/fallback/failure outcome)
  lives ONLY in the TypeScript core
  ``sidecar/src/code-graph-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/code_graph.py`` (status / explain /
  callers / build gates) was deleted when this
  contract landed; that call site is now a thin
  adapter extracting typed facts (truthiness /
  conversion / lookup / hash / contains /
  membership / relation equality probe outcomes,
  id equality codes, counts, file-existence and
  process outcome facts). The Graphify CLI build
  (mature delegation) and subprocess, graph.json
  read and JSON parse, Space directory hash, meta
  persistence, and fallback move stay Python data
  plane; concept / node label and id / link / root
  / path text never crosses IPC and is refilled
  locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  graph verdict is fabricated.

Space: judgement travels under the call's own
Space envelope (empty space travels under
global_legacy so the core itself judges the
rejection). The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``code_graph_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``code.graph``; the default client is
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

from src.common.graph_value import (
    graph_error_parts,
    judged_graph_method,
    judged_graph_params,
    judged_graph_space,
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

METHODS = frozenset({
    "space_gate",
    "load_gate",
    "concept_gate",
    "nodes_dedupe",
    "match_select",
    "link_select",
    "callers_filter",
    "status_finalize",
    "build_preflight",
    "build_outcome",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "code-graph-judgement.ts"
)


class CodeGraphContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CodeGraphRefusalError(CodeGraphContractError):
    """The TS code graph core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    dedupe-check: container space stringified (secret
    included); garbage reads global."""
    return judged_graph_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    dedupe-check: unhashable/unknown method, bare/secret
    params, container/100k space all judged."""
    judged_method = judged_graph_method(method, METHODS)
    if judged_method is None:
        raise CodeGraphContractError("unknown code graph method")
    from src.common.graph_value import (
        judged_graph_envelope_space)
    judged_space = judged_graph_envelope_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_graph_params(params)
    if judged_params is None:
        raise CodeGraphContractError(
            "code graph params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise CodeGraphContractError(
            "code graph core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = graph_error_parts(response.get("error"))
    if parts["name"] == "CodeGraphCoreError" and parts["reason"]:
        raise CodeGraphRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise CodeGraphContractError(
        f"{parts['name']}: {parts['message']}")


class CodeGraphClient:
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
                "code graph sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``code.graph`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # dedupe-check: garbage envelope touched sidecar.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "code graph op has no IPC envelope without a Space")
        from src.common.graph_value import (
            judged_graph_envelope_space)
        space_id = judged_graph_envelope_space(
            request.get("space_id"))
        method = judged_graph_method(request.get("method"), METHODS)
        params = judged_graph_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "code graph op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "code.graph",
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
                    "CodeGraphCoreError":
                return {"ok": False, "error": {
                    "name": "CodeGraphCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "code graph sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "code graph sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: CodeGraphClient | None = None


def default_client() -> CodeGraphClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = CodeGraphClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CODE_GRAPH_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> CodeGraphClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return CodeGraphClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: CodeGraphClient | None = None


def resident_test_client() -> CodeGraphClient:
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
        f'import {{ dispatchCodeGraph }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchCodeGraph(req);"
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
                    "code graph resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "code graph resident test driver closed")
            return json.loads(line)

    _resident_client = CodeGraphClient(transport)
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
