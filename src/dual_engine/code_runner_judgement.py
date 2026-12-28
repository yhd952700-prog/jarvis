"""Python calling contract for the dual-engine
code-runner judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Code-runner judgement (timeout clamp selection
  evaluated twice, backend availability gate and
  reason fallback form, execution outcome dispatch
  with message fallback form, result form
  selection) lives ONLY in the TypeScript core
  ``sidecar/src/code-runner-judgement.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module deliberately
  does NOT reimplement any of those rules -- the former
  Python judgement in ``CodeRunnerTool._execute``
  (``src/ai/tools/builtin.py``) was deleted when this
  contract landed; that call site is now a thin adapter
  probing in the old order and extracting typed facts
  (probe booleans, exact integer facts, probe error
  sources). The code, the Space id and the output
  text never cross and
  the error text is refilled locally, and a probe
  exception is re-raised locally from the source the
  TS core selects in the old evaluation order.
  Sandbox execution stays Python data plane.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  code-runner verdict is fabricated.

Space: code-runner judgement travels under the
global_legacy envelope (tool operation rules are
owner-global; no Space data crosses). The signed
envelope and params space must match, and the TS core
refuses a payload ``space_id`` /
``code_runner_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``code.runner``; the default client is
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

from src.common.runner_value import (
    judged_runner_method,
    judged_runner_params,
    judged_runner_space,
    runner_error_parts,
    runner_verdict_or_none,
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

METHODS = frozenset({"code_runner_judgement"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "code-runner-judgement.ts"
)


class CodeRunnerContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CodeRunnerRefusalError(CodeRunnerContractError):
    """The TS code runner core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_runner_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    runner-check: a container space stringified (secret
    fields included) into the envelope and a huge space
    rode; garbage now reads the global bucket."""
    return judged_runner_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    runner-check: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret
    params rode, huge space rode. All judged fail-closed,
    nothing echoes."""
    judged_method = judged_runner_method(method, METHODS)
    if judged_method is None:
        raise CodeRunnerContractError(
            "unknown code runner method")
    judged_space = judged_runner_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_runner_params(params)
    if judged_params is None:
        raise CodeRunnerContractError(
            "code runner params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # runner-check-d: evil dict get hooks fabricated ok.
    if type(response) is not dict:
        raise CodeRunnerContractError(
            "code runner core refused: malformed response")
    if dict.get(response, "ok") is True:
        return dict.get(response, "result")
    parts = runner_error_parts(dict.get(response, "error"))
    if parts["name"] == "CodeRunnerCoreError" \
            and parts["reason"]:
        raise CodeRunnerRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise CodeRunnerContractError(
        f"{parts['name']}: {parts['message']}")


class CodeRunnerClient:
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
                "code runner sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``code.runner`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # runner-check: garbage envelope fields rode IPC
        # construction (secret included), a non-mapping
        # outcome crashed, sidecar exceptions echoed raw.
        # Garbage raises before the call (zero sidecar
        # touch); exceptions keep only the type name, typed
        # TS refusal maps to envelope.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "code runner op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_runner_space(dict.get(request, "space_id"))
        method = judged_runner_method(
            dict.get(request, "method"), METHODS)
        params = judged_runner_params(dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "code runner op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "code.runner",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            # Stored field only: a message property hook
            # must not run or echo; secret text is
            # neutralised by runner_error_parts downstream.
            stored = vars(exc).get("message")
            message = stored if type(stored) is str else str(exc)
            if len(message) > 1024:
                message = ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "CodeRunnerCoreError":
                parts = runner_error_parts({
                    "name": "CodeRunnerCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})
                return {"ok": False, "error": {
                    "name": "CodeRunnerCoreError",
                    "reason": parts["reason"],
                    "message": parts["message"]}}
            raise SidecarUnavailableError(
                "code runner sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) is not dict \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "code runner sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: CodeRunnerClient | None = None


def default_client() -> CodeRunnerClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = CodeRunnerClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CODE_RUNNER_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> CodeRunnerClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return CodeRunnerClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: CodeRunnerClient | None = None


def resident_test_client() -> CodeRunnerClient:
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
        f'import {{ dispatchCodeRunner }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchCodeRunner(req);"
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
                    "code runner resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "code runner resident test driver closed")
            return json.loads(line)

    _resident_client = CodeRunnerClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_runner_params(params)
    if judged_params is None:
        raise CodeRunnerContractError(
            "code runner params must be a mapping")
    verdict = runner_verdict_or_none(
        default_client().call(
            method, GLOBAL_SPACE, judged_params),
        judged_params)
    if verdict is None:
        raise CodeRunnerContractError(
            "code runner core refused: malformed verdict")
    return verdict
