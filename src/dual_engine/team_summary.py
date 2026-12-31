"""Python calling contract for the dual-engine
team summary judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Team summary judgement (member failed / running /
  escalated buckets and counts; task completed /
  failed / blocked / pending buckets, summary line
  selection order with error-fallback selection,
  entry fallback selection) lives ONLY in the
  TypeScript core ``sidecar/src/team-summary.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/team_store.py`` (team_summary) and
  ``src/ai/team_service.py`` (summarize) was deleted
  when this contract landed; those modules are now
  thin adapters that read the team store rows,
  extract typed facts (per-phase status comparison
  outcomes, access / format / truthiness
  error-outcome facts, presence booleans) and refill
  roles, titles, errors, results and ids locally by
  index. None of that text crosses IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  team summary verdict is fabricated.

Space: team summary is read under the viewer gate
the gateway owns and travels under the global_legacy
envelope. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id``
/ ``team_summary_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``team.summary``; the default client is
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

from src.common.team_value import (
    judged_team_method,
    judged_team_params,
    judged_team_space,
    team_error_parts,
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

METHODS = frozenset({"summarize", "team_summary"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "team-summary.ts"
)


class TeamSummaryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class TeamSummaryRefusalError(TeamSummaryContractError):
    """The TS team summary core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    team-check-b: a container space str()-repr'd (secret included)
    into the envelope and a 100k-char space rode along; garbage
    now reads the global bucket."""
    return judged_team_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    team-check-b: unhashable method crashed, unknown method echoed,
    bare-string params crashed, secret-named params rode IPC and a
    huge space passed. All judged fail-closed, nothing echoes."""
    judged_method = judged_team_method(method, METHODS)
    if judged_method is None:
        raise TeamSummaryContractError(
            "unknown team summary method")
    judged_space = judged_team_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_team_params(params)
    if judged_params is None:
        raise TeamSummaryContractError(
            "team summary params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # team-check-b: non-mapping response/error crashed and container
    # error name/message/reason/params repr rode into the error.
    if not isinstance(response, Mapping):
        raise TeamSummaryContractError(
            "team summary core refused")
    if response.get("ok") is True:
        return response.get("result")
    parts = team_error_parts(response.get("error"))
    if parts["name"] == "TeamSummaryCoreError" and parts["reason"]:
        raise TeamSummaryRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise TeamSummaryContractError(
        f"{parts['name']}: {parts['message']}")


class TeamSummaryClient:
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
            # team-check-b: raw transport text (secret included) echoed.
            raise SidecarUnavailableError(
                "team summary sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``team.summary`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # team-check-b: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type name,
        # except a typed TS refusal mapped back to the envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "team summary op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_team_space(request.get("space_id"))
        method = judged_team_method(request.get("method"), METHODS)
        params = judged_team_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "team summary op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "team.summary",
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
                    "TeamSummaryCoreError":
                return {"ok": False, "error": {
                    "name": "TeamSummaryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "team summary sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "team summary sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: TeamSummaryClient | None = None


def default_client() -> TeamSummaryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = TeamSummaryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_TEAM_SUMMARY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> TeamSummaryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return TeamSummaryClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: TeamSummaryClient | None = None


def resident_test_client() -> TeamSummaryClient:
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
        f'import {{ dispatchTeamSummary }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchTeamSummary(req);"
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
                    "team summary resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "team summary resident test driver closed")
            return json.loads(line)

    _resident_client = TeamSummaryClient(transport)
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


def _error_fact(exc: Exception) -> dict[str, Any]:
    fact: dict[str, Any] = {
        "kind": "error", "error_type": type(exc).__name__,
        "message": str(exc)}
    if isinstance(exc, KeyError) and exc.args \
            and isinstance(exc.args[0], str):
        fact["key"] = exc.args[0]
    return fact


_PYTHON_ERROR_TYPES = {
    "ValueError": ValueError,
    "OverflowError": OverflowError,
    "TypeError": TypeError,
    "AttributeError": AttributeError,
    "KeyError": KeyError,
    "IndexError": IndexError,
}


def judge_or_python_error(
    method: str,
    params: Mapping[str, Any],
) -> dict[str, Any]:
    """Judge via TS; a Python-semantics error verdict
    (a replayed access/format/truthiness error) is
    re-raised as that Python error type."""
    try:
        return judge(method, GLOBAL_SPACE, params)
    except TeamSummaryRefusalError as exc:
        reason = exc.reason or ""
        if reason.startswith("python_error_"):
            error_type = _PYTHON_ERROR_TYPES.get(
                reason.removeprefix("python_error_"))
            if error_type is KeyError:
                key = exc.params.get("key")
                if not key:
                    match = re.fullmatch(r"'([A-Za-z_]\w*)'", str(exc))
                    key = match.group(1) if match else None
                if key:
                    raise KeyError(key) from None
            if error_type is not None:
                raise error_type(str(exc)) from None
        raise


_MISSING = object()


def _bool_outcome(fn: Any) -> dict[str, Any]:
    try:
        return {"kind": "bool", "value": bool(fn())}
    except Exception as exc:  # comparison outcome fact
        return _error_fact(exc)


def _task_status_fact(task: Any) -> dict[str, Any]:
    """Per-phase status comparison outcomes in the
    deleted comprehensions' order (done / failed-or-
    rejected / needs_model / running-or-awaiting-or-
    pending). The status text itself never crosses."""
    try:
        status = task["status"]
    except Exception as exc:  # access outcome fact
        return _error_fact(exc)
    return {"kind": "ok", "phases": [
        _bool_outcome(lambda: status == "done"),
        _bool_outcome(lambda: status in ("failed", "rejected")),
        _bool_outcome(lambda: status == "needs_model"),
        _bool_outcome(
            lambda: status in ("running", "awaiting_approval",
                               "pending")),
    ]}


def _line_head_fact(task: Any, display_name: Any) -> dict[str, Any]:
    """Role/display/title access and formatting outcome,
    in f-string evaluation order."""
    try:
        shown = display_name(task["role"])
        format(shown)
        format(task["title"])
    except Exception as exc:  # access/format outcome fact
        return _error_fact(exc)
    return {"kind": "ok"}


def _line_error_fact(task: Any) -> dict[str, Any]:
    """Error access, truthiness and formatting outcome
    (``task.get("error") or fallback`` in the line)."""
    try:
        error = task.get("error")
        present = bool(error)
        if present:
            format(error)
    except Exception as exc:  # access/format outcome fact
        return _error_fact(exc)
    return {"kind": "ok", "present": present}


def _line_status_fact(task: Any) -> dict[str, Any]:
    try:
        format(task["status"])
    except Exception as exc:  # access/format outcome fact
        return _error_fact(exc)
    return {"kind": "ok"}


def _entry_fact(task: Any, display_name: Any) -> dict[str, Any]:
    """Entry field access outcome in dict order, plus
    presence booleans for the ``or`` fallbacks. Values
    stay local and refill by index."""
    try:
        task["task_id"]
        display_name(task["role"])
        task["agent_id"]
        task["title"]
        task["status"]
        result_present = bool(task.get("result_text"))
        sources_present = bool(task.get("sources"))
        artifacts_present = bool(task.get("artifacts"))
        error_present = bool(task.get("error"))
    except Exception as exc:  # access outcome fact
        return _error_fact(exc)
    return {
        "kind": "ok",
        "result_present": result_present,
        "sources_present": sources_present,
        "artifacts_present": artifacts_present,
        "error_present": error_present,
    }


def judge_summarize(tasks: Any, plan_id: Any,
                    display_name: Any) -> dict[str, Any]:
    """Task summarize judgement via the TS core; entry
    and line text refill locally by index."""
    rows = list(tasks)
    facts = [{
        "status": _task_status_fact(task),
        "line_head": _line_head_fact(task, display_name),
        "line_error": _line_error_fact(task),
        "line_status": _line_status_fact(task),
        "entry": _entry_fact(task, display_name),
    } for task in rows]
    verdict = judge_or_python_error("summarize", {"tasks": facts})

    def entry(index: int) -> dict[str, Any]:
        task = rows[index]
        flags = verdict["entry_flags"][index]
        return {
            "task_id": task["task_id"],
            "role": task["role"],
            "display_name": display_name(task["role"]),
            "agent_id": task["agent_id"],
            "title": task["title"],
            "status": task["status"],
            "result_text": task.get("result_text")
            if flags["result_present"] else "",
            "sources": task.get("sources")
            if flags["sources_present"] else [],
            "artifacts": task.get("artifacts")
            if flags["artifacts_present"] else [],
            "error": task.get("error")
            if flags["error_present"] else "",
        }

    lines = [
        f"已完成 {verdict['done_count']} 项，"
        f"未完成 {verdict['unfinished_count']} 项。"
    ]
    for line in verdict["lines"]:
        task = rows[line["index"]]
        shown = display_name(task["role"])
        if line["kind"] == "failed":
            error = "失败原因未说明" if line["error_fallback"] \
                else task.get("error")
            lines.append(f"未完成：{shown}「{task['title']}」——{error}")
        elif line["kind"] == "blocked":
            error = "没有配置模型" if line["error_fallback"] \
                else task.get("error")
            lines.append(f"卡住了：{shown}「{task['title']}」——{error}")
        else:
            lines.append(
                f"进行中：{shown}「{task['title']}」（{task['status']}）")
    return {
        "plan_id": plan_id,
        "summary_text": "\n".join(lines),
        "completed": [entry(i) for i in verdict["completed"]],
        "failed": [entry(i) for i in verdict["failed"]],
        "blocked": [entry(i) for i in verdict["blocked"]],
        "pending": [entry(i) for i in verdict["pending"]],
    }


def _member_facts(member: Any) -> dict[str, Any]:
    failed_status = _bool_outcome(
        lambda: member["status"] == "failed")
    try:
        member["role"]
        member["display_name"]
        member["consecutive_failures"]
        escalated = member["escalated"]
    except Exception as exc:  # access outcome fact
        failed_entry = _error_fact(exc)
        escalated = _MISSING
    else:
        failed_entry = {"kind": "ok"}
    if escalated is _MISSING:
        escalated_truthy = {"kind": "bool", "value": False}
    else:
        escalated_truthy = _bool_outcome(lambda: escalated)
    try:
        current = member["current_task"]
    except Exception as exc:  # access outcome fact
        running_state = _error_fact(exc)
        current = None
    else:
        running_state = {
            "kind": "none" if current is None else "present"}
    try:
        member["role"]
        member["display_name"]
        current_task = member["current_task"] or {}
        title_present = current_task.get("title", _MISSING) \
            is not _MISSING
        step_index_present = current_task.get(
            "step_index", _MISSING) is not _MISSING
        step_total_present = current_task.get(
            "step_total", _MISSING) is not _MISSING
    except Exception as exc:  # access outcome fact
        running_entry = _error_fact(exc)
    else:
        running_entry = {
            "kind": "ok",
            "title_present": title_present,
            "step_index_present": step_index_present,
            "step_total_present": step_total_present,
        }
    return {
        "failed_status": failed_status,
        "failed_entry": failed_entry,
        "running_state": running_state,
        "running_entry": running_entry,
        "escalated_truthy": escalated_truthy,
    }


def judge_team_summary(members: Any) -> dict[str, Any]:
    """Member team summary judgement via the TS core;
    member text refills locally by index."""
    rows = list(members)
    verdict = judge_or_python_error(
        "team_summary",
        {"members": [_member_facts(m) for m in rows]})
    failed = [{
        "role": rows[i]["role"],
        "display_name": rows[i]["display_name"],
        "consecutive_failures": rows[i]["consecutive_failures"],
        "escalated": rows[i]["escalated"],
    } for i in verdict["failed"]]
    running = []
    for i in verdict["running"]:
        member = rows[i]
        flags = verdict["running_flags"][i]
        current = member["current_task"] or {}
        running.append({
            "role": member["role"],
            "display_name": member["display_name"],
            "title": current.get("title")
            if flags["title_present"] else "",
            "step_index": current.get("step_index")
            if flags["step_index_present"] else 0,
            "step_total": current.get("step_total")
            if flags["step_total_present"] else 1,
        })
    return {
        "total_members": verdict["total_members"],
        "running_count": verdict["running_count"],
        "failed_count": verdict["failed_count"],
        "escalated_count": verdict["escalated_count"],
        "running": running,
        "failed": failed,
    }
