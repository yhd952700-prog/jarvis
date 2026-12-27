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

from src.common.spend_value import (
    judged_spend_key,
    judged_spend_method,
    judged_spend_params,
    judged_spend_space,
    raise_spend_verdict_error,
    spend_bucket_or_none,
    spend_employee_rows_or_none,
    spend_error_fact_message,
    spend_error_parts,
    spend_grouped_or_none,
    spend_model_rows_or_none,
    spend_rows_or_raise,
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

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_spend_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    spend-check: a container space stringified (secret
    fields included) into the envelope and a huge space
    rode; garbage now reads the global bucket."""
    return judged_spend_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    spend-check: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret
    params rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_spend_method(method, METHODS)
    if judged_method is None:
        raise UsageSpendContractError(
            "unknown usage spend method")
    judged_space = judged_spend_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_spend_params(params)
    if judged_params is None:
        raise UsageSpendContractError(
            "usage spend params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise UsageSpendContractError(
            "usage spend core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = spend_error_parts(
        response.get("error"), "usage spend")
    if parts["name"] == "UsageSpendCoreError" and parts["reason"]:
        raise UsageSpendRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise UsageSpendContractError(
        f"{parts['name']}: {parts['message']}")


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
                "usage spend sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``metrics.usage_spend`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # spend-check: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # sidecar exceptions echoed raw. Garbage raises
        # before the call (zero sidecar touch); exceptions
        # keep only the type name, typed TS refusal maps
        # to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "usage spend op has no IPC envelope "
                "without a Space")
        space_id = judged_spend_space(request.get("space_id"))
        method = judged_spend_method(request.get("method"), METHODS)
        params = judged_spend_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "usage spend op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "metrics.usage_spend",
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
                    "UsageSpendCoreError":
                return {"ok": False, "error": {
                    "name": "UsageSpendCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "usage spend sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "usage spend sidecar unavailable: malformed outcome")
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


def _raise_verdict_error(verdict: Any) -> dict:
    return raise_spend_verdict_error(verdict)


def _error_fact(exc: Exception) -> dict[str, Any]:
    return {"t": "error", "class": type(exc).__name__,
            "message": spend_error_fact_message(exc)}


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


def _decode_bucket(verdict: Any) -> dict[str, Any]:
    bucket = spend_bucket_or_none(verdict)
    if bucket is None:
        raise RuntimeError("usage spend verdict malformed")
    return bucket


def _safe_key(row: Any, key: str) -> str:
    """Judged refill key from a plain row; garbage reads empty
    (the row fact still captures the conversion refusal)."""
    if type(row) is not dict:
        return ""
    return judged_spend_key(row.get(key))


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
    rows = spend_rows_or_raise(rows, "rows")
    facts = [_row_fact(row) for row in rows]
    params: dict[str, Any] = {"rows": facts}
    len_error = _len_error(rows)
    if len_error is not None:
        params["len_error"] = len_error
    verdict = _raise_verdict_error(
        default_client().call("bucket", GLOBAL_SPACE, params))
    return _decode_bucket(verdict)


def judge_spend(events: Any) -> dict[str, Any]:
    """Usage-spend verdict from the TS core. Fail closed.
    Day extraction mirrors the deleted _event_day: the
    first ten characters of the created_at text parsed as
    an ISO date, unparseable rows counted. spend-check: a
    bare-string/dict input char/keys-iterated and crashed,
    a container created_at stringified; both judged."""
    events = spend_rows_or_raise(events, "events")
    iterator = _is_iterator(events)
    rows = []
    day_keys: list[str | None] = []
    week_keys: list[str | None] = []
    month_keys: list[str | None] = []
    for event in events:
        rows.append(event)
        raw = _safe_key(event, "created_at")[:10]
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
    verdict = _raise_verdict_error(
        default_client().call("spend", GLOBAL_SPACE, params))
    daily = spend_grouped_or_none(verdict.get("daily"), day_names)
    weekly = spend_grouped_or_none(verdict.get("weekly"), week_names)
    monthly = spend_grouped_or_none(verdict.get("monthly"), month_names)
    no_date = verdict.get("rows_without_date")
    if daily is None or weekly is None or monthly is None \
            or isinstance(no_date, bool) \
            or not isinstance(no_date, int) \
            or not 0 <= no_date <= len(rows):
        raise RuntimeError("usage spend verdict malformed")
    return {
        "daily": [{"date": day_names[index], **bucket}
                  for index, bucket in daily],
        "weekly": [{"week": week_names[index], **bucket}
                   for index, bucket in weekly],
        "monthly": [{"month": month_names[index], **bucket}
                    for index, bucket in monthly],
        "rows_without_date": no_date,
        "total": _decode_bucket(verdict.get("total")),
    }


def judge_model_share(events: Any) -> list[dict[str, Any]]:
    """Model cost-share verdict from the TS core. Fail
    closed. Model grouping keys extract first, in event
    order, exactly as the deleted grouping loop.
    spend-check: a container model stringified (secret
    included) into the refill; judged keys only."""
    events = spend_rows_or_raise(events, "events")
    iterator = _is_iterator(events)
    rows = []
    model_keys = []
    for event in events:
        rows.append(event)
        model_keys.append(_safe_key(event, "model"))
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
    verdict = _raise_verdict_error(default_client().call(
        "model_share", GLOBAL_SPACE, params))
    models = spend_model_rows_or_none(
        verdict.get("models"), model_names)
    if models is None:
        raise RuntimeError("usage spend verdict malformed")
    return [{
        "model": model_names[index],
        **bucket,
        "share_pct": share,
        "pricing_status": status,
    } for index, bucket, share, status in models]


def judge_employee_load(tasks: Any, events: Any, assignee_id: Any,
                        completed: str, failed: str,
                        open_set: Any) -> list[dict[str, Any]]:
    """Employee-load verdict from the TS core. Fail
    closed. Task facts extract in task order (assignee
    before status, as the deleted loop), bot attribution
    comes from the usage.grouping authority, and an
    iterator events input is exhausted by that call so
    no usage rows attach, exactly as the deleted zip.
    spend-check: container assignee/status crashed or
    stringified, a bare-string open_set substring-matched;
    all judged."""
    tasks = spend_rows_or_raise(tasks, "tasks")
    events = spend_rows_or_raise(events, "events")
    open_statuses = {judged_spend_key(item) for item in open_set} \
        if isinstance(open_set, (set, frozenset, list, tuple)) \
        else set()
    completed_key = judged_spend_key(completed)
    failed_key = judged_spend_key(failed)
    task_keys: list[str] = []
    task_flags: list[dict[str, Any]] = []
    for task in tasks:
        try:
            raw_key = assignee_id(task)
        except Exception:
            raw_key = None
        task_keys.append(judged_spend_key(raw_key) or "unassigned")
        status = _safe_key(task, "status")
        task_flags.append({
            "open": status in open_statuses,
            "running": status == "running",
            "completed": bool(completed_key)
            and status == completed_key,
            "failed": bool(failed_key) and status == failed_key,
        })
    from src.dual_engine.usage_grouping import judge_bot_ids

    iterator = _is_iterator(events)
    event_rows = list(events)
    bot_ids = judge_bot_ids(event_rows)
    if iterator:
        event_rows = []
        bot_ids = []
    if not isinstance(bot_ids, (list, tuple)) \
            or len(bot_ids) != len(event_rows):
        raise RuntimeError("usage spend verdict malformed")
    bot_keys = [judged_spend_key(bot_id) or "unassigned"
                for bot_id in bot_ids]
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
    verdict = _raise_verdict_error(default_client().call(
        "employee_load", GLOBAL_SPACE, {
            "tasks": task_facts, "events": event_facts}))
    rows = spend_employee_rows_or_none(verdict.get("rows"), names)
    if rows is None:
        raise RuntimeError("usage spend verdict malformed")
    return [{
        "assignee_id": names[index],
        "open": counts["open"],
        "running": counts["running"],
        "completed": counts["completed"],
        "failed": counts["failed"],
        "total_tasks": counts["total_tasks"],
        "usage_calls": counts["usage_calls"],
        "usage_tokens": tokens,
        "usage_cost_known_part": known,
        "usage_unpriced_rows": counts["usage_unpriced_rows"],
    } for index, counts, tokens, known in rows]
