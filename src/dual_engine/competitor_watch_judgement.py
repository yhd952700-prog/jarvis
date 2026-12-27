"""Python calling contract for the dual-engine
competitor watch judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The competitor watch verdicts (formerly in
  ``src/data_ops/competitor_watch.py``: the Space
  gate, the watch-name gate with its silent
  120-char take, the watch-URL gates in legacy
  order (public https, no credentials, no
  localhost/.local, no non-global IP, no
  e-commerce suffix), the per-Space watch cap,
  the cross-Space-neutral find, the snapshot size
  cap, the snapshot first/changed verdict with
  added/removed line selection capped at 50 and
  stored lines capped at 2000, and the own-Space
  list selection) live ONLY in the TypeScript
  core ``sidecar/src/competitor-watch-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement in
  ``src/data_ops/competitor_watch.py`` was deleted
  when this contract landed; that call site is now
  a thin adapter probing in the old order and
  extracting typed facts only (emptiness and
  comparison booleans, lengths, per-row
  is-dict/equality booleans, per-line membership
  booleans, probe error stages). Space, name, URL,
  snapshot text, lines, hashes and exception text
  never cross IPC; values are refilled locally,
  and string coercion, urlparse, IP parsing,
  suffix/membership equality probes, hashing and
  JSON storage stay in Python as the data plane.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  competitor watch verdict is fabricated either way.

Space: watch calls travel under the caller's real
Space envelope; an invalid Space claim and the
Space-free URL gate travel under ``global_legacy``
and the TS core decides the legacy refusal. The
TS core refuses a payload ``space_id`` /
``competitor_watch_space_id`` that disagrees with
the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``data.competitor_watch``; the default client is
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

METHODS = frozenset({"competitor_watch"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "competitor-watch-judgement.ts"
)


class CompetitorWatchContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CompetitorWatchRefusalError(CompetitorWatchContractError):
    """The TS competitor watch core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.watch_value import judged_watch_space
    return judged_watch_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.watch_value import (
        judged_watch_method, judged_watch_params,
        judged_watch_space)
    judged_method = judged_watch_method(method, METHODS)
    if judged_method is None:
        raise CompetitorWatchContractError(
            "unknown competitor watch method")
    judged_params = judged_watch_params(params)
    if judged_params is None:
        raise CompetitorWatchContractError(
            "competitor watch params must be a mapping")
    judged_space = judged_watch_space(space_id)
    if judged_space is None:
        raise CompetitorWatchContractError(
            "competitor watch space must be a bounded token")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_space),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.watch_value import watch_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = watch_error_parts(error, "competitor watch core refused")
    if parts["name"] == "CompetitorWatchCoreError" and parts["reason"]:
        raise CompetitorWatchRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise CompetitorWatchContractError(
        f"{parts['name']}: {parts['message']}")


class CompetitorWatchClient:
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
                "competitor watch sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``data.competitor_watch`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.watch_value import (
            judged_watch_method, judged_watch_params,
            judged_watch_space, watch_error_parts)
        judged_space = judged_watch_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        judged_method = judged_watch_method(
            request.get("method"), METHODS) if isinstance(request, Mapping) else None
        judged_params = judged_watch_params(
            request.get("params")) if isinstance(request, Mapping) else None
        space_id = judged_space or ""
        if not space_id or judged_method is None or judged_params is None:
            raise SidecarUnavailableError(
                "competitor watch op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "data.competitor_watch",
                {
                    "space_id": space_id,
                    "op": judged_method,
                    "payload": judged_params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "CompetitorWatchCoreError":
                return {"ok": False, "error": watch_error_parts({
                    "name": "CompetitorWatchCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}, "competitor watch core refused")}
            raise SidecarUnavailableError(
                "competitor watch sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "competitor watch sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: CompetitorWatchClient | None = None


def default_client() -> CompetitorWatchClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = CompetitorWatchClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_COMPETITOR_WATCH_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> CompetitorWatchClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return CompetitorWatchClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: CompetitorWatchClient | None = None


def resident_test_client() -> CompetitorWatchClient:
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
        f'import {{ dispatchCompetitorWatch }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchCompetitorWatch(req);"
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
                    "competitor watch resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "competitor watch resident test driver closed")
            return json.loads(line)

    _resident_client = CompetitorWatchClient(transport)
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
