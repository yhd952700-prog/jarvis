"""Python calling contract for the dual-engine
radar ingest validation judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Radar signal ingest validation judgement (space
  non-empty, kind five-class set, label non-empty,
  favorable up/down set, series empty/over-500/
  sample-valid gates, schedule empty/over-200/
  interval dict shape, interval time-parse and
  end-after-start gates, file path non-empty)
  lives ONLY in the TypeScript core
  ``sidecar/src/radar-ingest-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/opportunity_radar.py`` (ingest_signal /
  _validate_interval / _require_space) was deleted
  when this contract landed; that call site is now
  a thin adapter extracting typed facts
  (conversion/equality probe outcomes, lengths,
  sample and time-parse outcomes, interval
  comparison probe). Ledger storage, uuid and
  timestamps, file fingerprinting, the zscore and
  ISO-parse mature delegations, and finding /
  notification / audit emission stay Python data
  plane; space/label/kind/file_path and interval
  label text never crosses IPC and is refilled
  locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  ingest verdict is fabricated.

Space: radar ingest judgement travels under the
signal's own Space envelope (empty space travels
under global_legacy so the core itself judges the
rejection). The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``radar_ingest_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``radar.ingest``; the default client is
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

METHODS = frozenset({
    "validate",
    "require_space",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "radar-ingest-judgement.ts"
)


class RadarIngestContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RadarIngestRefusalError(RadarIngestContractError):
    """The TS radar ingest core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        from src.common.radar_value import judged_radar_params
        self.params = judged_radar_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Container/overlong garbage reads the global bucket, never a
    str() repr (secrets included) into the IPC envelope."""
    from src.common.radar_value import judged_radar_space
    return judged_radar_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.radar_value import (
        judged_radar_method, judged_radar_params)
    judged_method = judged_radar_method(method, METHODS)
    if judged_method is None:
        raise RadarIngestContractError("unknown radar ingest method")
    judged_params = judged_radar_params(params)
    if judged_params is None:
        raise RadarIngestContractError("radar ingest params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.radar_value import radar_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = radar_error_parts(error, "radar ingest core refused")
    if parts["name"] == "RadarIngestCoreError" and parts["reason"]:
        raise RadarIngestRefusalError(parts["reason"], parts["message"], parts["params"])
    raise RadarIngestContractError(f"{parts['name']}: {parts['message']}")


class RadarIngestClient:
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
                "radar ingest sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``radar.ingest`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.radar_value import (
            judged_radar_method, judged_radar_params,
            judged_radar_space, radar_error_parts)
        space_id = judged_radar_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "radar ingest op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "radar.ingest",
                {
                    "space_id": space_id,
                    "op": judged_radar_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_radar_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "RadarIngestCoreError":
                return {"ok": False, "error": radar_error_parts({
                    "name": "RadarIngestCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "radar ingest core refused")}
            raise SidecarUnavailableError(
                "radar ingest sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "radar ingest sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RadarIngestClient | None = None


def default_client() -> RadarIngestClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RadarIngestClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_RADAR_INGEST_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RadarIngestClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RadarIngestClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: RadarIngestClient | None = None


def resident_test_client() -> RadarIngestClient:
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
        f'import {{ dispatchRadarIngest }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchRadarIngest(req);"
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
                    "radar ingest resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "radar ingest resident test driver closed")
            return json.loads(line)

    _resident_client = RadarIngestClient(transport)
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
