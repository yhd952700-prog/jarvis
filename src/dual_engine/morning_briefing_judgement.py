"""Python calling contract for the dual-engine
morning briefing judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Morning briefing judgement (yesterday routine
  success/failed counts with failed top-5
  selection, due-today routine selection and
  ordering, today reminder daily/weekly/once
  selection and ordering, calendar section
  presence, pending-approval count/title-suffix
  presence, per-source degraded section order with
  the empty-day fallback, routine-template
  matching/state/enable-disable outcome) lives
  ONLY in the TypeScript core
  ``sidecar/src/morning-briefing-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/tasks/briefing.py`` was deleted when this
  contract landed; that call site is now a thin
  adapter extracting typed facts (truthiness /
  equality probe outcomes, counts, day-window
  membership probe outcomes, sort-key ranks,
  source-error markers). Store reads,
  timezone/day-bound conversion and date parsing,
  text rendering, and routine create/update
  persistence stay Python data plane; owner /
  routine name / reminder title / calendar title /
  approval title / error text never crosses IPC
  and is refilled locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  briefing verdict is fabricated.

Space: morning briefing judgement travels under
the global_legacy envelope (the briefing surface
is owner-global at this seam). The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``morning_briefing_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``briefing.morning``; the default client is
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

from src.common.daily_value import (
    daily_error_parts,
    judged_daily_method,
    judged_daily_params,
    judged_daily_space,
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
    "briefing",
    "templates",
    "template_states",
    "template_set",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "morning-briefing-judgement.ts"
)


class MorningBriefingContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MorningBriefingRefusalError(MorningBriefingContractError):
    """The TS morning briefing core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    daily-check: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode;
    garbage reads the global bucket, never repr.
    """
    return judged_daily_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    daily-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_daily_method(method, METHODS)
    if judged_method is None:
        raise MorningBriefingContractError("unknown morning briefing method")
    judged_space = judged_daily_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_daily_params(params)
    if judged_params is None:
        raise MorningBriefingContractError(
            "morning briefing params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise MorningBriefingContractError(
            "morning briefing core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = daily_error_parts(response.get("error"), "morning briefing")
    if parts["name"] == "MorningBriefingCoreError" and parts["reason"]:
        raise MorningBriefingRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise MorningBriefingContractError(
        f"{parts['name']}: {parts['message']}")


class MorningBriefingClient:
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
                "morning briefing sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``briefing.morning`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # daily-check: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type
        # name, except a typed TS refusal mapped to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "morning briefing op has no IPC envelope without a Space")
        space_id = judged_daily_space(request.get("space_id"))
        method = judged_daily_method(request.get("method"), METHODS)
        params = judged_daily_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "morning briefing op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "briefing.morning",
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
                    "MorningBriefingCoreError":
                return {"ok": False, "error": {
                    "name": "MorningBriefingCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "morning briefing sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "morning briefing sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MorningBriefingClient | None = None


def default_client() -> MorningBriefingClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MorningBriefingClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MORNING_BRIEFING_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MorningBriefingClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MorningBriefingClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MorningBriefingClient | None = None


def resident_test_client() -> MorningBriefingClient:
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
        f'import {{ dispatchMorningBriefing }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMorningBriefing(req);"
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
                    "morning briefing resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "morning briefing resident test driver closed")
            return json.loads(line)

    _resident_client = MorningBriefingClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, GLOBAL_SPACE, params)
