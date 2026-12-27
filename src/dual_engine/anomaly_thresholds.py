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

from src.common.threshold_value import (
    judged_threshold_method,
    judged_threshold_params,
    judged_threshold_space,
    threshold_count_or_none,
    threshold_error_parts,
    threshold_indices_or_none,
    threshold_number_or_none,
    threshold_rows_or_none,
    threshold_status_or_none,
    threshold_text_or_none,
    threshold_verdict_or_none,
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
    """Envelope Space: judged explicit space, else global bucket.

    threshold-check: a container space stringified (secret
    fields included) into the envelope and a huge space
    rode; garbage now reads the global bucket."""
    return judged_threshold_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    threshold-check: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret
    params rode, huge space rode. All judged fail-closed,
    nothing echoes."""
    judged_method = judged_threshold_method(method, METHODS)
    if judged_method is None:
        raise AnomalyThresholdsContractError(
            "unknown anomaly thresholds method")
    judged_space = judged_threshold_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_threshold_params(params)
    if judged_params is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise AnomalyThresholdsContractError(
            "anomaly thresholds core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = threshold_error_parts(response.get("error"))
    if parts["name"] == "AnomalyThresholdsCoreError" \
            and parts["reason"]:
        raise AnomalyThresholdsRefusalError(
            parts["reason"], parts["message"])
    raise AnomalyThresholdsContractError(
        f"{parts['name']}: {parts['message']}")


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
                "anomaly thresholds sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``metrics.anomaly_thresholds`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # threshold-check: garbage envelope fields rode IPC
        # construction (secret included), a non-mapping
        # outcome crashed, sidecar exceptions echoed raw.
        # Garbage raises before the call (zero sidecar
        # touch); exceptions keep only the type name, typed
        # TS refusal maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "anomaly thresholds op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_threshold_space(request.get("space_id"))
        method = judged_threshold_method(
            request.get("method"), METHODS)
        params = judged_threshold_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "anomaly thresholds op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "metrics.anomaly_thresholds",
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
                    "AnomalyThresholdsCoreError":
                return {"ok": False, "error": {
                    "name": "AnomalyThresholdsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "anomaly thresholds sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "anomaly thresholds sidecar unavailable: "
                "malformed outcome")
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
        # threshold-check: a container/huge verdict message
        # echoed raw; only bounded single-line text surfaces.
        message = threshold_text_or_none(
            verdict.get("message"), 2000)
        name = threshold_text_or_none(error, 128)
        raise _error_classes().get(name or "", ValueError)(
            message or f"anomaly thresholds failed: {name or 'error'}")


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


def _judged_verdict(value: Any) -> dict[str, Any]:
    verdict = threshold_verdict_or_none(value)
    if verdict is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds core refused: malformed verdict")
    _raise_verdict_error(verdict)
    return verdict


def _judged_number(value: Any) -> float | None:
    if value is None:
        return None
    number = threshold_number_or_none(value)
    if number is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds core refused: malformed verdict")
    return number


def _judged_count(value: Any) -> int:
    count = threshold_count_or_none(value)
    if count is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds core refused: malformed verdict")
    return count


def _judged_indices(value: Any, upper: int) -> list[int]:
    indices = threshold_indices_or_none(value, upper)
    if indices is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds core refused: malformed verdict")
    return indices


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
    dates and assignee ids refill locally by index.

    threshold-check: tampered spend/task/load rows and
    tampered verdicts crashed or echoed; rows, verdict
    status/counts/thresholds/indices are now judged
    fail-closed before any refill."""
    if not isinstance(spend, Mapping) or not callable(cycle_hours) \
            or threshold_text_or_none(completed_status, 128) is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds input must be judged rows")
    daily = threshold_rows_or_none(spend.get("daily"))
    task_rows = threshold_rows_or_none(tasks)
    load_rows = threshold_rows_or_none(load)
    if daily is None or task_rows is None or load_rows is None \
            or any("cost_known_part" not in day for day in daily) \
            or any("open" not in row or "assignee_id" not in row
                   for row in load_rows):
        raise AnomalyThresholdsContractError(
            "anomaly thresholds input must be judged rows")
    parts = [day["cost_known_part"] for day in daily]
    # Fact extraction for the percentile authority, in
    # the old order: the deleted ``part or 0.0`` list.
    daily_costs = [part or 0.0 for part in parts]
    verdict = _judged_verdict(default_client().call(
        "daily", GLOBAL_SPACE, {
            "parts": [_numeric_fact(part) for part in parts],
            "p90": _percentile_outcome(daily_costs, 90),
            "p50": _percentile_outcome(daily_costs, 50),
        }))
    status = threshold_status_or_none(
        verdict.get("status"), {"ok", "insufficient_sample"})
    if status is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds core refused: malformed verdict")
    if status == "ok":
        flagged = _judged_indices(
            verdict.get("flagged_indices"), len(daily))
        dates = [threshold_text_or_none(daily[i].get("date"), 64)
                 for i in flagged]
        if any(date is None for date in dates):
            raise AnomalyThresholdsContractError(
                "anomaly thresholds input must be judged rows")
        daily_anomaly: dict[str, Any] = {
            "status": "ok",
            "sample_days": _judged_count(verdict.get("sample_days")),
            "threshold_known_cost": _judged_number(
                verdict.get("threshold_known_cost")),
            "flagged_dates": dates,
        }
    else:
        daily_anomaly = {
            "status": "insufficient_sample",
            "sample_days": _judged_count(verdict.get("sample_days")),
            "required_days": _judged_count(
                verdict.get("required_days")),
            "threshold_known_cost": None,
            "flagged_dates": [],
        }

    cycles = [hours for task in task_rows
              if task.get("status") == completed_status
              for hours in [cycle_hours(task)] if hours is not None]
    verdict = _judged_verdict(default_client().call(
        "cycle", GLOBAL_SPACE, {
            "cycles": [_numeric_fact(hours) for hours in cycles],
            "p90": _percentile_outcome(cycles, 90),
        }))
    cycle_status = threshold_status_or_none(
        verdict.get("status"), {"ok", "insufficient_sample"})
    if cycle_status is None:
        raise AnomalyThresholdsContractError(
            "anomaly thresholds core refused: malformed verdict")
    cycle_anomaly = {
        "status": cycle_status,
        "sample": _judged_count(verdict.get("sample")),
        "p90_hours": _judged_number(verdict.get("p90_hours")),
        "over_p90_count": _judged_count(
            verdict.get("over_p90_count")),
    }

    opens = [row["open"] for row in load_rows]
    verdict = _judged_verdict(default_client().call(
        "load", GLOBAL_SPACE, {
            "opens": [_numeric_fact(value) for value in opens],
            "p50": _percentile_outcome(opens, 50),
        }))
    overloaded = _judged_indices(
        verdict.get("overloaded_indices"), len(load_rows))
    assignees = [threshold_text_or_none(
        load_rows[i].get("assignee_id"), 256) for i in overloaded]
    if any(assignee is None for assignee in assignees):
        raise AnomalyThresholdsContractError(
            "anomaly thresholds input must be judged rows")
    return {
        "daily_cost": daily_anomaly,
        "cycle": cycle_anomaly,
        "load": {
            "threshold_open": _judged_number(
                verdict.get("threshold_open")),
            "overloaded": assignees,
        },
    }
