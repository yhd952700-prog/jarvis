"""Python calling contract for the dual-engine
task priority judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Task priority judgement (normalize None/bool gate
  and the two strict error shapes, numeric tiers
  >=9/7/4, text four tiers plus urgent/normal
  aliases, effective base fallback to medium,
  created truthiness gate, now source selection,
  float conversion order, max(0, wait) clamp, 4h
  aging floor-division promotion capped at
  critical, sort key negated rank / epoch-or-inf /
  tie selection) lives ONLY in the TypeScript core
  ``sidecar/src/task-priority-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/common/task_priority.py`` was deleted when
  this contract landed; that call site is now a
  thin adapter executing the TS phase steps and
  extracting typed facts (kind, conversion
  outcomes, truthiness probes, numeric facts,
  normalized priority word). The exported constants
  stay Python data; the SQL ordering mirrors in
  task_ledger / local_scheduler stay data-plane
  ordering; the tie id text and the raw value repr
  never cross and are refilled locally, and a probe
  exception is re-raised locally from the source
  the TS core selects in the old evaluation order.
- If no transport is available the caller must
  fail closed: the call raises and no Python
  fallback decision path runs when the core is
  down -- no priority verdict is fabricated.

Space: task priority judgement travels under the
global_legacy envelope (priority tiers are
owner-global; no Space data crosses). The signed
envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``task_priority_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``task.priority``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit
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

METHODS = frozenset({
    "normalize",
    "normalize_strict",
    "effective",
    "sort_key",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "task-priority-judgement.ts"
)


class TaskPriorityContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class TaskPriorityRefusalError(TaskPriorityContractError):
    """The TS task_priority core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.task_value import task_contract_space
    return task_contract_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.task_value import (
        task_contract_method, task_contract_params)
    judged_method = task_contract_method(method, METHODS)
    if judged_method is None:
        raise TaskPriorityContractError(
            "unknown task_priority method")
    judged_params = task_contract_params(params)
    if judged_params is None:
        raise TaskPriorityContractError(
            "task_priority params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.task_value import (
        task_contract_error_parts, task_contract_params, task_mapping)
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = task_contract_error_parts(
        error, "task_priority core refused")
    if parts["name"] == "TaskPriorityCoreError" and parts["reason"]:
        raise TaskPriorityRefusalError(
            parts["reason"], parts["message"],
            task_contract_params(task_mapping(error).get("params")) or {})
    raise TaskPriorityContractError(
        f"{parts['name']}: {parts['message']}")


class TaskPriorityClient:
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
                "task_priority sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``task.priority`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.task_value import (
            task_contract_error_parts, task_contract_method,
            task_contract_params, task_contract_space)
        space_id = task_contract_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "task_priority op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "task.priority",
                {
                    "space_id": space_id,
                    "op": task_contract_method(
                        request.get("method"), METHODS) or "",
                    "payload": task_contract_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "TaskPriorityCoreError":
                return {"ok": False, "error": task_contract_error_parts({
                    "name": "TaskPriorityCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "task_priority core refused")}
            raise SidecarUnavailableError(
                "task_priority sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "task_priority sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: TaskPriorityClient | None = None


def default_client() -> TaskPriorityClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = TaskPriorityClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_TASK_PRIORITY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> TaskPriorityClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return TaskPriorityClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: TaskPriorityClient | None = None


def resident_test_client() -> TaskPriorityClient:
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
        f'import {{ dispatchTaskPriority }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchTaskPriority(req);"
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
                    "task_priority resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "task_priority resident test driver closed")
            return json.loads(line)

    _resident_client = TaskPriorityClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    from src.common.task_value import task_contract_params
    judged = task_contract_params(params)
    if judged is None:
        raise TaskPriorityContractError(
            "task_priority params must be a mapping")
    return default_client().call(method, GLOBAL_SPACE, judged)
