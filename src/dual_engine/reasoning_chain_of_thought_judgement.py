"""Python calling contract for the dual-engine
chain-of-thought reasoning judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The chain-of-thought verdicts (formerly in
  ``src/ai/reasoning/chain_of_thought.py``
  ChainOfThought: confidence clamping,
  strategy/metadata picks, premise membership
  first-error, correction target gate, finalize
  default premise filtering and confidence
  picks with contradiction discount,
  contradiction severity, type-weighted
  auto-confidence, steps-by-type selection and
  trace premise numbering)
  live ONLY in the TypeScript core
  ``sidecar/src/reasoning-chain-of-thought-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement was deleted when this
  contract landed; the call site is now a thin
  adapter probing only (list copy, dict
  membership, lower(), substring and overlap
  counts, equality, truthiness, formatting) and
  extracting typed facts only. Content, premise
  and step-id text never cross IPC; the adapter
  refills the exact old values locally per verdict.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: chain-of-thought reasoning is not bound to a
Space, so calls travel under the ``global_legacy``
envelope; the TS core refuses a payload
``space_id`` / ``reasoning_space_id`` that disagrees
with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``reasoning.chain_of_thought``; the default client is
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
    "create_step", "inference_strategy",
    "validate_premises", "correction_target",
    "finalize_premises", "auto_confidence",
    "detect_contradictions", "finalize_overall",
    "steps_by_type", "trace_plan",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "reasoning-chain-of-thought-judgement.ts"
)


class ReasoningChainOfThoughtContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ReasoningChainOfThoughtRefusalError(ReasoningChainOfThoughtContractError):
    """The TS reasoning chain-of-thought core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        from src.common.trace_value import judged_trace_params
        self.reason = reason
        self.params = judged_trace_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.trace_value import judged_trace_space
    return judged_trace_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.trace_value import (
        judged_trace_method, judged_trace_params)
    judged_method = judged_trace_method(method, METHODS)
    if judged_method is None:
        raise ReasoningChainOfThoughtContractError(
            "unknown reasoning chain-of-thought method")
    judged_params = judged_trace_params(params)
    if judged_params is None:
        raise ReasoningChainOfThoughtContractError(
            "reasoning chain-of-thought params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.trace_value import trace_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = trace_error_parts(
        error, "reasoning chain-of-thought core refused")
    if parts["name"] == "ReasoningChainOfThoughtCoreError" \
            and parts["reason"]:
        raise ReasoningChainOfThoughtRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ReasoningChainOfThoughtContractError(
        f"{parts['name']}: {parts['message']}")


class ReasoningChainOfThoughtClient:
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
                "reasoning chain-of-thought sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``reasoning.chain_of_thought`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.trace_value import (
            judged_trace_method, judged_trace_params,
            judged_trace_space, trace_error_parts)
        space_id = judged_trace_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "reasoning chain-of-thought op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "reasoning.chain_of_thought",
                {
                    "space_id": space_id,
                    "op": judged_trace_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_trace_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "ReasoningChainOfThoughtCoreError":
                return {"ok": False, "error": trace_error_parts({
                    "name": "ReasoningChainOfThoughtCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "reasoning chain-of-thought core refused")}
            raise SidecarUnavailableError(
                "reasoning chain-of-thought sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "reasoning chain-of-thought sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ReasoningChainOfThoughtClient | None = None


def default_client() -> ReasoningChainOfThoughtClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ReasoningChainOfThoughtClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_REASONING_CHAIN_OF_THOUGHT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ReasoningChainOfThoughtClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ReasoningChainOfThoughtClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ReasoningChainOfThoughtClient | None = None


def resident_test_client() -> ReasoningChainOfThoughtClient:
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
        f'import {{ dispatchReasoningChainOfThought }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchReasoningChainOfThought(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason, params: error.params } }) + '\\n');"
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
                    "reasoning chain-of-thought resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "reasoning chain-of-thought resident test driver closed")
            return json.loads(line)

    _resident_client = ReasoningChainOfThoughtClient(transport)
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
