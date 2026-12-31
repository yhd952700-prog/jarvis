"""Python calling contract for the dual-engine
listener-remove judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Listener-remove judgement
  (src/common/listeners.py: remove_listener
  returns True when the callback was present
  and removed, False when the remove probe
  raises ValueError including subclasses, any
  other exception or BaseException propagates)
  lives ONLY in the TypeScript core
  ``sidecar/src/listener-remove-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/common/listeners.py`` was deleted
  when this contract landed; that call site is now a
  thin adapter probing in the old order
  (_listeners attribute, remove attribute, remove
  call including equality probes) and
  extracting typed facts (outcome enums, the
  ValueError classification boolean and probe
  error stages only). The callback, list contents
  and exception text never cross IPC and are
  refilled locally.
- If no transport is available the caller must
  fail closed: the call raises and no Python
  fallback decision path runs when the core is
  down -- no listener-remove verdict is fabricated.

Space: listener-remove judgement carries no Space
(the module does not touch account/Space), so it
travels under the global_legacy envelope. The
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``listener_remove_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``listeners.remove``; the default client is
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

METHODS = frozenset({"listener_remove_judgement"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "listener-remove-judgement.ts"
)


class ListenerRemoveContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ListenerRemoveRefusalError(ListenerRemoveContractError):
    """The TS listener remove core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise ListenerRemoveContractError(
            f"unknown listener remove method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or "listener remove core refused")
    reason = error.get("reason")
    if name == "ListenerRemoveCoreError" \
            and isinstance(reason, str) and reason:
        raise ListenerRemoveRefusalError(reason, message, error.get("params"))
    raise ListenerRemoveContractError(f"{name}: {message}")


class ListenerRemoveClient:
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
                f"listener remove sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``listeners.remove`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "listener remove op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "listeners.remove",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "ListenerRemoveCoreError":
                return {"ok": False, "error": {
                    "name": "ListenerRemoveCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "listener remove sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ListenerRemoveClient | None = None


def default_client() -> ListenerRemoveClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ListenerRemoveClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_LISTENER_REMOVE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ListenerRemoveClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ListenerRemoveClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ListenerRemoveClient | None = None


def resident_test_client() -> ListenerRemoveClient:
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
        f'import {{ dispatchListenerRemove }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchListenerRemove(req);"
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
                    "listener remove resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "listener remove resident test driver closed")
            return json.loads(line)

    _resident_client = ListenerRemoveClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally. Listener-remove
    judgement carries no Space (the module does
    not touch account/Space), so it travels
    under the global_legacy bucket."""
    return default_client().call(
        method, GLOBAL_SPACE, dict(params or {}))
