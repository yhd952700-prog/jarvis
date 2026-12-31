"""Python calling contract for the dual-engine
scenario validation judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Scenario simulation input validation
  (trials/seed/deadline header checks, options
  shape, each option name/numeric fields, empty
  options, duplicate names) lives ONLY in the
  TypeScript core
  ``sidecar/src/scenario-validation-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/common/scenario_sim.py`` (simulate_scenarios
  header checks, _validate, _num) was deleted when
  this contract landed; that call site is now a
  thin adapter that extracts typed step facts in
  the old evaluation order. Option names and
  numeric values never cross IPC; cleaned options
  and error messages are refilled locally. The
  numpy Monte-Carlo sampling stays in Python.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  scenario verdict is fabricated and no simulation
  runs.

Space: scenario validation is owner-global at
this seam and travels under the global_legacy
envelope. The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``scenario_validation_space_id``
that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``scenario.validation``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

from src.common.scenario_value import (
    judged_scenario_method,
    judged_scenario_params,
    judged_scenario_space,
    scenario_error_parts,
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

METHODS = frozenset({"validate"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "scenario-validation-judgement.ts"
)


class ScenarioValidationContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ScenarioValidationRefusalError(ScenarioValidationContractError):
    """The TS scenario validation core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    scenario-check 20261227: a container/huge space never
    repr-ifies into an envelope identity; garbage fails closed.
    """
    judged = judged_scenario_space(space_id)
    if judged is None:
        raise ScenarioValidationContractError("space_id shape is invalid")
    return judged


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    scenario-check 20261227: unhashable/unknown method, huge
    space and bare-string/secret params are judged fail-closed.
    """
    judged_method = judged_scenario_method(method, METHODS)
    if judged_method is None:
        raise ScenarioValidationContractError(
            "unknown scenario validation method")
    judged_space = judged_scenario_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_scenario_params(params)
    if judged_params is None:
        raise ScenarioValidationContractError(
            "scenario validation params must be an object")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Plain dict only: an evil Mapping subclass never runs hooks.
    if type(response) not in (dict, MappingProxyType):
        raise ScenarioValidationContractError(
            "scenario validation response shape is invalid")
    if response.get("ok") is True:
        return response.get("result")
    parts = scenario_error_parts(response.get("error"), "validation")
    if parts["name"] == "ScenarioValidationCoreError" and parts["reason"]:
        raise ScenarioValidationRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ScenarioValidationContractError(
        f"{parts['name']}: {parts['message']}")


class ScenarioValidationClient:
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
                "scenario validation sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``scenario.validation`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # scenario-check 20261227: garbage envelope never
        # touches the sidecar; judge first.
        if type(request) not in (dict, MappingProxyType):
            raise SidecarUnavailableError(
                "scenario validation op has no IPC envelope without a Space")
        space_id = judged_scenario_space(request.get("space_id"))
        method = judged_scenario_method(request.get("method"), METHODS)
        params = judged_scenario_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "scenario validation op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "scenario.validation",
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
                    "ScenarioValidationCoreError":
                return {"ok": False, "error": {
                    "name": "ScenarioValidationCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "scenario validation sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) not in (dict, MappingProxyType) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "scenario validation sidecar outcome shape is invalid")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ScenarioValidationClient | None = None


def default_client() -> ScenarioValidationClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ScenarioValidationClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SCENARIO_VALIDATION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ScenarioValidationClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ScenarioValidationClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ScenarioValidationClient | None = None


def resident_test_client() -> ScenarioValidationClient:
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
        f'import {{ dispatchScenarioValidation }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchScenarioValidation(req);"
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
                    "scenario validation resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "scenario validation resident test driver closed")
            return json.loads(line)

    _resident_client = ScenarioValidationClient(transport)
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
