"""Python calling contract for the dual-engine
LLM eval validation judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- LLM eval score/record validation judgement
  (metric five-class whitelist, output string gate,
  reference required for equals/contains/
  levenshtein, opik import gate before the
  regex-pattern gate, score failure wrap,
  finite-value gate, result name fallback, record
  space non-empty, dataset/model/actor 128-char
  record-field cuts) lives ONLY in the TypeScript
  core ``sidecar/src/llm-evaluation-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/evaluation/llm_eval.py`` (score_local /
  _metric_instance / record_score) was deleted
  when this contract landed; that call site is now
  a thin adapter extracting typed facts
  (conversion/equality probe outcomes, type flags,
  import outcome, finite probes, lengths). The
  Opik heuristic metric computation (mature
  delegation), ledger storage, timestamps, and
  the eval summary Space-scoped SQL read stay
  Python data plane; metric/output/reference/
  regex/result and record-field text never crosses
  IPC and is refilled locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  score verdict is fabricated.

Space: record judgement travels under the record's
own Space envelope (empty space travels under
global_legacy so the core itself judges the
rejection); a bare score_local call has no Space of
its own and travels under global_legacy. The signed
envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``llm_eval_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``evaluation.llm_eval``; the default client is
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

METHODS = frozenset({
    "validate",
    "finalize",
    "require_space",
    "record_fields",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "llm-evaluation-judgement.ts"
)


class LlmEvalContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class LlmEvalRefusalError(LlmEvalContractError):
    """The TS llm eval core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        from src.common.eval_value import judged_eval_params
        self.reason = reason
        self.params = judged_eval_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.eval_value import judged_eval_space
    return judged_eval_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.eval_value import (
        judged_eval_method, judged_eval_params)
    judged_method = judged_eval_method(method, METHODS)
    if judged_method is None:
        raise LlmEvalContractError("unknown llm eval method")
    judged_params = judged_eval_params(params)
    if judged_params is None:
        raise LlmEvalContractError(
            "llm eval params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.eval_value import eval_error_parts
    if isinstance(response, Mapping) \
            and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") \
        if isinstance(response, Mapping) else None
    parts = eval_error_parts(error)
    if parts["name"] == "LlmEvalCoreError" and parts["reason"]:
        raise LlmEvalRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise LlmEvalContractError(
        f"{parts['name']}: {parts['message']}")


class LlmEvalClient:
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
                "llm eval sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``evaluation.llm_eval`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.eval_value import (
            eval_error_parts, judged_eval_method,
            judged_eval_params, judged_eval_space)
        space_id = judged_eval_space(
            request.get("space_id")) \
            if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "llm eval op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "evaluation.llm_eval",
                {
                    "space_id": space_id,
                    "op": judged_eval_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_eval_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "LlmEvalCoreError":
                return {"ok": False, "error": eval_error_parts({
                    "name": "LlmEvalCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})}
            raise SidecarUnavailableError(
                "llm eval sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "llm eval sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: LlmEvalClient | None = None


def default_client() -> LlmEvalClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = LlmEvalClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_LLM_EVAL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> LlmEvalClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return LlmEvalClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: LlmEvalClient | None = None


def resident_test_client() -> LlmEvalClient:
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
        f'import {{ dispatchLlmEval }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchLlmEval(req);"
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
                    "llm eval resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "llm eval resident test driver closed")
            return json.loads(line)

    _resident_client = LlmEvalClient(transport)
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
