"""Python calling contract for the dual-engine
backup path rewrite judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The path rewrite verdicts (formerly in
  ``src/backup/path_rewrite.py``: old/new root
  empty gates after separator stripping, raw
  empty gate, JSON parse-failure no-change,
  recursive dict-value/list/string traversal,
  string prefix match (exact or slash-normalized
  case-insensitive) with boundary requirement
  (equal length or separator next) and rewrite
  counting, sqlite column root gate, non-string
  row skip and three-probe row attempt gate)
  live ONLY in the TypeScript core
  ``sidecar/src/path-rewrite-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: text lengths, JSON parse outcome,
  node kinds, prefix equality booleans, boundary
  character class and probe-hit booleans. Path
  and JSON text never cross IPC and are refilled
  locally; sqlite/file IO and JSON codec stay
  Python executor work.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: path rewrites are not bound to a Space, so
calls travel under the ``global_legacy``
envelope. The TS core refuses a payload
``space_id`` / ``path_rewrite_space_id`` that
disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``backup.path_rewrite``; the default client is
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

from src.common.backup_value import (
    backup_error_parts,
    judged_backup_method,
    judged_backup_params,
    judged_backup_space,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)

#: Envelope bucket for unbound/empty-Space calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"path_rewrite"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "path-rewrite-judgement.ts"
)


class PathRewriteContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class PathRewriteRefusalError(PathRewriteContractError):
    """The TS path rewrite core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_backup_params(params) or {}
        super().__init__(message or reason)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = judged_backup_method(method, METHODS)
    judged_params = judged_backup_params(params)
    if judged_method is None or judged_params is None:
        raise PathRewriteContractError("unknown path rewrite method")
    return {
        "method": judged_method,
        "space_id": require_space_id(
            judged_backup_space(space_id) or ""),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise PathRewriteContractError("path rewrite core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = backup_error_parts(
        response.get("error"), "path rewrite core refused")
    if parts["name"] == "PathRewriteCoreError" and parts["reason"]:
        raise PathRewriteRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise PathRewriteContractError(f"{parts['name']}: {parts['message']}")


class PathRewriteClient:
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
                "path rewrite sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``backup.path_rewrite`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "path rewrite op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_backup_space(request.get("space_id"))
        method = judged_backup_method(request.get("method"), METHODS)
        params = judged_backup_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "path rewrite op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "backup.path_rewrite",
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
                    "PathRewriteCoreError":
                return {"ok": False, "error": {
                    "name": "PathRewriteCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "path rewrite sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "path rewrite sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: PathRewriteClient | None = None


def default_client() -> PathRewriteClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = PathRewriteClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_PATH_REWRITE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> PathRewriteClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return PathRewriteClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: PathRewriteClient | None = None


def resident_test_client() -> PathRewriteClient:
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
        f'import {{ dispatchPathRewrite }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchPathRewrite(req);"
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
                    "path rewrite resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "path rewrite resident test driver closed")
            return json.loads(line)

    _resident_client = PathRewriteClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    return default_client().call(
        method, space_id, params)
