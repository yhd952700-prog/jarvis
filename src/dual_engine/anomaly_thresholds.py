"""Python calling contract for the dual-engine anomaly
thresholds core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Anomaly-thresholds judgement (daily known-cost
  anomaly needs >= 7 days with volume, threshold
  max(p90, 2 x p50); completed-cycle anomaly counts
  cycles over the p90; employee-load anomaly flags
  open counts at or over max(5, 2 x median open);
  insufficient samples stated honestly) lives ONLY in the TypeScript core
  ``sidecar/src/anomaly-thresholds.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/common/metrics_registry.py`` _anomalies
  was deleted when this contract landed; that function
  is now a thin adapter that calls ``judge_anomalies``
  below, which extracts typed facts section by section
  in the old order (daily, cycle, load -- percentile
  outcome facts from the numpy percentile authority,
  so extraction and refusal errors interleave exactly
  as before). Ledger rows stay Python single truth;
  only typed facts cross IPC -- numeric daily-cost
  parts, cycle hours, open counts and percentile
  outcomes. Dates and assignee ids refill locally by
  flagged index; no task id, Space id, model name,
  date, user content or credential crosses.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  anomaly verdict is fabricated.

Space: ledger rows arrive already scope-filtered and
the metrics endpoint carries no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``anomaly_thresholds_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``metrics.anomaly_thresholds``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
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

METHODS = frozenset({"daily", "cycle", "load"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "anomaly-thresholds.ts"
)


class AnomalyThresholdsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AnomalyThresholdsRefusalError(AnomalyThresholdsContractError):
    """The TS anomaly thresholds core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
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
        raise AnomalyThresholdsContractError(
            f"unknown anomaly thresholds method: {method}")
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
        error.get("message") or "anomaly thresholds core refused")
    reason = error.get("reason")
    if name == "AnomalyThresholdsCoreError" \
            and isinstance(reason, str) and reason:
        raise AnomalyThresholdsRefusalError(reason, message)
    raise AnomalyThresholdsContractError(f"{name}: {message}")


class AnomalyThresholdsClient:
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
                f"anomaly thresholds sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``metrics.anomaly_thresholds`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "anomaly thresholds op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "metrics.anomaly_thresholds",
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
                    "AnomalyThresholdsCoreError":
                return {"ok": False, "error": {
                    "name": "AnomalyThresholdsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "anomaly thresholds sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: AnomalyThresholdsClient | None = None


def default_client() -> AnomalyThresholdsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = AnomalyThresholdsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_ANOMALY_THRESHOLDS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> AnomalyThresholdsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return AnomalyThresholdsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: AnomalyThresholdsClient | None = None


def resident_test_client() -> AnomalyThresholdsClient:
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
        f'import {{ dispatchAnomalyThresholds }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchAnomalyThresholds(req);"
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
                    "anomaly thresholds resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "anomaly thresholds resident test driver closed")
            return json.loads(line)

    _resident_client = AnomalyThresholdsClient(transport)
    return _resident_client


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "AttributeError": AttributeError,
    "ZeroDivisionError": ZeroDivisionError,
    "IndexError": IndexError,
    "KeyError": KeyError,
}


def _error_classes() -> dict[str, type[Exception]]:
    from src.common.percentile import PercentileError

    return {
        "ValueError": ValueError,
        "TypeError": TypeError,
        "OverflowError": OverflowError,
        "AttributeError": AttributeError,
        "ZeroDivisionError": ZeroDivisionError,
        "IndexError": IndexError,
        "KeyError": KeyError,
        "ImportError": ImportError,
        "PercentileError": PercentileError,
    }


def _raise_verdict_error(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise _error_classes().get(error, ValueError)(
            verdict.get("message")
            or f"anomaly thresholds failed: {error}")


_SAFE_INT = 2**53 - 1


def _numeric_fact(value: Any) -> dict[str, Any]:
    """Fact capture: a numeric fact, None, or an opaque
    other (type only, never content). No conversion is
    attempted, so capture itself cannot raise where the
    deleted Python would not."""
    if value is None:
        return {"t": "none"}
    if isinstance(value, bool):
        return {"t": "bool", "v": value}
    if isinstance(value, int):
        if abs(value) <= _SAFE_INT:
            return {"t": "int", "v": value}
        return {"t": "bigint", "text": str(value)}
    if isinstance(value, float):
        if math.isfinite(value):
            return {"t": "float", "v": value}
        repr_text = "nan" if math.isnan(value) else (
            "inf" if value > 0 else "-inf")
        return {"t": "nonfinite", "repr": repr_text}
    return {"t": "other"}


def _percentile_outcome(values: Any, percent: int) -> dict[str, Any]:
    """Percentile outcome fact from the numpy percentile
    authority: the value, or its refusal (class +
    message) for the TS core to surface exactly where
    the deleted Python would have raised."""
    from src.common.percentile import percentile

    try:
        return {"t": "value", "v": percentile(values, percent)}
    except Exception as exc:  # refusal fact, surfaced by verdict
        return {"t": "error", "class": type(exc).__name__,
                "message": str(exc)}


def _decode(value: Any) -> float | None:
    return None if value is None else float(value)


def judge_anomalies(
    spend: dict[str, Any],
    tasks: Any,
    load: Any,
    cycle_hours: Any,
    completed_status: str,
) -> dict[str, Any]:
    """Anomaly-thresholds verdicts from the TS core, in
    the deleted Python's section order (daily, cycle,
    load) so extraction and refusal errors interleave
    exactly as before. Fail closed. Typed facts only;
    dates and assignee ids refill locally by index."""
    daily = spend["daily"]
    parts = [day["cost_known_part"] for day in daily]
    # Fact extraction for the percentile authority, in
    # the old order: the deleted ``part or 0.0`` list.
    daily_costs = [part or 0.0 for part in parts]
    verdict = default_client().call("daily", GLOBAL_SPACE, {
        "parts": [_numeric_fact(part) for part in parts],
        "p90": _percentile_outcome(daily_costs, 90),
        "p50": _percentile_outcome(daily_costs, 50),
    })
    _raise_verdict_error(verdict)
    if verdict["status"] == "ok":
        daily_anomaly: dict[str, Any] = {
            "status": "ok",
            "sample_days": verdict["sample_days"],
            "threshold_known_cost": _decode(
                verdict["threshold_known_cost"]),
            "flagged_dates": [
                daily[index]["date"]
                for index in verdict["flagged_indices"]
            ],
        }
    else:
        daily_anomaly = {
            "status": "insufficient_sample",
            "sample_days": verdict["sample_days"],
            "required_days": verdict["required_days"],
            "threshold_known_cost": None,
            "flagged_dates": [],
        }

    cycles = [hours for task in tasks
              if task.get("status") == completed_status
              for hours in [cycle_hours(task)] if hours is not None]
    verdict = default_client().call("cycle", GLOBAL_SPACE, {
        "cycles": [_numeric_fact(hours) for hours in cycles],
        "p90": _percentile_outcome(cycles, 90),
    })
    _raise_verdict_error(verdict)
    cycle_anomaly = {
        "status": verdict["status"],
        "sample": verdict["sample"],
        "p90_hours": _decode(verdict["p90_hours"]),
        "over_p90_count": verdict["over_p90_count"],
    }

    opens = [row["open"] for row in load]
    verdict = default_client().call("load", GLOBAL_SPACE, {
        "opens": [_numeric_fact(value) for value in opens],
        "p50": _percentile_outcome(opens, 50),
    })
    _raise_verdict_error(verdict)
    return {
        "daily_cost": daily_anomaly,
        "cycle": cycle_anomaly,
        "load": {
            "threshold_open": _decode(verdict["threshold_open"]),
            "overloaded": [
                load[index]["assignee_id"]
                for index in verdict["overloaded_indices"]
            ],
        },
    }
