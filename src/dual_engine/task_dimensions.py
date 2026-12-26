"""Python calling contract for the dual-engine task
dimensions core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Task completion / cycle / dimension aggregation
  judgement (terminal-basis completion rate with null
  rate when no terminal tasks; completed-cycle sample
  with missing-time exclusions, p50/p90 and mean;
  status distribution; per-assignee and per-Space
  groups in sorted order) lives ONLY in the
  TypeScript core ``sidecar/src/task-dimensions.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules
  -- the former Python judgement in
  ``src/common/metrics_registry.py`` _completion /
  _cycle_stats / task_dimension_aggregate was deleted
  when this contract landed; those functions are now
  thin adapters that call the judge_* functions below,
  which extract typed facts in the old order
  (percentile outcome facts from the numpy percentile
  authority, so extraction and refusal errors
  interleave exactly as before). Ledger rows stay
  Python single truth; only typed facts cross IPC --
  status category codes, opaque status/assignee/Space
  indices with sort ranks, cycle hours and percentile
  outcomes. Status, assignee and Space strings refill
  locally by index; no task id, Space id, assignee
  id, user content or credential crosses.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  metrics verdict is fabricated.

Space: ledger rows arrive already scope-filtered and
the metrics endpoint carries no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``task_dimensions_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``metrics.task_dimensions``; the default client is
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

METHODS = frozenset({"completion", "cycle", "dimensions"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "task-dimensions.ts"
)


class TaskDimensionsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class TaskDimensionsRefusalError(TaskDimensionsContractError):
    """The TS task dimensions core refused; ``reason``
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
        raise TaskDimensionsContractError(
            f"unknown task dimensions method: {method}")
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
        error.get("message") or "task dimensions core refused")
    reason = error.get("reason")
    if name == "TaskDimensionsCoreError" \
            and isinstance(reason, str) and reason:
        raise TaskDimensionsRefusalError(reason, message)
    raise TaskDimensionsContractError(f"{name}: {message}")


class TaskDimensionsClient:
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
                f"task dimensions sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``metrics.task_dimensions`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "task dimensions op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "metrics.task_dimensions",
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
                    "TaskDimensionsCoreError":
                return {"ok": False, "error": {
                    "name": "TaskDimensionsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "task dimensions sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: TaskDimensionsClient | None = None


def default_client() -> TaskDimensionsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = TaskDimensionsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_TASK_DIMENSIONS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> TaskDimensionsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return TaskDimensionsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: TaskDimensionsClient | None = None


def resident_test_client() -> TaskDimensionsClient:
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
        f'import {{ dispatchTaskDimensions }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchTaskDimensions(req);"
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
                    "task dimensions resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "task dimensions resident test driver closed")
            return json.loads(line)

    _resident_client = TaskDimensionsClient(transport)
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
        **_ERROR_CLASSES,
        "ImportError": ImportError,
        "PercentileError": PercentileError,
    }


def _raise_verdict_error(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise _error_classes().get(error, ValueError)(
            verdict.get("message")
            or f"task dimensions failed: {error}")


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


def _cycle_outcomes(cycles: list[float]) -> dict[str, Any]:
    if not cycles:
        return {"p50": {"t": "value", "v": 0.0},
                "p90": {"t": "value", "v": 0.0}}
    return {"p50": _percentile_outcome(cycles, 50),
            "p90": _percentile_outcome(cycles, 90)}


def _hours_fact(hours: float | None) -> Any:
    """Cycle hours fact: finite float, None, or "inf"
    (extreme epoch difference overflowed; JSON has no
    Infinity and the percentile authority refuses it)."""
    if hours is None:
        return None
    return hours if math.isfinite(hours) else "inf"


def _decode(value: Any) -> float | None:
    return None if value is None else float(value)


def _decode_completion(verdict: dict[str, Any]) -> dict[str, Any]:
    return {
        "total": verdict["total"],
        "completed": verdict["completed"],
        "failed": verdict["failed"],
        "cancelled": verdict["cancelled"],
        "terminal": verdict["terminal"],
        "open": verdict["open"],
        "completion_rate_terminal": _decode(
            verdict["completion_rate_terminal"]),
        "completion_rate_all": _decode(
            verdict["completion_rate_all"]),
    }


def _decode_cycle(verdict: dict[str, Any]) -> dict[str, Any]:
    return {
        "sample": verdict["sample"],
        "excluded_no_time": verdict["excluded_no_time"],
        "p50_hours": _decode(verdict["p50_hours"]),
        "p90_hours": _decode(verdict["p90_hours"]),
        "mean_hours": _decode(verdict["mean_hours"]),
    }


# Status category codes (typed facts): 0 completed,
# 1 failed, 2 cancelled, 3 open, 4 other. Extraction
# mirrors the deleted loops: equality counts first,
# open-set membership (which hashes every status)
# after, so an unhashable status raises TypeError in
# the same order as before.
def _status_codes(statuses: list[Any], completed: str,
                  failed: str, cancelled: str,
                  open_set: Any) -> list[int]:
    codes: list[int | None] = []
    for status in statuses:
        if status == completed:
            codes.append(0)
        elif status == failed:
            codes.append(1)
        elif status == cancelled:
            codes.append(2)
        else:
            codes.append(None)
    out: list[int] = []
    for status, code in zip(statuses, codes, strict=True):
        is_open = status in open_set
        out.append(code if code is not None else (3 if is_open else 4))
    return out


def judge_completion(tasks: Any, completed: str, failed: str,
                     cancelled: str, open_set: Any) -> dict[str, Any]:
    """Completion verdict from the TS core. Fail closed."""
    len(tasks)  # deleted Python read total first
    statuses = [task.get("status") for task in tasks]
    codes = _status_codes(statuses, completed, failed,
                          cancelled, open_set)
    verdict = default_client().call(
        "completion", GLOBAL_SPACE, {"codes": codes})
    _raise_verdict_error(verdict)
    return _decode_completion(verdict)


def judge_cycle(tasks: Any, cycle_hours: Any,
                completed: str) -> dict[str, Any]:
    """Cycle-stats verdict from the TS core. Fail closed.
    Cycle eligibility is the stringified status equalling
    completed, exactly as the deleted Python tested it."""
    hours: list[float | None] = []
    for task in tasks:
        if str(task.get("status") or "") != completed:
            continue
        hours.append(cycle_hours(task))
    cycles = [h for h in hours if h is not None]
    verdict = default_client().call("cycle", GLOBAL_SPACE, {
        "hours": [_hours_fact(h) for h in hours],
        **_cycle_outcomes(cycles)})
    _raise_verdict_error(verdict)
    return _decode_cycle(verdict)


def judge_dimensions(tasks: Any, assignee_id: Any,
                     cycle_hours: Any, completed: str,
                     failed: str, cancelled: str,
                     open_set: Any) -> dict[str, Any]:
    """Dimension aggregation verdict from the TS core.
    Fail closed. Typed facts only; status, assignee and
    Space strings refill locally by opaque index."""
    statuses: list[Any] = []
    status_keys: list[str] = []
    assignee_keys: list[str] = []
    space_keys: list[str] = []
    for task in tasks:
        status = task.get("status")
        statuses.append(status)
        status_keys.append(str(status or "unknown"))
        assignee_keys.append(assignee_id(task))
        space_keys.append(str(task.get("space_id") or "") or "no_space")

    def index_rank(keys: list[str]) -> tuple[list[str], list[int], list[int]]:
        names: list[str] = []
        seen: dict[str, int] = {}
        indices: list[int] = []
        for key in keys:
            if key not in seen:
                seen[key] = len(names)
                names.append(key)
            indices.append(seen[key])
        rank_of = {name: rank for rank, name in enumerate(sorted(names))}
        return names, indices, [rank_of[key] for key in keys]

    status_names, status_idx, status_rank = index_rank(status_keys)
    assignee_names, assignee_idx, assignee_rank = index_rank(assignee_keys)
    space_names, space_idx, space_rank = index_rank(space_keys)

    # Overall-cycle extraction in task order (the deleted
    # evaluation order: distribution, overall cycle, then
    # groups); cycle eligibility via the stringified
    # status key, equivalent to str(status or "").
    hours: list[float | None] = []
    cycle_completed: list[bool] = []
    for task, key in zip(tasks, status_keys, strict=True):
        eligible = key == completed
        cycle_completed.append(eligible)
        hours.append(cycle_hours(task) if eligible else None)

    # Category codes with unhashable flags: the deleted
    # group completion hashed every status in sorted
    # group order; the TS core surfaces that TypeError
    # per group, so extraction only flags it here.
    codes: list[int | None] = []
    for status in statuses:
        if status == completed:
            codes.append(0)
        elif status == failed:
            codes.append(1)
        elif status == cancelled:
            codes.append(2)
        else:
            codes.append(None)
    rows: list[dict[str, Any]] = []
    for i, status in enumerate(statuses):
        try:
            is_open = status in open_set
            unhashable = False
            unhashable_type = ""
        except TypeError:
            is_open = False
            unhashable = True
            unhashable_type = type(status).__name__
        code = codes[i]
        rows.append({
            "code": code if code is not None else (3 if is_open else 4),
            "status_index": status_idx[i],
            "status_rank": status_rank[i],
            "assignee_index": assignee_idx[i],
            "assignee_rank": assignee_rank[i],
            "space_index": space_idx[i],
            "space_rank": space_rank[i],
            "cycle_completed": cycle_completed[i],
            "hours": _hours_fact(hours[i]),
            "unhashable": unhashable,
            "unhashable_type": unhashable_type,
        })

    def group_facts(indices: list[int], names: list[str]) -> list[dict[str, Any]]:
        out = []
        for rank, name in enumerate(sorted(names)):
            index = names.index(name)
            cycles = [hours[i] for i in range(len(rows))
                      if indices[i] == index
                      and cycle_completed[i] and hours[i] is not None]
            out.append({"index": index, "rank": rank,
                        **_cycle_outcomes(cycles)})
        return out

    overall_cycles = [h for h, eligible in zip(hours, cycle_completed, strict=True)
                      if eligible and h is not None]
    verdict = default_client().call("dimensions", GLOBAL_SPACE, {
        "rows": rows,
        "overall": _cycle_outcomes(overall_cycles),
        "assignee_groups": group_facts(assignee_idx, assignee_names),
        "space_groups": group_facts(space_idx, space_names),
    })
    _raise_verdict_error(verdict)

    def groups(verdict_rows: list[dict[str, Any]], key: str,
               names: list[str]) -> list[dict[str, Any]]:
        return [{key: names[row["index"]],
                 **_decode_completion(row),
                 "cycle": _decode_cycle(row["cycle"])}
                for row in verdict_rows]

    return {
        "status_distribution": {
            status_names[index]: count
            for index, count in verdict["status_distribution"]},
        "cycle": _decode_cycle(verdict["cycle"]),
        "by_assignee": groups(
            verdict["by_assignee"], "assignee_id", assignee_names),
        "by_space": groups(
            verdict["by_space"], "space_id", space_names),
    }
