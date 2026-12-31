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
    from src.common.task_value import task_contract_space
    return task_contract_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.task_value import (
        task_contract_method, task_contract_params)
    judged_method = task_contract_method(method, METHODS)
    if judged_method is None:
        raise TaskDimensionsContractError(
            "unknown task dimensions method")
    judged_params = task_contract_params(params)
    if judged_params is None:
        raise TaskDimensionsContractError(
            "task dimensions params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.task_value import task_contract_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = task_contract_error_parts(
        error, "task dimensions core refused")
    if parts["name"] == "TaskDimensionsCoreError" and parts["reason"]:
        raise TaskDimensionsRefusalError(parts["reason"], parts["message"])
    raise TaskDimensionsContractError(
        f"{parts['name']}: {parts['message']}")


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
                "task dimensions sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``metrics.task_dimensions`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.task_value import (
            task_contract_error_parts, task_contract_method,
            task_contract_params, task_contract_space)
        space_id = task_contract_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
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
                    "op": task_contract_method(
                        request.get("method"), METHODS) or "",
                    "payload": task_contract_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "TaskDimensionsCoreError":
                return {"ok": False, "error": task_contract_error_parts({
                    "name": "TaskDimensionsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "task dimensions core refused")}
            raise SidecarUnavailableError(
                "task dimensions sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "task dimensions sidecar unavailable: malformed outcome")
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
    from src.common.task_value import task_mapping, task_text
    # Judge the raw error field first (ci38-chat): the TS
    # success verdict is {"error": null, ...}, and task_mapping
    # also cleans a secret/shadow error string to None, so
    # checking the judged mapping raised on every success and
    # usage metrics could never decode.  Raw None/absent is
    # success; any other raw value is an error verdict, and an
    # unjudgeable one still raises, never decodes as success.
    raw_error = verdict.get("error") if type(verdict) is dict \
        else "invalid"
    if raw_error is None:
        return
    judged = task_mapping(verdict)
    error = task_text(judged.get("error"), 128)
    if not error:
        raise ValueError("task dimensions failed")
    raise _error_classes().get(error, ValueError)(
        task_text(judged.get("message"))
        or "task dimensions failed")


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
                "message": type(exc).__name__}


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
    from src.common.task_value import task_number_or_none
    return task_number_or_none(value)


def _decode_completion(verdict: dict[str, Any]) -> dict[str, Any]:
    from src.common.task_value import task_count, task_mapping
    verdict = task_mapping(verdict)
    counts = {name: task_count(verdict.get(name)) for name in (
        "total", "completed", "failed", "cancelled",
        "terminal", "open")}
    # A tampered verdict fabricated counts/rates that never
    # reconciled (completed > total, rate 9.5) (task-check-d).
    # Terminal is its parts; open+terminal cannot exceed total
    # (the remainder is the other category); rates must match
    # the counts they claim (producer rounds to 4 decimals).
    if (counts["completed"] + counts["failed"]
            + counts["cancelled"] != counts["terminal"]
            or counts["terminal"] + counts["open"] > counts["total"]):
        counts = dict.fromkeys(counts, 0)

    def rate(value: Any, numerator: int, denominator: int,
             empty: Any) -> Any:
        decoded = _decode(value)
        if denominator == 0:
            return empty if decoded in (None, 0.0) else None
        if decoded is None or not 0.0 <= decoded <= 1.0:
            return None
        if abs(decoded - numerator / denominator) > 0.00006:
            return None
        return decoded

    return {
        **counts,
        "completion_rate_terminal": rate(
            verdict.get("completion_rate_terminal"),
            counts["completed"], counts["terminal"], None),
        "completion_rate_all": rate(
            verdict.get("completion_rate_all"),
            counts["completed"], counts["total"], 0.0),
    }


def _decode_cycle(verdict: dict[str, Any]) -> dict[str, Any]:
    from src.common.task_value import task_count, task_mapping
    verdict = task_mapping(verdict)
    sample = task_count(verdict.get("sample"))
    p50 = _decode(verdict.get("p50_hours"))
    p90 = _decode(verdict.get("p90_hours"))
    mean = _decode(verdict.get("mean_hours"))
    # Negative hours and p50 > p90 fabricated cycle stats (d).
    if any(v is not None and v < 0 for v in (p50, p90, mean)) \
            or (p50 is not None and p90 is not None and p50 > p90) \
            or (sample == 0 and any(
                v not in (None, 0.0) for v in (p50, p90, mean))):
        p50 = p90 = mean = None
    return {
        "sample": sample,
        "excluded_no_time": task_count(
            verdict.get("excluded_no_time")),
        "p50_hours": p50,
        "p90_hours": p90,
        "mean_hours": mean,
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
    # Exact str only: an evil str subclass eq/hash hook crashed
    # extraction with the secret in the error (task-check-d).
    from src.common.task_value import task_key_text
    out: list[int] = []
    for status in statuses:
        # Encoded status spelling read unknown (task-check-i);
        # judgement delegates to the task authority.
        if type(status) is str:
            status = task_key_text(status, "")
        if type(status) is not str or not status:
            out.append(4)
        elif status == completed:
            out.append(0)
        elif status == failed:
            out.append(1)
        elif status == cancelled:
            out.append(2)
        else:
            try:
                is_open = status in open_set
            except Exception:
                is_open = False
            out.append(3 if is_open is True else 4)
    return out


def judge_completion(tasks: Any, completed: str, failed: str,
                     cancelled: str, open_set: Any) -> dict[str, Any]:
    """Completion verdict from the TS core. Fail closed."""
    len(tasks)  # deleted Python read total first
    from src.common.task_value import task_mapping
    statuses = [task_mapping(task).get("status") for task in tasks]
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
    from src.common.task_value import task_key_text, task_mapping
    for task in tasks:
        if task_key_text(task_mapping(task).get("status"), "") != completed:
            continue
        hours.append(cycle_hours(task))
    cycles = [h for h in hours if h is not None]
    verdict = default_client().call("cycle", GLOBAL_SPACE, {
        "hours": [_hours_fact(h) for h in hours],
        **_cycle_outcomes(cycles)})
    _raise_verdict_error(verdict)
    return _decode_cycle(verdict)


def _distribution(verdict: Any, names: list[str]):
    from src.common.task_value import task_index_or_none, task_mapping
    rows = task_mapping(verdict).get("status_distribution")
    if type(rows) is not list or len(rows) > 10000:
        return []
    out = []
    seen = set()
    for row in rows:
        if type(row) not in (list, tuple) or len(row) != 2:
            continue
        # Garbage index/count clamped to 0 fabricated the first
        # status row; duplicates overwrote counts (task-check-c).
        index = task_index_or_none(row[0], len(names))
        if (index is None or index in seen
                or type(row[1]) is not int
                or not 0 <= row[1] <= 1000000000):
            continue
        seen.add(index)
        out.append((index, row[1]))
    return out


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
    from src.common.task_value import task_key_text, task_mapping
    for task in tasks:
        row = task_mapping(task)
        status = row.get("status")
        statuses.append(status)
        status_keys.append(task_key_text(status, "unknown"))
        assignee_keys.append(task_key_text(assignee_id(task), "unassigned"))
        space_keys.append(task_key_text(row.get("space_id"), "no_space"))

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
    codes = _status_codes(statuses, completed, failed,
                          cancelled, open_set)
    rows: list[dict[str, Any]] = []
    for i, status in enumerate(statuses):
        unhashable = type(status) in (list, dict, set)
        unhashable_type = (
            task_key_text(type(status).__name__, "other")
            if unhashable else "")
        rows.append({
            "code": codes[i],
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
    verdict = verdict if isinstance(verdict, Mapping) else {}

    def groups(verdict_rows: Any, key: str,
               names: list[str]) -> list[dict[str, Any]]:
        from src.common.task_value import task_index_or_none, task_mapping
        out = []
        if type(verdict_rows) is not list or len(verdict_rows) > 10000:
            return out
        seen = set()
        for raw in verdict_rows:
            row = task_mapping(raw)
            index = task_index_or_none(row.get("index"), len(names))
            if index is None or index in seen:
                continue
            seen.add(index)
            out.append({key: names[index],
                        **_decode_completion(row),
                        "cycle": _decode_cycle(row.get("cycle"))})
        return out

    return {
        "status_distribution": {
            status_names[index]: count
            for index, count in _distribution(verdict, status_names)},
        "cycle": _decode_cycle(verdict.get("cycle")),
        "by_assignee": groups(
            verdict.get("by_assignee"), "assignee_id", assignee_names),
        "by_space": groups(
            verdict.get("by_space"), "space_id", space_names),
    }
