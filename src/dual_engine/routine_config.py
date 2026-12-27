"""Python calling contract for the dual-engine
routine config validation core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Routine config validation (execution window,
  cost limit/period, email/calendar trigger
  config, plan steps, E6 settings) lives ONLY in
  the TypeScript core
  ``sidecar/src/routine-config-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/tasks/routines.py`` (validate_window /
  validate_cost_limit / validate_cost_period /
  validate_trigger_config / validate_plan_steps /
  validate_e6) was deleted when this contract
  landed; those functions are now thin adapters
  that extract typed facts (segment counts,
  integer conversion outcomes, numeric values
  with conversion error kinds, enum equality
  probes, field presence booleans, entry
  structure probes). Keyword/title/step/chain
  text never crosses IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  config verdict is fabricated.

Space: routine config validation is owner-global
and travels under the global_legacy envelope. The
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``routine_config_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``routine.config``; the default client is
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

from src.common.routine_value import (
    judged_routine_method,
    judged_routine_params,
    judged_routine_space,
    routine_error_parts,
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
    "window", "cost_limit", "cost_period",
    "trigger", "plan_steps", "e6",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "routine-config-judgement.ts"
)


class RoutineConfigContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RoutineConfigRefusalError(RoutineConfigContractError):
    """The TS routine config core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_routine_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    routine-check-b: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_routine_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    routine-check-b: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode, huge
    space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_routine_method(method, METHODS)
    if judged_method is None:
        raise RoutineConfigContractError(
            "unknown routine config method")
    judged_space = judged_routine_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_routine_params(params)
    if judged_params is None:
        raise RoutineConfigContractError(
            "routine config params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise RoutineConfigContractError(
            "routine config core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = routine_error_parts(response.get("error"))
    if parts["name"] == "RoutineConfigCoreError" and parts["reason"]:
        raise RoutineConfigRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise RoutineConfigContractError(
        f"{parts['name']}: {parts['message']}")


class RoutineConfigClient:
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
                "routine config sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``routine.config`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # routine-check-b: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type name,
        # except a typed TS refusal mapped back to the envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "routine config op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_routine_space(request.get("space_id"))
        method = judged_routine_method(request.get("method"), METHODS)
        params = judged_routine_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "routine config op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "routine.config",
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
                    "RoutineConfigCoreError":
                return {"ok": False, "error": {
                    "name": "RoutineConfigCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "routine config sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "routine config sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RoutineConfigClient | None = None


def default_client() -> RoutineConfigClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RoutineConfigClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_ROUTINE_CONFIG_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RoutineConfigClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RoutineConfigClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: RoutineConfigClient | None = None


def resident_test_client() -> RoutineConfigClient:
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
        f'import {{ dispatchRoutineConfig }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchRoutineConfig(req);"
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
                    "routine config resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "routine config resident test driver closed")
            return json.loads(line)

    _resident_client = RoutineConfigClient(transport)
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
