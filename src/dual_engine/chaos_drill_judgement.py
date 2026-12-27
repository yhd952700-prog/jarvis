"""Python calling contract for the dual-engine
chaos drill judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Chaos drill judgement (stand-in ready gate,
  persisted counter increments across kill/restart,
  outage error present with pending queue preserved,
  recovery payload ok, disk-full classification with
  prior file intact, database lock busy with row
  count and integrity after release, per-scenario
  passed/failed with detail source, 300-char error
  truncation and round-half-even duration, report
  counts with ready/degraded tier) lives ONLY in
  the TypeScript core
  ``sidecar/src/chaos-drill-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/reliability/chaos_drill.py`` was deleted
  when this contract landed; that call site is now
  a thin adapter extracting typed facts (probe
  outcomes, numeric kind plus decimal string,
  status enums, elapsed milliseconds). Stand-in
  subprocess / loopback HTTP / temp file / SQLite
  IO, uuid and timestamps, and ops ledger
  persistence stay Python data plane; error text /
  detail text / paths / queue content never
  crosses IPC and is refilled locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  drill verdict or report is fabricated, and a
  contract failure is never swallowed as a failed
  scenario.

Space: chaos drill judgement travels under the
global_legacy envelope (the chaos drill surface is
owner-global at this seam). The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``chaos_drill_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``chaos.drill``; the default client is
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

from types import MappingProxyType

from src.common.simulation_value import (
    judged_simulation_method,
    judged_simulation_params,
    judged_simulation_space,
    simulation_error_parts,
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
    "spawn_ready",
    "process_count",
    "network_outage",
    "network_recovered",
    "disk",
    "db_busy",
    "db_recovered",
    "scenario",
    "report",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "chaos-drill-judgement.ts"
)


class ChaosDrillContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ChaosDrillRefusalError(ChaosDrillContractError):
    """The TS chaos drill core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    simulation-check 20261227: a container/huge space never
    repr-ifies into an envelope identity; garbage fails closed.
    """
    judged = judged_simulation_space(space_id)
    if judged is None:
        raise ChaosDrillContractError("space_id shape is invalid")
    return judged


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    simulation-check 20261227: unhashable/unknown method, huge
    space and bare-string/secret params judged fail-closed.
    """
    judged_method = judged_simulation_method(method, METHODS)
    if judged_method is None:
        raise ChaosDrillContractError(
            "unknown chaos drill method")
    judged_space = judged_simulation_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_simulation_params(params)
    if judged_params is None:
        raise ChaosDrillContractError(
            "chaos drill params must be an object")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Plain dict only: an evil Mapping subclass never runs hooks.
    if type(response) not in (dict, MappingProxyType):
        raise ChaosDrillContractError(
            "chaos drill response shape is invalid")
    if response.get("ok") is True:
        return response.get("result")
    parts = simulation_error_parts(response.get("error"))
    if parts["name"] == "ChaosDrillCoreError" and parts["reason"]:
        raise ChaosDrillRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ChaosDrillContractError(
        f"{parts['name']}: {parts['message']}")


class ChaosDrillClient:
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
                "chaos drill sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``chaos.drill`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # simulation-check 20261227: garbage envelope never
        # touches the sidecar; judge first.
        if type(request) not in (dict, MappingProxyType):
            raise SidecarUnavailableError(
                "chaos drill op has no IPC envelope without a Space")
        space_id = judged_simulation_space(request.get("space_id"))
        method = judged_simulation_method(
            request.get("method"), METHODS)
        params = judged_simulation_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "chaos drill op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "chaos.drill",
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
                    "ChaosDrillCoreError":
                return {"ok": False, "error": {
                    "name": "ChaosDrillCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "chaos drill sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) not in (dict, MappingProxyType) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "chaos drill sidecar outcome shape is invalid")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ChaosDrillClient | None = None


def default_client() -> ChaosDrillClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ChaosDrillClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CHAOS_DRILL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ChaosDrillClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ChaosDrillClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ChaosDrillClient | None = None


def resident_test_client() -> ChaosDrillClient:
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
        f'import {{ dispatchChaosDrill }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchChaosDrill(req);"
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
                    "chaos drill resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "chaos drill resident test driver closed")
            return json.loads(line)

    _resident_client = ChaosDrillClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_simulation_params(params)
    if judged_params is None:
        raise ChaosDrillContractError(
            "chaos drill params must be an object")
    return default_client().call(
        method, GLOBAL_SPACE, judged_params)
