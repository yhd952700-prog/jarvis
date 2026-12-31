"""Python calling contract for the dual-engine
session lifecycle judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Session lifecycle judgement (env flag parsing,
  title-source validation, auto-title allowance,
  next-title lineage slot selection, activity-label
  / end-reason whitespace collapse + strip + cap
  (+ default), safe filename component sanitise +
  strip + cap + hash-suffix selection) lives ONLY
  in the TypeScript core
  ``sidecar/src/session-lifecycle-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/integrations/hermes/session_lifecycle.py``
  was deleted when this contract landed; that call
  site is now a thin adapter probing in the old
  order and extracting typed facts (per-codepoint
  classes, equality-probe booleans, candidate-
  number facts, symbol codes). The env/iteration
  probes and the hashlib digest stay Python;
  titles, labels and session ids never cross and
  are refilled locally, and a probe exception is
  re-raised locally from the source the TS core
  selects in the old evaluation order.
- If no transport is available the caller must
  fail closed: the call raises and no Python
  fallback decision path runs when the core is
  down -- no lifecycle verdict is fabricated.

Space: session lifecycle judgement travels under
the global_legacy envelope (the lifecycle model is
owner-global; Space binding lives in the gateway
layer and no Space data crosses). The signed
envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``session_lifecycle_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``session.lifecycle``; the default client is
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

METHODS = frozenset({"session_lifecycle"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "session-lifecycle-judgement.ts"
)


class SessionLifecycleContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SessionLifecycleRefusalError(SessionLifecycleContractError):
    """The TS session lifecycle core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        from src.common.session_value import judged_session_params
        self.reason = reason
        self.params = judged_session_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.session_value import judged_session_space
    return judged_session_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.session_value import (
        judged_session_method, judged_session_params,
        judged_session_space)
    judged_method = judged_session_method(method, METHODS)
    if judged_method is None:
        raise SessionLifecycleContractError(
            "unknown session_lifecycle method")
    judged_params = judged_session_params(params)
    if judged_params is None:
        raise SessionLifecycleContractError(
            "session lifecycle params must be a mapping")
    judged_space = judged_session_space(space_id)
    if judged_space is None:
        raise SessionLifecycleContractError(
            "session lifecycle space_id is required")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_space),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.session_value import session_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") \
        if isinstance(response, Mapping) else None
    parts = session_error_parts(
        error, "session lifecycle core refused")
    if parts["name"] == "SessionLifecycleCoreError" \
            and parts["reason"]:
        raise SessionLifecycleRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise SessionLifecycleContractError(
        f"{parts['name']}: {parts['message']}")


class SessionLifecycleClient:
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
                "session lifecycle sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``session.lifecycle`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.session_value import (
            judged_session_method, judged_session_params,
            judged_session_space, session_error_parts)
        space_id = judged_session_space(
            request.get("space_id")) \
            if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "session lifecycle op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "session.lifecycle",
                {
                    "space_id": space_id,
                    "op": judged_session_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_session_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "SessionLifecycleCoreError":
                return {"ok": False, "error": session_error_parts({
                    "name": "SessionLifecycleCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "session lifecycle core refused")}
            raise SidecarUnavailableError(
                "session lifecycle sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "session lifecycle sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SessionLifecycleClient | None = None


def default_client() -> SessionLifecycleClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SessionLifecycleClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SESSION_LIFECYCLE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SessionLifecycleClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SessionLifecycleClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: SessionLifecycleClient | None = None


def resident_test_client() -> SessionLifecycleClient:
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
        f'import {{ dispatchSessionLifecycle }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchSessionLifecycle(req);"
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
                    "session lifecycle resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "session lifecycle resident test driver closed")
            return json.loads(line)

    _resident_client = SessionLifecycleClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    from src.common.session_value import judged_session_params
    judged_params = judged_session_params(params)
    if judged_params is None:
        raise SessionLifecycleContractError(
            "session lifecycle params must be a mapping")
    return default_client().call(
        method, GLOBAL_SPACE, judged_params)
