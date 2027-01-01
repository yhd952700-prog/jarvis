"""Python calling contract for the dual-engine
sqlite-no-mmap judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The no-mmap verdicts (formerly
  ``src/common/sqlite_no_mmap.py``: journal-mode
  readback normalisation and sqlite-error
  swallowing, delete/memory acceptance, the
  bounded OperationalError switch retry, the
  post-switch RuntimeError gate, the pragma
  sequence and the connect-failure close gate, in
  old short-circuit order) live ONLY in the
  TypeScript core
  ``sidecar/src/sqlite-no-mmap-judgement.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: equality/truthiness/exception-class
  booleans, the switch attempt count and probe
  error sources. Mode text, exception text/reprs,
  the database path and pragma arguments never
  cross IPC and are refilled locally; sqlite3
  execution stays Python probe/executor work.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: sqlite-no-mmap calls carry no Space of their own
and travel under the ``global_legacy`` envelope.
The TS core refuses a payload ``space_id`` /
``sqlite_no_mmap_space_id`` that disagrees with the
envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``sqlite.no_mmap``; the default client is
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

METHODS = frozenset({"sqlite_no_mmap"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "sqlite-no-mmap-judgement.ts"
)


class SqliteNoMmapContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SqliteNoMmapRefusalError(SqliteNoMmapContractError):
    """The TS sqlite_no_mmap core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise SqliteNoMmapContractError(
            f"unknown sqlite_no_mmap method: {method}")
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
    message = str(error.get("message") or "sqlite_no_mmap core refused")
    reason = error.get("reason")
    if name == "SqliteNoMmapCoreError" \
            and isinstance(reason, str) and reason:
        raise SqliteNoMmapRefusalError(reason, message, error.get("params"))
    raise SqliteNoMmapContractError(f"{name}: {message}")


class SqliteNoMmapClient:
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
                f"sqlite_no_mmap sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``sqlite.no_mmap`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "sqlite_no_mmap op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "sqlite.no_mmap",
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
                    "SqliteNoMmapCoreError":
                return {"ok": False, "error": {
                    "name": "SqliteNoMmapCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "sqlite_no_mmap sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    # A sqlite connect cannot degrade without a no-mmap verdict
    # (fail-closed), and lifespan's first connect (JWT revocation
    # store) raced the lazy-routes sidecar warmup and killed
    # startup (CI WCAG gate). Wait bounded for warmup like the
    # kernel initialize face; verdict still never fabricated.
    return sidecar_transport(
        ensure_default_supervisor(wait_for_warmup=True))(request)


_default_client: SqliteNoMmapClient | None = None


def default_client() -> SqliteNoMmapClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SqliteNoMmapClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SQLITE_NO_MMAP_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SqliteNoMmapClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SqliteNoMmapClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: SqliteNoMmapClient | None = None
_resident_owner_pid: int | None = None


def resident_test_client() -> SqliteNoMmapClient:
    """Explicit resident test transport against the in-repo
    TS core: one Node driver process per Python process,
    JSON lines in/out. Production uses the supervised
    sidecar transport."""
    global _resident_client, _resident_owner_pid
    if _resident_client is not None \
            and _resident_owner_pid == os.getpid():
        return _resident_client
    # Fork-inherited singleton: the Node driver is not this
    # process's child (poll() misreports exited); drop it
    # without terminating the parent's driver and spawn
    # this process's own (CI concurrent writers 6/6 dead).
    _resident_client = None
    import atexit
    import json
    import subprocess
    import threading

    core_uri = default_ts_core_path().as_uri()
    driver = (
        'import { createInterface } from "node:readline";'
        f'import {{ dispatchSqliteNoMmap }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchSqliteNoMmap(req);"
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
    owner_pid = os.getpid()
    atexit.register(
        lambda: proc.terminate() if os.getpid() == owner_pid else None)
    lock = threading.Lock()

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        with lock:
            if proc.poll() is not None or proc.stdin is None \
                    or proc.stdout is None:
                raise SidecarUnavailableError(
                    "sqlite_no_mmap resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "sqlite_no_mmap resident test driver closed")
            return json.loads(line)

    _resident_client = SqliteNoMmapClient(transport)
    _resident_owner_pid = owner_pid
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
        method, space_id, dict(params or {}))
