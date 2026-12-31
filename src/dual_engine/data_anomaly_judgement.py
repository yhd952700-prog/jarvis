"""Python calling contract for the dual-engine
data anomaly judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The anomaly-rule verdicts (formerly ``evaluate``
  gates in ``src/data_ops/anomaly_rules.py``: Space
  gate, rules / series shape and cap gates, now
  selection, rule metric / op whitelist and
  threshold / cooldown numeric gates, series
  numeric and finite filtering, threshold and
  z-score firing, and same-Space same-rule cooldown
  suppression selection) live ONLY in the
  TypeScript core
  ``sidecar/src/data-anomaly-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement in
  ``src/data_ops/anomaly_rules.py`` was deleted when
  this contract landed; that call site is now a
  thin adapter probing in the old order staged per
  phase (space, rules shape, series shape, stamp,
  per-rule dict / metric-op / numbers, per-rule
  points shape / points-fires, cooldown gate /
  decide -- legacy short-circuits keep their exact
  probe sequence) and extracting typed facts only
  (probe outcomes, op classes, numeric facts).
  Space and metric text never cross IPC; values
  and error text are rendered locally, and the
  JSON cooldown ledger execution stays in Python.
  The module only produces payloads; external
  sending stays behind the alert_push authority
  and approval gate, with no send path here.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  anomaly verdict is fabricated either way.

Space: calls travel under the caller's real Space
envelope (the judgement is Space-scoped; the
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``data_anomaly_space_id`` that disagrees). An
invalid Space claim travels under the
``global_legacy`` bucket so the TS core, not a
local copy, refuses it with the legacy error.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``data.anomaly``; the default client is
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

from src.common.anomaly_value import (
    anomaly_error_parts,
    anomaly_verdict_or_none,
    judged_anomaly_method,
    judged_anomaly_params,
    judged_anomaly_space,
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

METHODS = frozenset({"evaluate"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "data-anomaly-judgement.ts"
)


class DataAnomalyContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DataAnomalyRefusalError(DataAnomalyContractError):
    """The TS data anomaly core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_anomaly_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    anomaly-check: a container space stringified (secret
    fields included) into the envelope and a huge space
    rode; garbage now reads the global bucket."""
    return judged_anomaly_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    anomaly-check: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret
    params rode, huge space rode. All judged fail-closed,
    nothing echoes."""
    judged_method = judged_anomaly_method(method, METHODS)
    if judged_method is None:
        raise DataAnomalyContractError(
            "unknown data anomaly method")
    judged_space = judged_anomaly_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_anomaly_params(params)
    if judged_params is None:
        raise DataAnomalyContractError(
            "data anomaly params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise DataAnomalyContractError(
            "data anomaly core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = anomaly_error_parts(response.get("error"))
    if parts["name"] == "DataAnomalyCoreError" \
            and parts["reason"]:
        raise DataAnomalyRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise DataAnomalyContractError(
        f"{parts['name']}: {parts['message']}")


class DataAnomalyClient:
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
                "data anomaly sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``data.anomaly`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # anomaly-check: garbage envelope fields rode IPC
        # construction (secret included), a non-mapping
        # outcome crashed, sidecar exceptions echoed raw.
        # Garbage raises before the call (zero sidecar
        # touch); exceptions keep only the type name, typed
        # TS refusal maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "data anomaly op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_anomaly_space(request.get("space_id"))
        method = judged_anomaly_method(
            request.get("method"), METHODS)
        params = judged_anomaly_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "data anomaly op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "data.anomaly",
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
                    "DataAnomalyCoreError":
                return {"ok": False, "error": {
                    "name": "DataAnomalyCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "data anomaly sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "data anomaly sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DataAnomalyClient | None = None


def default_client() -> DataAnomalyClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DataAnomalyClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_DATA_ANOMALY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DataAnomalyClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DataAnomalyClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: DataAnomalyClient | None = None


def resident_test_client() -> DataAnomalyClient:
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
        f'import {{ dispatchDataAnomaly }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchDataAnomaly(req);"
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
                    "data anomaly resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "data anomaly resident test driver closed")
            return json.loads(line)

    _resident_client = DataAnomalyClient(transport)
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
    judged_params = judged_anomaly_params(params)
    if judged_params is None:
        raise DataAnomalyContractError(
            "data anomaly params must be a mapping")
    verdict = anomaly_verdict_or_none(default_client().call(
        method, space_id, judged_params))
    if verdict is None:
        raise DataAnomalyContractError(
            "data anomaly core refused: malformed verdict")
    return verdict
