"""Python calling contract for the dual-engine usage
spend core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Usage-spend judgement (spend bucket known-part with
  unpriced rows never zero-filled; daily/ISO-week/
  monthly buckets in sorted key order plus the all-rows
  total; per-model cost share with unknown-price models
  at null share; per-employee load with usage rollup)
  lives ONLY in the TypeScript core
  ``sidecar/src/usage-spend.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules
  -- the former Python judgement in
  ``src/common/metrics_registry.py`` _spend_bucket /
  _usage_spend / _model_share / _employee_load was
  deleted when this contract landed; those functions
  are now thin adapters that call the judge_* functions
  below, which extract typed facts in the old order
  (per-row cost/token conversion outcomes, so refusal
  errors surface exactly where the deleted loops would
  have raised). Ledger rows stay Python single truth;
  only typed facts cross IPC -- conversion outcomes,
  opaque day/week/month/model/assignee indices with
  sort ranks, task status category booleans. Dates,
  model names and assignee ids refill locally by index;
  no task id, Space id, model name, date, user content
  or credential crosses.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  metrics verdict is fabricated.

Space: ledger rows arrive already scope-filtered and
the metrics endpoint carries no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``usage_spend_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``metrics.usage_spend``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
import os
import re
from collections.abc import Mapping
from datetime import date as _date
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

METHODS = frozenset(
    {"bucket", "spend", "model_share", "employee_load"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "usage-spend.ts"
)


class UsageSpendContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class UsageSpendRefusalError(UsageSpendContractError):
    """The TS usage spend core refused; ``reason``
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
        raise UsageSpendContractError(
            f"unknown usage spend method: {method}")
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
        error.get("message") or "usage spend core refused")
    reason = error.get("reason")
    if name == "UsageSpendCoreError" \
            and isinstance(reason, str) and reason:
        raise UsageSpendRefusalError(reason, message)
    raise UsageSpendContractError(f"{name}: {message}")


class UsageSpendClient:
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
                f"usage spend sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``metrics.usage_spend`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "usage spend op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "metrics.usage_spend",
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
                    "UsageSpendCoreError":
                return {"ok": False, "error": {
                    "name": "UsageSpendCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "usage spend sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: UsageSpendClient | None = None


def default_client() -> UsageSpendClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = UsageSpendClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_USAGE_SPEND_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> UsageSpendClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return UsageSpendClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: UsageSpendClient | None = None


def resident_test_client() -> UsageSpendClient:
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
        f'import {{ dispatchUsageSpend }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchUsageSpend(req);"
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
                    "usage spend resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "usage spend resident test driver closed")
            return json.loads(line)

    _resident_client = UsageSpendClient(transport)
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


def _raise_verdict_error(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise _ERROR_CLASSES.get(error, ValueError)(
            verdict.get("message")
            or f"usage spend failed: {error}")


def _error_fact(exc: Exception) -> dict[str, Any]:
    return {"t": "error", "class": type(exc).__name__,
            "message": str(exc)}


def _float_fact(value: float) -> Any:
    if math.isnan(value):
        return "nan"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    return value


def _row_fact(row: Any) -> dict[str, Any]:
    """Per-row conversion outcomes, captured not raised:
    the TS core surfaces them in the deleted bucket
    evaluation order (cost loop, len, tokens_in,
    tokens_out), which is not row order."""
    try:
        cost = row.get("cost")
    except Exception as exc:  # cost-phase refusal fact
        cost_fact: dict[str, Any] = _error_fact(exc)
    else:
        if cost is None:
            cost_fact = {"t": "unpriced"}
        else:
            try:
                cost_fact = {"t": "value", "v": _float_fact(float(cost))}
            except Exception as exc:  # float() refusal fact
                cost_fact = _error_fact(exc)
    fact: dict[str, Any] = {"cost": cost_fact}
    for key in ("tokens_in", "tokens_out"):
        try:
            fact[key] = {"t": "value",
                         "v": str(int(row.get(key) or 0))}
        except Exception as exc:  # int() refusal fact
            fact[key] = _error_fact(exc)
    return fact


def _decode_bucket(verdict: dict[str, Any]) -> dict[str, Any]:
    return {
        "calls": verdict["calls"],
        "tokens_in": int(verdict["tokens_in"]),
        "tokens_out": int(verdict["tokens_out"]),
        "cost_known_part": float(verdict["cost_known_part"]),
        "cost": (None if verdict["cost"] is None
                 else float(verdict["cost"])),
        "cost_complete": verdict["cost_complete"],
        "unpriced_rows": verdict["unpriced_rows"],
    }


def _is_iterator(value: Any) -> bool:
    try:
        return iter(value) is value
    except TypeError:
        return False


def _len_error(value: Any) -> dict[str, Any] | None:
    try:
        len(value)
    except Exception as exc:  # len() refusal fact
        return _error_fact(exc)
    return None


def _index_rank(keys: list[str]) -> tuple[list[str], list[int], list[int]]:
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


def judge_bucket(rows: Any) -> dict[str, Any]:
    """Spend-bucket verdict from the TS core. Fail closed."""
    facts = [_row_fact(row) for row in rows]
    params: dict[str, Any] = {"rows": facts}
    len_error = _len_error(rows)
    if len_error is not None:
        params["len_error"] = len_error
    verdict = default_client().call("bucket", GLOBAL_SPACE, params)
    _raise_verdict_error(verdict)
    return _decode_bucket(verdict)


def judge_spend(events: Any) -> dict[str, Any]:
    """Usage-spend verdict from the TS core. Fail closed.
    Day extraction mirrors the deleted _event_day: the
    first ten characters of the stringified created_at
    parsed as an ISO date, unparseable rows counted."""
    iterator = _is_iterator(events)
    rows = []
    day_keys: list[str | None] = []
    week_keys: list[str | None] = []
    month_keys: list[str | None] = []
    for event in events:
        rows.append(event)
        raw = str(event.get("created_at") or "")[:10]
        try:
            day = _date.fromisoformat(raw)
        except ValueError:
            day = None
        if day is None:
            day_keys.append(None)
            week_keys.append(None)
            month_keys.append(None)
        else:
            iso = day.isocalendar()
            day_keys.append(day.isoformat())
            week_keys.append(f"{iso[0]}-W{iso[1]:02d}")
            month_keys.append(day.isoformat()[:7])

    def dimension(keys: list[str | None]) -> tuple[list[str], list[int],
                                                   list[int]]:
        present = [key for key in keys if key is not None]
        names, _, _ = _index_rank(present)
        index_of = {name: i for i, name in enumerate(names)}
        rank_of = {name: rank for rank, name in enumerate(sorted(names))}
        indices = [-1 if key is None else index_of[key] for key in keys]
        ranks = [0 if key is None else rank_of[key] for key in keys]
        return names, indices, ranks

    day_names, day_idx, day_rank = dimension(day_keys)
    week_names, week_idx, week_rank = dimension(week_keys)
    month_names, month_idx, month_rank = dimension(month_keys)
    facts = []
    for i, event in enumerate(rows):
        fact = _row_fact(event)
        fact.update({
            "day_index": day_idx[i], "day_rank": day_rank[i],
            "week_index": week_idx[i], "week_rank": week_rank[i],
            "month_index": month_idx[i], "month_rank": month_rank[i],
        })
        facts.append(fact)
    params: dict[str, Any] = {"rows": facts}
    if iterator:
        # Deleted total bucket re-iterated the exhausted
        # iterator: empty cost loop, then len() refusal.
        params["total_empty"] = True
    len_error = _len_error(events)
    if len_error is not None:
        params["total_len_error"] = len_error
    verdict = default_client().call("spend", GLOBAL_SPACE, params)
    _raise_verdict_error(verdict)
    return {
        "daily": [{"date": day_names[row["index"]],
                   **_decode_bucket(row)} for row in verdict["daily"]],
        "weekly": [{"week": week_names[row["index"]],
                    **_decode_bucket(row)} for row in verdict["weekly"]],
        "monthly": [{"month": month_names[row["index"]],
                     **_decode_bucket(row)}
                    for row in verdict["monthly"]],
        "rows_without_date": verdict["rows_without_date"],
        "total": _decode_bucket(verdict["total"]),
    }


def judge_model_share(events: Any) -> list[dict[str, Any]]:
    """Model cost-share verdict from the TS core. Fail
    closed. Model grouping keys extract first, in event
    order, exactly as the deleted grouping loop."""
    iterator = _is_iterator(events)
    rows = []
    model_keys = []
    for event in events:
        rows.append(event)
        model_keys.append(str(event.get("model") or ""))
    model_names, model_idx, model_rank = _index_rank(model_keys)
    facts = []
    for i, event in enumerate(rows):
        fact = _row_fact(event)
        fact.update({"model_index": model_idx[i],
                     "model_rank": model_rank[i]})
        facts.append(fact)
    params: dict[str, Any] = {"rows": facts}
    if iterator:
        # Deleted total-known sum re-iterated the
        # exhausted iterator: the empty sum.
        params["total_empty"] = True
    verdict = default_client().call(
        "model_share", GLOBAL_SPACE, params)
    _raise_verdict_error(verdict)
    return [{
        "model": model_names[row["index"]],
        **_decode_bucket(row),
        "share_pct": (None if row["share_pct"] is None
                      else float(row["share_pct"])),
        "pricing_status": row["pricing_status"],
    } for row in verdict["models"]]


def judge_employee_load(tasks: Any, events: Any, assignee_id: Any,
                        completed: str, failed: str,
                        open_set: Any) -> list[dict[str, Any]]:
    """Employee-load verdict from the TS core. Fail
    closed. Task facts extract in task order (assignee
    before status, as the deleted loop), bot attribution
    comes from the usage.grouping authority, and an
    iterator events input is exhausted by that call so
    no usage rows attach, exactly as the deleted zip."""
    task_keys: list[str] = []
    task_flags: list[dict[str, Any]] = []
    for task in tasks:
        task_keys.append(assignee_id(task))
        status = str(task.get("status") or "")
        task_flags.append({
            "open": status in open_set,
            "running": status == "running",
            "completed": status == completed,
            "failed": status == failed,
        })
    from src.dual_engine.usage_grouping import judge_bot_ids

    iterator = _is_iterator(events)
    event_rows = list(events)
    bot_ids = judge_bot_ids(event_rows)
    if iterator:
        event_rows = []
        bot_ids = []
    bot_keys = [bot_id or "unassigned" for bot_id in bot_ids]
    names, _, _ = _index_rank(task_keys + bot_keys)
    index_of = {name: i for i, name in enumerate(names)}
    rank_of = {name: rank for rank, name in enumerate(sorted(names))}
    task_facts = [{
        "assignee_index": index_of[key],
        "assignee_rank": rank_of[key],
        **flags,
    } for key, flags in zip(task_keys, task_flags, strict=True)]
    event_facts = []
    for event, key in zip(event_rows, bot_keys, strict=True):
        fact = _row_fact(event)
        fact.update({"bot_index": index_of[key],
                     "bot_rank": rank_of[key]})
        event_facts.append(fact)
    verdict = default_client().call("employee_load", GLOBAL_SPACE, {
        "tasks": task_facts, "events": event_facts})
    _raise_verdict_error(verdict)
    return [{
        "assignee_id": names[row["index"]],
        "open": row["open"],
        "running": row["running"],
        "completed": row["completed"],
        "failed": row["failed"],
        "total_tasks": row["total_tasks"],
        "usage_calls": row["usage_calls"],
        "usage_tokens": int(row["usage_tokens"]),
        "usage_cost_known_part": float(row["usage_cost_known_part"]),
        "usage_unpriced_rows": row["usage_unpriced_rows"],
    } for row in verdict["rows"]]
