"""Python calling contract for the dual-engine
graph summary judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The graph/summary/memory verdicts (formerly
  ``src/intelligence/graph_summary_memory.py``:
  space gates, cross-Space drop, triple field and
  validity-window classification, sentence scoring
  and cap slice, duplicate grouping and expiry
  listing) live ONLY in the TypeScript core
  ``sidecar/src/graph-summary-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: truthiness/equality/comparison
  booleans, counts, cap decimal text, and opaque
  identity indices for words and normalized entry
  text. Subjects, predicates, objects, sentence
  text, source refs, entry ids/text, Space text
  and exception text never cross IPC and are
  refilled locally by index. Datetime parsing,
  word/number regex and text normalization stay
  Python probes; only their comparison/equality
  facts enter IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: calls are Space-scoped under the caller
true Space envelope; an invalid Space claim
travels under ``global_legacy`` so the TS core
decides the legacy refusal. The TS core refuses a
payload ``space_id`` / ``graph_summary_space_id``
that disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``intel.graph_summary``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only."""


from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.graph_value import (
    judged_graph_method,
    judged_graph_params,
    judged_graph_space,
    summary_error_parts,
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

METHODS = frozenset({"graph_summary"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "graph-summary-judgement.ts"
)


class GraphSummaryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class GraphSummaryRefusalError(GraphSummaryContractError):
    """The TS graph summary core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    graph-check: container space stringified (secret
    included); garbage reads global."""
    return judged_graph_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    graph-check: unhashable/unknown method, bare/secret
    params, container/100k space all judged."""
    judged_method = judged_graph_method(method, METHODS)
    if judged_method is None:
        raise GraphSummaryContractError(
            "unknown graph summary method")
    from src.common.graph_value import (
        judged_graph_envelope_space)
    judged_space = judged_graph_envelope_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_graph_params(params)
    if judged_params is None:
        raise GraphSummaryContractError(
            "graph summary params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise GraphSummaryContractError(
            "graph summary core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = summary_error_parts(response.get("error"))
    if parts["name"] == "GraphSummaryCoreError" and parts["reason"]:
        raise GraphSummaryRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise GraphSummaryContractError(
        f"{parts['name']}: {parts['message']}")


class GraphSummaryClient:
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
                "graph summary sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``intel.graph_summary`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # graph-check: garbage envelope touched sidecar.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "graph summary op has no IPC envelope "
                "without a Space")
        from src.common.graph_value import (
            judged_graph_envelope_space)
        space_id = judged_graph_envelope_space(
            request.get("space_id"))
        method = judged_graph_method(request.get("method"), METHODS)
        params = judged_graph_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "graph summary op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "intel.graph_summary",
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
                    "GraphSummaryCoreError":
                return {"ok": False, "error": {
                    "name": "GraphSummaryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "graph summary sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "graph summary sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: GraphSummaryClient | None = None


def default_client() -> GraphSummaryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = GraphSummaryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_GRAPH_SUMMARY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> GraphSummaryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return GraphSummaryClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: GraphSummaryClient | None = None


def resident_test_client() -> GraphSummaryClient:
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
        f'import {{ dispatchGraphSummary }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchGraphSummary(req);"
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
                    "graph summary resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "graph summary resident test driver closed")
            return json.loads(line)

    _resident_client = GraphSummaryClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    return default_client().call(method, space_id, params)
