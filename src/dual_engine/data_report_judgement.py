"""Python calling contract for the dual-engine
data report judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The report verdicts (formerly ``render_report``
  gates in ``src/data_ops/report_render.py``: Space
  gate, format whitelist, columns shape and cap
  gate, rows shape and cap gate, per-row dict and
  unknown-column gates, title fallback selection,
  numeric summary-column selection with its
  aggregates, and the CSV formula-injection escape
  decision) live ONLY in the TypeScript core
  ``sidecar/src/data-report-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement in
  ``src/data_ops/report_render.py`` was deleted when
  this contract landed; that call site is now a thin
  adapter probing in the old order staged per phase
  (space, fmt, columns, rows, per-row, title, render
  cells, summary -- legacy short-circuits keep their
  exact probe sequence) and extracting typed facts
  only (probe outcomes, format / cell classes,
  numeric facts). Space, title, column names and row
  text never cross IPC; values and error text are
  rendered locally, and the Markdown/CSV/HTML
  rendering stays in Python.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  report verdict is fabricated either way.

Space: calls travel under the caller's real Space
envelope (the judgement is Space-scoped; the
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``data_report_space_id`` that disagrees). An invalid
Space claim travels under the ``global_legacy``
bucket so the TS core, not a local copy, refuses
it with the legacy error.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``data.report``; the default client is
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

from src.common.report_value import (
    judged_report_method,
    judged_report_params,
    judged_report_space,
    report_error_parts,
)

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

METHODS = frozenset({"render_report"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "data-report-judgement.ts"
)


class DataReportContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DataReportRefusalError(DataReportContractError):
    """The TS data report core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_report_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    Judged (report-check-b): a container/huge space previously
    str()-ified its repr (secrets included) into the envelope;
    garbage now reads the global bucket.
    """
    return judged_report_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Judged (report-check-b): unhashable/unknown method, bare or
    secret-named params and container space fail closed without
    echoing the garbage.
    """
    judged_method = judged_report_method(method, METHODS)
    if judged_method is None:
        raise DataReportContractError("unknown data report method")
    judged_params = judged_report_params(params)
    if judged_params is None:
        raise DataReportContractError("data report params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_report_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Judged (report-check-b): non-mapping response/error crashed,
    # container error name/message/params rode repr into the raise.
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = report_error_parts(error, "data report core refused")
    if parts["name"] == "DataReportCoreError" and parts["reason"]:
        raise DataReportRefusalError(parts["reason"], parts["message"], parts["params"])
    raise DataReportContractError(f"{parts['name']}: {parts['message']}")


class DataReportClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "data report sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "data report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``data.report`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # Judged (report-check-b): garbage envelope never reaches
        # the sidecar; container space/method/params previously
        # rode str() reprs into IPC.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "data report op has no IPC envelope without a Space")
        space_id = judged_report_space(request.get("space_id"))
        method = judged_report_method(request.get("method"), METHODS)
        params = judged_report_params(request.get("params"))
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "data report op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "data.report",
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
                    "DataReportCoreError":
                return {"ok": False, "error": {
                    "name": "DataReportCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "data report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "data report sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DataReportClient | None = None


def default_client() -> DataReportClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DataReportClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_DATA_REPORT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DataReportClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DataReportClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: DataReportClient | None = None


def resident_test_client() -> DataReportClient:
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
        f'import {{ dispatchDataReport }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchDataReport(req);"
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
                    "data report resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "data report resident test driver closed")
            return json.loads(line)

    _resident_client = DataReportClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    caller's Space envelope (``global_legacy`` only
    for an invalid Space claim the core must
    refuse). Fail closed; no verdict is fabricated
    locally."""
    return default_client().call(
        method, space_id, judged_report_params(params) or {})
