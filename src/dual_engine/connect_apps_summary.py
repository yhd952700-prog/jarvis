"""Python calling contract for the dual-engine
connect-apps summary judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Connect-apps summary judgement (nine-status
  zero-filled counts with unknown statuses
  appended in first-seen order, total accounts,
  needs-attention subset, exception-centre
  attention/open-incident selection, Activepieces
  revoked-filtered connected-over-probe status
  with latest-updated fallback incl. Python max
  tie/NaN semantics, status labels,
  verified/can-connect, statuses/labels/tool
  policy catalogue) lives ONLY in the TypeScript
  core ``sidecar/src/connect-apps-summary.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/integrations/connect_apps.py``
  (status_counts/exception_center) and
  ``src/gateway/connect_apps.py`` (summary/
  activepieces status) was deleted when this
  contract landed; those modules are now thin
  adapters that extract typed facts (status
  strings, incident status + visibility booleans,
  updated_at numeric facts, probe boolean) and
  refill account/incident rows locally by index.
  Account ids, labels, owners, Space ids,
  credential references and incident bodies never
  cross IPC. Credential/authorization judgement
  is not moved and stays Python.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  connection verdict is fabricated.

Space: summaries are read under the account gate
the gateway owns and travel under the
global_legacy envelope. The signed envelope and
params space must match, and the TS core refuses
a payload ``space_id`` / ``connect_apps_space_id``
that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``connectapps.summary``; the default client is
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

from src.common.summary_value import (
    judged_summary_method,
    judged_summary_params,
    judged_summary_space,
    summary_counts_or_none,
    summary_error_parts,
    summary_stamp_fact,
    summary_status_fact,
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

METHODS = frozenset({"summary", "exceptions", "activepieces"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "connect-apps-summary.ts"
)


class ConnectAppsSummaryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ConnectAppsSummaryRefusalError(ConnectAppsSummaryContractError):
    """The TS connect apps summary core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    summary-check-c: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_summary_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    summary-check-c: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode, huge
    space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_summary_method(method, METHODS)
    if judged_method is None:
        raise ConnectAppsSummaryContractError("unknown connect apps summary method")
    judged_space = judged_summary_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_summary_params(params)
    if judged_params is None:
        raise ConnectAppsSummaryContractError("connect apps summary params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ConnectAppsSummaryContractError("connect apps summary core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = summary_error_parts(response.get("error"), "connect apps summary")
    if parts["name"] == "ConnectAppsSummaryCoreError" and parts["reason"]:
        raise ConnectAppsSummaryRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ConnectAppsSummaryContractError(f"{parts['name']}: {parts['message']}")


class ConnectAppsSummaryClient:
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
                "connect apps summary sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``connectapps.summary`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # summary-check-c: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type name,
        # except a typed TS refusal mapped back to the envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "connect apps summary op has no IPC envelope without a Space")
        space_id = judged_summary_space(request.get("space_id"))
        method = judged_summary_method(request.get("method"), METHODS)
        params = judged_summary_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "connect apps summary op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "connectapps.summary",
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
            if match and match.group(1) == "ConnectAppsSummaryCoreError":
                return {"ok": False, "error": {
                    "name": "ConnectAppsSummaryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "connect apps summary sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "connect apps summary sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}
    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ConnectAppsSummaryClient | None = None


def default_client() -> ConnectAppsSummaryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ConnectAppsSummaryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CONNECT_APPS_SUMMARY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ConnectAppsSummaryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ConnectAppsSummaryClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ConnectAppsSummaryClient | None = None


def resident_test_client() -> ConnectAppsSummaryClient:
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
        f'import {{ dispatchConnectAppsSummary }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchConnectAppsSummary(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason, params: error.params } }) + '\\n');"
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
                    "connect apps summary resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "connect apps summary resident test driver closed")
            return json.loads(line)

    _resident_client = ConnectAppsSummaryClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, envelope_space_id(space_id), params)


def status_fact(value: Any) -> dict[str, Any]:
    """Typed status fact; only the status string crosses IPC.

    Judged in summary_value (summary-check-c): a huge or
    evil-subclass status rode whole before."""
    return summary_status_fact(value)


def stamp_fact(value: Any) -> dict[str, Any]:
    """Typed updated_at fact preserving Python max() semantics.

    Judged in summary_value (summary-check-c): a huge int stamp
    overflowed float() and crashed before."""
    return summary_stamp_fact(value)


def counts_from_entries(entries: Any) -> dict[Any, int]:
    """Rebuild the counts dict locally from TS count entries.

    Judged in summary_value (summary-check-c): garbage entries
    crashed or rode fake counts into the summary; a malformed
    verdict fails closed, never a fabricated count."""
    counts = summary_counts_or_none(entries)
    if counts is None:
        raise ConnectAppsSummaryContractError(
            "connect apps summary core refused: malformed counts")
    return counts


def judge_or_python_error(
    method: str,
    params: Mapping[str, Any],
) -> dict[str, Any]:
    """Judge via TS; a Python-semantics error verdict (e.g. max()
    mixed-type TypeError) is re-raised as that Python error type."""
    try:
        return judge(method, GLOBAL_SPACE, params)
    except ConnectAppsSummaryRefusalError as exc:
        if exc.reason == "python_error_TypeError":
            if True:
                raise TypeError(str(exc)) from None
        raise
