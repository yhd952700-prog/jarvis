"""Python calling contract for the dual-engine
content patrol judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Content patrol judgement (entry completion,
  duplicate/over-planned/overdue/stalled/declared-
  total anomaly judgement in written order, and
  progress/group aggregation) lives ONLY in the
  TypeScript core
  ``sidecar/src/content-patrol-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/tasks/content_patrol.py`` was deleted when
  this contract landed; that call site is now a
  thin adapter extracting typed facts
  (planned/done/declared/threshold numbers, a
  done-marker hit boolean, opaque item/group
  indices with sort ranks, due/activity day
  offsets). Ledger parsing, marker substring
  extraction, date arithmetic and subject/message/
  evidence text assembly stay Python data plane;
  item ids, titles, group names and status text
  never cross IPC and are refilled locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  patrol verdict is fabricated. The patrol runner
  already records such a failure honestly.

Space: content patrol judgement travels under the
global_legacy envelope (the daily patrol is
owner-global at this seam). The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``content_patrol_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``content.patrol``; the default client is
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

from src.common.monitor_value import (
    judged_patrol_method,
    judged_patrol_params,
    judged_patrol_space,
    patrol_error_parts,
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

METHODS = frozenset({"judge_patrol"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "content-patrol-judgement.ts"
)


class ContentPatrolContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ContentPatrolRefusalError(ContentPatrolContractError):
    """The TS content patrol core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_patrol_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    patrol-check: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_patrol_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    patrol-check: unhashable method crashed, unknown method echoed,
    bare-string params crashed, secret params rode, huge space
    rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_patrol_method(method, METHODS)
    if judged_method is None:
        raise ContentPatrolContractError(
            "unknown content patrol method")
    judged_space = judged_patrol_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_patrol_params(params)
    if judged_params is None:
        raise ContentPatrolContractError(
            "content patrol params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ContentPatrolContractError(
            "content patrol core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = patrol_error_parts(response.get("error"))
    if parts["name"] == "ContentPatrolCoreError" and parts["reason"]:
        raise ContentPatrolRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ContentPatrolContractError(
        f"{parts['name']}: {parts['message']}")


class ContentPatrolClient:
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
                "content patrol sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``content.patrol`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # patrol-check: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type name,
        # except a typed TS refusal mapped back to the envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "content patrol op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_patrol_space(request.get("space_id"))
        method = judged_patrol_method(request.get("method"), METHODS)
        params = judged_patrol_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "content patrol op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "content.patrol",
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
                    "ContentPatrolCoreError":
                return {"ok": False, "error": {
                    "name": "ContentPatrolCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "content patrol sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "content patrol sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ContentPatrolClient | None = None


def default_client() -> ContentPatrolClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ContentPatrolClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CONTENT_PATROL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ContentPatrolClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ContentPatrolClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ContentPatrolClient | None = None


def resident_test_client() -> ContentPatrolClient:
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
        f'import {{ dispatchContentPatrol }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchContentPatrol(req);"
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
                    "content patrol resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "content patrol resident test driver closed")
            return json.loads(line)

    _resident_client = ContentPatrolClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_patrol_params(params)
    if judged_params is None:
        raise ContentPatrolContractError(
            "content patrol params must be a mapping")
    return default_client().call(
        method, envelope_space_id(space_id), judged_params)
