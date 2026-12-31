"""Python calling contract for the dual-engine
intel evaluate-plan judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The evaluate-plan verdicts (formerly in
  ``src/intelligence/evaluate_plan.py``:
  eval_verdict deterministic-check verdict and
  failed-check selection with judge score as
  signal only, plan_validate sensitive-step /
  unknown-dependency / resource-over-cap /
  dependency-cycle problems in legacy order,
  topological order and valid flag,
  clarification_policy action selection, and
  conflict_scan sorted conflict groups, newest
  source suggestion and auto_resolved always
  False) live ONLY in the TypeScript core
  ``sidecar/src/intel-evaluate-plan-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement in
  ``src/intelligence/evaluate_plan.py`` was deleted
  when this contract landed; that call site is now
  a thin adapter probing in the old order and
  extracting typed facts only (outcome enums,
  numeric values, comparison/truthiness booleans,
  probe error stages, codepoints, indices). Space,
  check/step/record text, resource names and
  exception text never cross IPC; values and error
  text are rendered locally, and _common coercions,
  repr/grouping and arithmetic and equality/ordering
  comparisons stay in Python as the data plane.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  evaluate-plan verdict is fabricated either way.

Space: calls travel under the caller's real Space
envelope (the judgement is Space-scoped; the
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``intel_evaluate_plan_space_id`` that disagrees).
An invalid Space claim travels under the
``global_legacy`` bucket so the TS core, not a
local copy, refuses it with the legacy error.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``intel.evaluate_plan``; the default client is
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

METHODS = frozenset({"eval_verdict", "plan_validate",
                     "clarification_policy", "conflict_scan"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "intel-evaluate-plan-judgement.ts"
)


__all__ = ["GLOBAL_SPACE", "METHODS",
           "IntelEvaluatePlanContractError",
           "IntelEvaluatePlanRefusalError",
           "SidecarUnavailableError", "envelope_space_id",
           "build_request", "unwrap_response",
           "IntelEvaluatePlanClient", "sidecar_transport",
           "default_client", "default_ts_core_path",
           "oneshot_client", "resident_test_client", "judge"]


class IntelEvaluatePlanContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class IntelEvaluatePlanRefusalError(IntelEvaluatePlanContractError):
    """The TS intel evaluate-plan core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit judged space, else global bucket.

    Container/overlong garbage reads the global bucket, never a
    str() repr (secrets included) into the IPC envelope."""
    from src.common.planner_value import judged_planner_space
    return judged_planner_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.planner_value import (
        judged_planner_method, judged_planner_params)
    judged_method = judged_planner_method(method, METHODS)
    if judged_method is None:
        raise IntelEvaluatePlanContractError(
            "unknown intel evaluate-plan method")
    judged_params = judged_planner_params(params)
    if judged_params is None:
        raise IntelEvaluatePlanContractError(
            "intel evaluate-plan params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.planner_value import planner_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = planner_error_parts(
        error, "intel evaluate-plan core refused")
    if parts["name"] == "IntelEvaluatePlanCoreError" and parts["reason"]:
        raise IntelEvaluatePlanRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise IntelEvaluatePlanContractError(
        f"{parts['name']}: {parts['message']}")


class IntelEvaluatePlanClient:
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
                "intel evaluate-plan sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``intel.evaluate_plan`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.planner_value import (
            judged_planner_method, judged_planner_params,
            judged_planner_space, planner_error_parts)
        space_id = judged_planner_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "intel evaluate-plan op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "intel.evaluate_plan",
                {
                    "space_id": space_id,
                    "op": judged_planner_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_planner_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "IntelEvaluatePlanCoreError":
                parts = planner_error_parts({
                    "name": "IntelEvaluatePlanCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "intel evaluate-plan core refused")
                return {"ok": False, "error": parts}
            raise SidecarUnavailableError(
                "intel evaluate-plan sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "intel evaluate-plan sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: IntelEvaluatePlanClient | None = None


def default_client() -> IntelEvaluatePlanClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = IntelEvaluatePlanClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_INTEL_EVALUATE_PLAN_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> IntelEvaluatePlanClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return IntelEvaluatePlanClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: IntelEvaluatePlanClient | None = None


def resident_test_client() -> IntelEvaluatePlanClient:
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
        f'import {{ dispatchIntelEvaluatePlan }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchIntelEvaluatePlan(req);"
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
                    "intel evaluate-plan resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "intel evaluate-plan resident test driver closed")
            return json.loads(line)

    _resident_client = IntelEvaluatePlanClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    caller's Space envelope (``global_legacy`` only
    for an invalid Space claim the core must
    refuse). Fail closed; no verdict is fabricated
    locally."""
    from src.common.planner_value import judged_planner_params
    judged_params = judged_planner_params(params)
    if judged_params is None:
        raise IntelEvaluatePlanContractError(
            "intel evaluate-plan params must be a mapping")
    return default_client().call(method, space_id, judged_params)
