"""Python calling contract for the dual-engine
csv-guard judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- CSV formula-injection judgement (csv_safe_cell in
  ``src/common/csv_guard.py``: text whose leading
  character is one of ``= + - @ \t \r`` is
  neutralised with a leading single quote on export,
  everything else passes through unchanged) lives
  ONLY in the TypeScript core
  ``sidecar/src/csv-guard-judgement.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module deliberately
  does NOT reimplement that rule -- the former Python
  judgement in ``src/common/csv_guard.py`` was deleted
  when this contract landed; that call site is now a
  thin adapter probing in the old order (isinstance
  kind, then the ``value[:1]`` slice probe) and
  extracting typed facts only (value kind, leading
  code point or null, probe error source). Cell text
  itself never crosses IPC. A probe exception is
  re-raised locally from the source the TS core
  selects; the quote concatenation stays local so
  str-subclass concatenation behaviour is preserved.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  csv-guard verdict is fabricated and no unguarded
  cell is exported on a fabricated passthrough.

Space: csv-guard judgement travels under the
global_legacy envelope (CSV export rules are
owner-global; no Space data crosses). The signed
envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``csv_guard_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``csv.guard``; the default client is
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

from src.common.csv_value import (
    csv_error_parts,
    judged_csv_method,
    judged_csv_params,
    judged_csv_space,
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

METHODS = frozenset({"csv_guard_judgement"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "csv-guard-judgement.ts"
)


class CsvGuardContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CsvGuardRefusalError(CsvGuardContractError):
    """The TS csv guard core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    csv-check 续批 b: container space stringified (secret
    included); garbage reads global."""
    return judged_csv_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    csv-check 续批 b: unhashable/unknown method, bare/secret
    params, container/100k space all judged."""
    judged_method = judged_csv_method(method, METHODS)
    if judged_method is None:
        raise CsvGuardContractError("unknown csv guard method")
    judged_space = judged_csv_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_csv_params(params)
    if judged_params is None:
        raise CsvGuardContractError(
            "csv guard params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise CsvGuardContractError(
            "csv guard core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = csv_error_parts(response.get("error"))
    if parts["name"] == "CsvGuardCoreError" and parts["reason"]:
        raise CsvGuardRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise CsvGuardContractError(
        f"{parts['name']}: {parts['message']}")


class CsvGuardClient:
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
                "csv guard sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``csv.guard`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # csv-check 续批 b: garbage envelope touched sidecar.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "csv guard op has no IPC envelope without a Space")
        space_id = judged_csv_space(request.get("space_id"))
        method = judged_csv_method(request.get("method"), METHODS)
        params = judged_csv_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "csv guard op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "csv.guard",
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
                    "CsvGuardCoreError":
                return {"ok": False, "error": {
                    "name": "CsvGuardCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "csv guard sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "csv guard sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: CsvGuardClient | None = None


def default_client() -> CsvGuardClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = CsvGuardClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CSV_GUARD_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> CsvGuardClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return CsvGuardClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: CsvGuardClient | None = None


def resident_test_client() -> CsvGuardClient:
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
        f'import {{ dispatchCsvGuard }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchCsvGuard(req);"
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
                    "csv guard resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "csv guard resident test driver closed")
            return json.loads(line)

    _resident_client = CsvGuardClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_csv_params(params)
    if judged_params is None:
        raise CsvGuardContractError(
            "csv guard params must be a mapping")
    return default_client().call(
        method, GLOBAL_SPACE, judged_params)
