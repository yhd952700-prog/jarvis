"""Python calling contract for the dual-engine
ledger judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Invoice-draft judgement (labeled amount candidates
  beating bare ones, max candidate selection, Python
  round-half-even to cents, first date match validity,
  merchant line selection with a 30-char cap plan,
  category keyword first-hit order with other
  fallback) and monthly summary aggregation
  (per-category subtotals in first-appearance order,
  total, count) live ONLY in the TypeScript core
  ``sidecar/src/ledger-judgement.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/calendar_ledger/ledger.py`` was deleted when
  this contract landed; that module is now a thin
  adapter that extracts typed facts (category hit
  booleans, amount candidate numbers, date
  year/month/day numbers, merchant line date/amount
  presence booleans, opaque category codes with
  amount numbers) and refills merchant/category text
  locally by index/code. Receipt text, merchant text,
  category names and keyword text never cross IPC;
  regex extraction, float conversion, SQLite storage
  and the account filter stay Python.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  amount or summary is fabricated.

Space: invoice parsing has no Space of its own (the
gateway owns account/Space isolation) and travels
under the global_legacy envelope. The signed
envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``ledger_judgement_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``ledger.judgement``; the default client is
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

METHODS = frozenset({"parse_invoice", "guess_category", "monthly_summary"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "ledger-judgement.ts"
)


class LedgerJudgementContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class LedgerJudgementRefusalError(LedgerJudgementContractError):
    """The TS ledger judgement core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        if "index" not in self.params:
            match = re.search(r"\(row (\d+)\)", message or "")
            if match:
                self.params["index"] = int(match.group(1))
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
        raise LedgerJudgementContractError(
            f"unknown ledger judgement method: {method}")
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
    message = str(
        error.get("message") or "ledger judgement core refused")
    reason = error.get("reason")
    if name == "LedgerJudgementCoreError" \
            and isinstance(reason, str) and reason:
        raise LedgerJudgementRefusalError(
            reason, message, error.get("params"))
    raise LedgerJudgementContractError(f"{name}: {message}")


class LedgerJudgementClient:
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
                f"ledger judgement sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``ledger.judgement`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "ledger judgement op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "ledger.judgement",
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
                    "LedgerJudgementCoreError":
                return {"ok": False, "error": {
                    "name": "LedgerJudgementCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "ledger judgement sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: LedgerJudgementClient | None = None


def default_client() -> LedgerJudgementClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = LedgerJudgementClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_LEDGER_JUDGEMENT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> LedgerJudgementClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return LedgerJudgementClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: LedgerJudgementClient | None = None


def resident_test_client() -> LedgerJudgementClient:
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
        f'import {{ dispatchLedgerJudgement }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchLedgerJudgement(req);"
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
                    "ledger judgement resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "ledger judgement resident test driver closed")
            return json.loads(line)

    _resident_client = LedgerJudgementClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, envelope_space_id(space_id), dict(params or {}))
