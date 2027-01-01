"""第二季 V8：多 Bot 协作编排服务（Orchestrator 唯一权威，序6 定版 2026-12-19）。

派活登记唯一面 = src.ai.delegation_registry（Hermes subagents/registry
模型适配）：每次派活带 space_id/agent 归属登记，跨 Space/环/超深
fail-closed 拒绝且不换人重试。

语义（设计文档 upgrade2-evidence/v8-design.md）：主 Bot（Lead）把目标分解
成带依赖的子任务（复用 GoalTaskGraph 引擎），按成员岗位确定性派活，成员
经与单聊同一条内部路径执行，结果汇总回主线；失败如实呈现为「部分完成 +
原因」，绝不冒充全成。

与设计的两处实现裁决（已在第二季总报告 V8 节记录）：
1. 汇总步不做图内节点：引擎的就绪语义只认 completed 依赖，成员失败时图内
   汇总节点永远等不到就绪、会被 blocked 收尾——而汇总恰恰在部分失败时最
   重要。故汇总 = execute_graph 返回后由 Lead 追加一轮执行（同一 runner、
   同一简报格式），聚合结构与设计 §4.5 一致。
2. 成员选择的「Lead 模型选人」留 chooser 钩子，默认走确定性规则（岗位直配
   → 负载兜底）：可复现、可单测、零额外花费；钩子在位，后续接模型选人
   不改接口。

派活并发口径：直连 execute_graph 的 max_parallel（默认 3），不叠
a2a.DispatchQueue 的第二层限流（设计 §5 缺口 4 的二选一裁决：编排直连
引擎；DispatchQueue 保持其外部派活语义，未被本服务消费，特此注明）。
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, Dict, List, Optional, Sequence

from src.ai.delegation_registry import REGISTRY as _DELEGATION_REGISTRY
from src.ai.delegation_registry import DelegationRejected, current_chain, run_with_chain
from src.ai.goal_task_graph import GoalDefinition, GoalTaskGraph, TaskNode, GraphTaskStatus
from src.common.excerpt_value import excerpt_text as _excerpt_text
from src.common.retry_value import attempt_rows_clean as _attempt_rows
from src.workbench.store import JARVIS_ID

#: 分解产物的 task_type 收敛域（设计 §3）。Contract mirror
#: for display/validation only -- the job-keyword table and
#: the selection judgement itself are the TS core's single
#: authority (dual-engine hundredth A); tests pin this
#: mirror to the core's judged task types.
ORCHESTRATION_TASK_TYPES = (
    "research", "writing", "data", "review", "tool", "general")

_UPSTREAM_EXCERPT_CHARS = 800
_BRIEF_MAX_CHARS = 6000


class MemberCapReached(Exception):
    """成员 Bot 已达月度用量上限：不重试、不换人，直接按失败收尾并提示用户。"""


class NoMemberAvailable(Exception):
    """群里没有能接这个任务的成员（池为空/全被排除）：如实失败，不静默改派 Lead。"""


class OrchestrationCancelled(Exception):
    """用户中途喊停后，未开始的任务以此收尾（聚合层呈现为 skipped）。"""


# Member assignment selection judgement is the TS core's
# sole authority (dual-engine hundredth batch A, IPC
# assignment.select, sidecar/src/assignment-select.ts):
# hidden-pool filter, preassigned kept / preassigned-not-
# in-pool refused without reassignment, required-skill
# direct match, task-type job-keyword direct match, single
# direct hit, Lead chooser stage, reputation-minus-load
# scoring with order/id tie-break and per-round load
# accumulation, reason codes. The Python judgement that
# used to live here (job_matches / skill_matches /
# _member_load_order / _pick_by_reputation_load /
# select_assignments body) was deleted; this module is
# the adapter: task/member records, the Lead chooser
# callback and metadata writes stay Python single truth,
# only typed facts cross IPC (member/task indices,
# identity-encoded bot codes with sort ranks -- bot ids
# never cross -- job/skills/required-skill/task-type
# strings, numeric kind/value facts). Two-phase chooser
# seam: plan returns tasks needing the chooser with
# candidate indices, Python invokes the callback, select
# finalizes with the picks as facts. Core unavailable
# fails closed with RuntimeError; no assignment is
# fabricated and no Python fallback judgement runs.

_REASON_TEXT = {
    "preassigned": "预绑定",
    "preassigned_not_in_pool": "预绑定执行者不在成员池",
    "direct": "岗位直配",
    "chooser": "Lead 选人",
    "fallback_reputation": "信誉负载兜底",
    "multi_reputation": "岗位多命中·信誉负载",
    "none": "无可用成员",
}


def _reputation_fact(value: Any) -> Dict[str, str]:
    # assignment-check: fact encoding judgement delegates to
    # assignment_value (exact types, bounded, hooks never run).
    from src.common.assignment_value import assignment_numeric_fact
    return assignment_numeric_fact(value, reputation=True)


def _int_fact(value: Any) -> Dict[str, str]:
    from src.common.assignment_value import assignment_numeric_fact
    return assignment_numeric_fact(value)


def _member_facts(members: List[Dict[str, Any]]):
    """Typed facts + identity encoding; judgement in assignment_value."""
    from src.common.assignment_value import (
        assignment_member_rows, judged_assignment_text,
        judged_member_id, judged_skills)
    from src.common.principal_names import shadow_fold_text

    facts: List[Dict[str, Any]] = []
    id_texts: List[str] = []
    code_by_id: Dict[str, int] = {}
    pool_ids: List[str] = []
    seen_folds = set()
    rows = assignment_member_rows(members)
    for member in rows:
        # bool-check-c: "false" hid a member from the pool
        # while the count/list faces read exact True only.
        # assignment-check: container/missing/shadow/namespace/
        # reserved/secret ids never enter the pool (hidden fact,
        # no fabricated assignment); shadow duplicates of a pool
        # id are one member, never a second load budget.
        id_text = judged_member_id(dict.get(member, "id"))
        fold = shadow_fold_text(id_text) if id_text else ""
        hidden = dict.get(member, "hidden") is True or not id_text \
            or fold in seen_folds
        if hidden:
            facts.append({"hidden": True, "id_code": -1, "id_rank": -1,
                          "job": "", "skills_kind": "list", "skills": [],
                          "reputation": {"kind": "none", "text": ""},
                          "current_load": {"kind": "falsy", "text": ""},
                          "order_index": {"kind": "falsy", "text": ""}})
            continue
        seen_folds.add(fold)
        if id_text not in code_by_id:
            code_by_id[id_text] = len(id_texts)
            id_texts.append(id_text)
        pool_ids.append(id_text)
        skills_kind, skills = judged_skills(dict.get(member, "skills"))
        facts.append({
            "hidden": False,
            "id_code": code_by_id[id_text],
            "id_rank": -1,  # filled below
            "job": judged_assignment_text(dict.get(member, "job")),
            "skills_kind": skills_kind,
            "skills": skills,
            "reputation": _reputation_fact(
                dict.get(member, "reputation_posterior")),
            "current_load": _int_fact(dict.get(member, "current_load")),
            "order_index": _int_fact(dict.get(member, "order_index")),
        })
    rank_by_id = {text: rank for rank, text in enumerate(sorted(set(pool_ids)))}
    for fact, member in zip(facts, rows, strict=True):
        if not fact["hidden"]:
            fact["id_rank"] = rank_by_id[judged_member_id(dict.get(member, "id"))]
    return facts, id_texts, code_by_id


def _task_facts(tasks: List[TaskNode],
                code_by_id: Dict[str, int]) -> List[Dict[str, Any]]:
    from src.common.assignment_value import (
        assignment_task_metadata, judged_assignment_text,
        judged_member_id)

    facts: List[Dict[str, Any]] = []
    for task in tasks:
        metadata = assignment_task_metadata(
            getattr(task, "metadata", None))
        preassigned = judged_member_id(dict.get(metadata, "bot_id"))
        raw_type = getattr(task, "task_type", None)
        if raw_type is None or raw_type == "":
            type_kind, type_text = "falsy", ""
        elif type(raw_type) is str:
            type_kind = "str"
            type_text = judged_assignment_text(raw_type, 128)
        else:
            type_kind, type_text = "other", ""
        facts.append({
            "synthesis": dict.get(metadata, "kind") == "synthesis",
            "preassigned_code": code_by_id.get(preassigned, -1),
            "preassigned_truthy": bool(preassigned),
            "required_skill": judged_assignment_text(
                dict.get(metadata, "required_skill"), 128),
            "task_type_kind": type_kind,
            "task_type": type_text,
        })
    return facts


def _raise_verdict_error(verdict: Any, invalid_picks: Dict[int, str]) -> None:
    error = verdict.get("error") if isinstance(verdict, dict) else None
    if not error:
        return
    code = error.get("code")
    task_index = error.get("task_index")
    if code == "key":
        raise KeyError(invalid_picks.get(task_index, ""))
    raise {"type": TypeError, "value": ValueError,
           "overflow": OverflowError}.get(code, RuntimeError)(
               f"assignment select judgement error: {code}")


def select_assignments(
    tasks: Sequence[TaskNode],
    members: Sequence[Dict[str, Any]],
    *,
    chooser: Optional[Callable[[TaskNode, List[Dict[str, Any]]], Optional[str]]] = None,
) -> Dict[str, Optional[str]]:
    """确定性成员选择（设计 §4.1）。返回 task_id → bot_id（None = 无人可派）。

    规则顺序：岗位直配唯一命中 → 直派；多命中/无命中 → chooser 钩子（默认
    None）→ 信誉+负载打分（成员可带 reputation_posterior / current_load，
    缺省中性 0.5/0，此时退化为负载最少者，平局按 order_index、id）。同一
    成员在本轮的负载按已派数累计。结果同时写回 task.metadata["bot_id"] 与
    task.assigned_agent（引擎的预绑定不覆盖口径与此配套）。判定唯一权威是
    TS 核心 assignment.select（见上方适配说明）；核心不可用抛 RuntimeError
    fail-closed，绝不编造派活。
    """
    from src.common.assignment_value import assignment_member_rows
    task_list = list(tasks) if type(tasks) in (list, tuple) else []
    member_list = assignment_member_rows(members)
    member_facts, id_texts, code_by_id = _member_facts(member_list)
    params: Dict[str, Any] = {
        "members": member_facts,
        "tasks": _task_facts(task_list, code_by_id),
        "chooser_present": chooser is not None,
    }
    from src.dual_engine import assignment_select as _core

    def _call(method: str, payload: Dict[str, Any]) -> Any:
        try:
            return _core.default_client().call(
                method, _core.GLOBAL_SPACE, payload)
        except Exception as exc:
            raise RuntimeError(
                f"assignment select core unavailable: {exc}") from exc

    invalid_picks: Dict[int, str] = {}
    plan = _call("plan", params)
    _raise_verdict_error(plan, invalid_picks)
    if not isinstance(plan, dict) or "needs" not in plan:
        raise RuntimeError("assignment select core unavailable: bad verdict")
    needs = plan["needs"]
    if needs:
        picks: Dict[str, Any] = {}
        for need in needs:
            task_index = need["task_index"]
            candidates = [member_list[i] for i in need["candidates"]]
            picked = chooser(task_list[task_index], candidates)  # type: ignore[misc]
            if picked is None or picked is False or (type(picked) is str and picked == ""):
                picks[str(task_index)] = {"kind": "falsy", "code": -1}
            else:
                from src.common.assignment_value import judged_member_id
                pick_text = judged_member_id(picked)
                code = code_by_id.get(pick_text)
                if code is None:
                    invalid_picks[task_index] = pick_text
                    picks[str(task_index)] = {"kind": "invalid", "code": -1}
                else:
                    picks[str(task_index)] = {"kind": "code", "code": code}
        verdict = _call("select", {**params, "picks": picks})
    else:
        verdict = plan.get("verdict")
    _raise_verdict_error(verdict, invalid_picks)
    if not isinstance(verdict, dict) or "results" not in verdict:
        raise RuntimeError("assignment select core unavailable: bad verdict")
    assignments: Dict[str, Optional[str]] = {}
    for task, result in zip(task_list, verdict["results"], strict=False):
        if result.get("skip"):
            continue
        if result.get("clear"):
            task.metadata["bot_id"] = None
            task.assigned_agent = None
        chosen_code = result.get("chosen_code", -1)
        chosen: Optional[str] = (
            id_texts[chosen_code] if isinstance(chosen_code, int)
            and 0 <= chosen_code < len(id_texts) else None)
        if chosen is not None:
            task.metadata["bot_id"] = chosen
            task.assigned_agent = chosen
        task.metadata["select_reason"] = _REASON_TEXT.get(
            result.get("reason_code"), "无可用成员")
        assignments[task.id] = chosen
    return assignments


def _judged_id_list(value: Any) -> List[str]:
    # assignment-check-b: garbage prefix hid tried ids; bounded
    # scan judgement delegates to assignment_value.
    from src.common.assignment_value import assignment_id_list
    return assignment_id_list(value)


def _judged_lead(value: Any) -> str:
    from src.common.assignment_value import judged_member_id
    return judged_member_id(value)


def find_substitute(
    task: TaskNode,
    members: Sequence[Dict[str, Any]],
    tried_ids: Sequence[str],
    lead_id: Optional[str],
) -> Optional[str]:
    """换人判定适配：同岗位优先、信誉负载打分，唯一权威 TS 核心。"""
    from src.common.assignment_value import assignment_member_rows
    member_list = assignment_member_rows(members)
    member_facts, id_texts, code_by_id = _member_facts(member_list)
    task_fact = _task_facts([task], code_by_id)[0]
    params: Dict[str, Any] = {
        "members": member_facts,
        "tried_codes": [code_by_id[t] for t in _judged_id_list(tried_ids)
                        if t in code_by_id],
        "lead_code": code_by_id.get(_judged_lead(lead_id), -1),
        "task_type_kind": task_fact["task_type_kind"],
        "task_type": task_fact["task_type"],
    }
    from src.dual_engine import assignment_select as _core

    try:
        verdict = _core.default_client().call(
            "substitute", _core.GLOBAL_SPACE, params)
    except Exception as exc:
        raise RuntimeError(
            f"assignment select core unavailable: {exc}") from exc
    _raise_verdict_error(verdict, {})
    if not isinstance(verdict, dict) or "chosen_code" not in verdict:
        raise RuntimeError("assignment select core unavailable: bad verdict")
    code = verdict["chosen_code"]
    if isinstance(code, int) and 0 <= code < len(id_texts):
        return id_texts[code]
    return None


def build_brief(
    tasks_by_id: Dict[str, TaskNode],
    task: TaskNode,
    *,
    handover: Optional[Dict[str, str]] = None,
) -> str:
    """任务简报 = 子任务描述 + 上游已完成结果摘录（设计 §4.3 第 3 点）。"""
    parts: List[str] = [f"任务：{_excerpt_text(task.description)}"]
    if handover:
        parts.append(
            f"（接手任务：原成员「{_excerpt_text(handover.get('from_name'))}」执行失败，"
            f"原因：{_excerpt_text(handover.get('error'))}。请你接手完成。）"
        )
    for dep_id in task.depends_on:
        dep = tasks_by_id.get(dep_id)
        if dep is None or dep.status != GraphTaskStatus.COMPLETED or dep.result is None:
            continue
        excerpt = _excerpt_text(dep.result, _UPSTREAM_EXCERPT_CHARS)
        parts.append(f"上游结果（来自任务 {dep.id}）：{excerpt}")
    brief = "\n".join(parts)
    return brief[:_BRIEF_MAX_CHARS]


def build_synthesis_brief(
    goal_description: str,
    tasks: Sequence[TaskNode],
    *,
    lead_did: Optional[List[str]] = None,
) -> str:
    """汇总简报：目标 + 每项子任务的结局（成功给摘录、失败给原因）。"""
    parts: List[str] = [
        f"总目标：{_excerpt_text(goal_description)}",
        "请把下面各成员的子任务结果汇总成一份给用户的完整答复。",
    ]
    failed = [t for t in tasks if t.status != GraphTaskStatus.COMPLETED]
    if failed:
        names = "、".join(
            f"{_excerpt_text(t.id)}（{_excerpt_text(t.metadata.get('bot_name')) or _excerpt_text(t.metadata.get('bot_id')) or '未派'}）："
            f"{_excerpt_text(t.error) or t.status.value}"
            for t in failed
        )
        parts.append(
            f"注意：有 {len(failed)} 项没有完成，开头先如实说明哪几项没成、为什么，"
            f"不许假装全部完成。未完成项：{names}"
        )
    for task in tasks:
        who = _excerpt_text(task.metadata.get("bot_name")) or _excerpt_text(task.metadata.get("bot_id")) or "?"
        if task.status == GraphTaskStatus.COMPLETED:
            parts.append(f"[{_excerpt_text(task.id)} · {who} · 已完成] {_excerpt_text(task.result, _UPSTREAM_EXCERPT_CHARS)}")
        else:
            parts.append(f"[{_excerpt_text(task.id)} · {who} · {task.status.value}] 原因：{_excerpt_text(task.error) or '无'}")
    if lead_did:
        parts.append(f"（其中 {', '.join(_excerpt_text(x) for x in lead_did if _excerpt_text(x))} 是 Lead 自己完成的，汇总里要明示。）")
    return "\n".join(parts)[:_BRIEF_MAX_CHARS]


# Aggregate verdict judgement is the TS core's sole
# authority (dual-engine 101st batch A, IPC
# orchestration.aggregate, sidecar/src/aggregate-result.ts):
# per-task completed / cancelled-skipped / failed status,
# outcome counts, overall completed / failed / partial,
# per-label and total usage int() conversion, old
# weird-type error order. The Python judgement that used
# to live in aggregate() was deleted; aggregate() below is
# the adapter: task records, goal text, outputs, errors,
# model names and the by_label table stay Python single
# truth, only typed facts cross IPC (completed/cancelled
# booleans, metadata/label/usage shape and error markers,
# numeric kind/value facts). Core unavailable fails
# closed with RuntimeError; no aggregate outcome is
# fabricated and no Python fallback judgement runs.

_AGGREGATE_ERROR_TYPES = {
    "attribute": AttributeError,
    "type": TypeError,
    "value": ValueError,
    "overflow": OverflowError,
    "key": KeyError,
    "runtime": RuntimeError,
}


def _error_code(exc: Exception) -> str:
    for code, exc_type in _AGGREGATE_ERROR_TYPES.items():
        if isinstance(exc, exc_type):
            return code
    return "runtime"


def _usage_int_fact(value: Any) -> dict[str, str]:
    """Typed fact for Python int(value); no conversion judgement."""
    if isinstance(value, bool):
        return {"kind": "int", "text": str(int(value))}
    if isinstance(value, int):
        return {"kind": "int", "text": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "text": repr(value)}
    if isinstance(value, str):
        return {"kind": "str", "text": value}
    type_name = type(value).__name__
    if type_name == "Decimal":
        return {"kind": "decimal", "text": str(value)}
    if type_name == "Fraction":
        return {"kind": "fraction",
                "text": f"{value.numerator}/{value.denominator}"}
    return {"kind": "other", "text": ""}


def aggregate(
    goal_id: str,
    goal_description: str,
    tasks: Sequence[TaskNode],
    *,
    synthesis: str | None = None,
    usage_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """聚合结构（设计 §4.5）：逐项结局 + 总状态 + 用量（按 task:<id> 拆账）。

    判定唯一权威是 TS 核心 orchestration.aggregate（见上方
    适配说明）；核心不可用抛 RuntimeError fail-closed，
    绝不编造聚合结论。
    """
    # result-check: bare-string/None tasks crashed or char-split;
    # only a real sequence of task records is aggregated.
    if not isinstance(tasks, (list, tuple)):
        raise RuntimeError("aggregate result unavailable: bad tasks")
    task_list = list(tasks)
    usage_error = ""
    by_label: Any = {}
    by_label_error = False
    totals: dict[str, dict[str, str]] = {
        key: {"kind": "int", "text": "0"}
        for key in ("tokens_in", "tokens_out", "calls")
    }
    usage_get = None
    try:
        usage_truthy = bool(usage_snapshot)
    except Exception as exc:  # noqa: BLE001 - error kind is the fact
        usage_truthy = False
        usage_error = _error_code(exc)
    if usage_truthy:
        usage_get = getattr(usage_snapshot, "get", None)
        if not callable(usage_get):
            usage_error = "attribute"
            usage_get = None
    if usage_get is not None:
        try:
            by_label = usage_get("by_label", {})
        except Exception as exc:  # noqa: BLE001 - error kind is the fact
            usage_error = _error_code(exc)
            by_label = {}
        by_label_error = not callable(getattr(by_label, "get", None))
        for key in totals:
            try:
                totals[key] = _usage_int_fact(usage_get(key, 0))
            except Exception as exc:  # noqa: BLE001 - error kind is the fact
                totals[key] = {"kind": "error", "text": _error_code(exc)}

    task_facts: list[dict[str, Any]] = []
    refill: list[dict[str, Any]] = []
    for task in task_list:
        fact: dict[str, Any] = {
            "completed": False,
            "cancelled": False,
            "status_error": "",
            "label_lookup_error": "",
            "metadata_error": "",
            "result_error": "",
            "label_error": False,
            "model_error": False,
            "tokens_in": {"kind": "int", "text": "0"},
            "tokens_out": {"kind": "int", "text": "0"},
        }
        local: dict[str, Any] = {
            "task_id": None, "bot_id": None, "bot_name": None,
            "output": None, "error": None, "attempts": [],
            "model": None,
        }
        label: Any = {}
        if not by_label_error and not usage_error:
            try:
                label = by_label.get(f"task:{task.id}", {})
            except Exception as exc:  # noqa: BLE001 - error kind is the fact
                fact["label_lookup_error"] = _error_code(exc)
        try:
            fact["completed"] = bool(task.status == GraphTaskStatus.COMPLETED)
        except Exception as exc:  # noqa: BLE001 - error kind is the fact
            fact["status_error"] = _error_code(exc)
        metadata = getattr(task, "metadata", None)
        metadata_get = getattr(metadata, "get", None)
        if not callable(metadata_get):
            fact["metadata_error"] = "attribute"
        else:
            try:
                fact["cancelled"] = bool(metadata_get("cancelled"))
                local["bot_id"] = metadata_get("bot_id")
                local["bot_name"] = metadata_get("bot_name")
                local["attempts"] = _attempt_rows(metadata_get("attempts", []))
            except Exception as exc:  # noqa: BLE001 - error kind is the fact
                fact["metadata_error"] = _error_code(exc)
        try:
            # result-check: container id/error/result stringified
            # (secret fields included) into the aggregate; refill
            # fields are judged, garbage reads None, never repr.
            from src.common.result_value import (
                clean_result_id, clean_result_output)
            local["task_id"] = clean_result_id(
                getattr(task, "id", None))
            local["error"] = clean_result_output(
                getattr(task, "error", None))
            local["output"] = clean_result_output(
                getattr(task, "result", None))
            local["bot_id"] = clean_result_id(local["bot_id"])
            local["bot_name"] = clean_result_id(local["bot_name"])
        except Exception as exc:  # noqa: BLE001 - error kind is the fact
            fact["result_error"] = _error_code(exc)
        label_get = getattr(label, "get", None)
        if not callable(label_get):
            fact["label_error"] = True
        else:
            for key in ("tokens_in", "tokens_out"):
                try:
                    fact[key] = _usage_int_fact(label_get(key, 0))
                except Exception as exc:  # noqa: BLE001 - fact
                    fact[key] = {"kind": "error", "text": _error_code(exc)}
            try:
                local["model"] = label_get("model")
            except Exception:  # noqa: BLE001 - error kind is the fact
                fact["model_error"] = True
        task_facts.append(fact)
        refill.append(local)

    from src.dual_engine import aggregate_result as _core

    try:
        verdict = _core.default_client().call(
            "aggregate", _core.GLOBAL_SPACE, {
                "usage_error": usage_error,
                "by_label_error": by_label_error,
                "tasks": task_facts,
                "totals": totals,
            })
    except Exception as exc:
        raise RuntimeError(
            f"aggregate result core unavailable: {exc}") from exc
    # result-check: tampered verdict crashed refill (short/garbage
    # items, garbage total, string error) or rode verbatim
    # (container status/overall, "false" counts, bool/str tokens);
    # only shapes the TS core emits refill, else fail closed.
    from src.common.result_value import (
        clean_result_by_label, clean_result_id, clean_result_text,
        judged_result_verdict, result_error_code)
    code = result_error_code(verdict)
    if code is not None:
        raise _AGGREGATE_ERROR_TYPES.get(code, RuntimeError)(
            f"aggregate judgement error: {code}")
    judged_verdict = judged_result_verdict(verdict, len(refill))
    if judged_verdict is None:
        raise RuntimeError("aggregate result core unavailable: bad verdict")
    items: list[dict[str, Any]] = []
    for local, judged in zip(
            refill, judged_verdict["items"], strict=True):
        items.append({
            "task_id": local["task_id"],
            "bot_id": local["bot_id"],
            "bot_name": local["bot_name"],
            "status": judged["status"],
            "output": local["output"],
            "error": local["error"],
            "attempts": local["attempts"],
            "usage": {
                "tokens_in": judged["tokens_in"],
                "tokens_out": judged["tokens_out"],
                "model": clean_result_id(local["model"]),
            },
        })
    judged_total = judged_verdict["usage_total"]
    return {
        "goal_id": clean_result_id(goal_id),
        "goal_description": clean_result_text(goal_description),
        "status": judged_verdict["overall"],
        "completed": judged_verdict["completed"],
        "failed": judged_verdict["failed"],
        "skipped": judged_verdict["skipped"],
        "items": items,
        "synthesis": clean_result_text(synthesis),
        "usage_total": {
            "tokens_in": judged_total["tokens_in"],
            "tokens_out": judged_total["tokens_out"],
            "calls": judged_total["calls"],
            "by_label": clean_result_by_label(by_label),
        },
    }


def build_preassigned_graph(
    goal_id: str,
    description: str,
    specs: Sequence[Dict[str, Any]],
) -> GoalTaskGraph:
    """已确定执行者的任务图（单任务派活 / 小队子任务迁入编排的入口）。

    specs 每项：id / description / task_type / bot_id（预绑定执行者）/
    metadata（可选）。不做模型分解、不启 observability 记忆面——分解与
    执行者选择已由调用方完成，编排只负责登记、执行、聚合唯一权威。
    """
    graph = GoalTaskGraph(
        provider=object(),
        goal=GoalDefinition(id=goal_id, description=description),
        enable_observability=False,
    )
    from src.common.dispatch_value import clean_dispatch_spec

    nodes = []
    for raw_spec in specs if isinstance(specs, (list, tuple)) else []:
        spec = clean_dispatch_spec(raw_spec)
        if spec is None:
            continue
        metadata = dict(spec["metadata"])
        metadata["bot_id"] = spec["bot_id"]
        nodes.append(TaskNode(
            id=spec["id"],
            description=spec["description"],
            task_type=spec["task_type"],
            depends_on=spec["depends_on"],
            assigned_agent=spec["bot_id"] or None,
            metadata=metadata,
        ))
    graph._store_tasks(goal_id, nodes)
    return graph


class TeamOrchestrator:
    """一次团队编排的运行时。runner/cap_status/notify 全部注入，便于演练与单测。"""

    def __init__(
        self,
        graph: Any,
        members: Sequence[Dict[str, Any]],
        runner: Callable[..., str],
        *,
        lead_id: str = JARVIS_ID,
        lead_name: str = "贾维斯",
        cap_status: Optional[Callable[[str], Dict[str, Any]]] = None,
        notify: Optional[Callable[[str, Dict[str, Any]], None]] = None,
        chooser: Optional[Callable[[TaskNode, List[Dict[str, Any]]], Optional[str]]] = None,
        state_path: Optional[str] = None,
        space_id: str = "",
        delegation_registry: Any = None,
        allow_substitute: bool = True,
        synthesize: bool = True,
    ) -> None:
        self.graph = graph
        from src.common.dispatch_value import (
            judged_dispatch_id, judged_dispatch_member)

        self.members = [m for m in (
            judged_dispatch_member(m)
            for m in members if isinstance(members, (list, tuple)))
            if m is not None]
        self.runner = runner
        self.lead_id = lead_id
        self.lead_name = lead_name
        self.cap_status = cap_status
        self.notify = notify
        self.chooser = chooser
        self.state_path = state_path
        #: 序6：本编排所属 Space（空 = 由成员 space_id 归属/global_legacy）；
        #: 每次派活经委派登记唯一面登记，跨 Space/环/超深 fail-closed。
        self.space_id = judged_dispatch_id(space_id)
        self.delegation_registry = delegation_registry or _DELEGATION_REGISTRY
        #: 预绑定执行者场景（单任务派活/小队子任务）不换人、不汇总：
        #: 失败如实回调用方处置，汇总由调用方自己的账面完成。
        self.allow_substitute = allow_substitute
        self.synthesize = synthesize
        self._cancelled = threading.Event()
        # Pre-registered delegation records live here, not in
        # task.metadata: TaskNode re-judgement (goal_metadata)
        # strips non-JSON values, so a record parked in metadata
        # vanished before _run_one and the same delegation was
        # re-registered inside its own chain -> false cycle.
        self._preregistered: Dict[str, Any] = {}
        self._bot_locks: Dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()
        # 同一编排的 run() 串行化：并发重复 run() 曾把同一任务以
        # 同一 idempotency_key 执行两次（实测），runner 副作用重复。
        # RLock 允许 runner 内同线程嵌套 run，跨线程重复调用排队后
        # 看到终态、零重复执行。
        self._run_lock = threading.RLock()

    # -- 计划（预览，不执行） -------------------------------------------------
    def plan(self, goal_id: str) -> Dict[str, Any]:
        tasks = self.graph.get_tasks_for_goal(goal_id)
        assignments = select_assignments(tasks, self.members, chooser=self.chooser)
        by_id = {str(m["id"]): m for m in self.members}
        preview = []
        for task in tasks:
            bot_id = assignments.get(task.id)
            bot = by_id.get(bot_id or "")
            task.metadata["bot_name"] = (bot or {}).get("name") if bot else None
            preview.append({
                "task_id": task.id,
                "description": task.description,
                "task_type": task.task_type,
                "depends_on": list(task.depends_on),
                "bot_id": bot_id,
                "bot_name": (bot or {}).get("name") if bot else None,
                "select_reason": task.metadata.get("select_reason"),
            })
        return {
            "goal_id": goal_id,
            "goal_description": self.graph.goal.description if self.graph.goal else "",
            "task_count": len(tasks),
            "member_count": len([m for m in self.members if m.get("hidden") is not True]),
            "tasks": preview,
            "unassigned": [p["task_id"] for p in preview if not p["bot_id"]],
        }

    # -- 取消（软取消：未开始的置 skipped 口径，进行中的自然收尾） ------------
    def request_cancel(self) -> None:
        self._cancelled.set()

    # -- 执行 -----------------------------------------------------------------
    def _bot_lock(self, bot_id: str) -> threading.Lock:
        # ci40 orch/team: child ids are dispatch identities
        # (team:files), not principals; principal judgement
        # refused the colon namespace and every team subtask
        # failed before running.
        from src.common.dispatch_value import judged_dispatch_id
        judged = judged_dispatch_id(bot_id) or None
        if judged is None:
            raise ValueError("invalid bot lock id")
        with self._locks_guard:
            return self._bot_locks.setdefault(judged, threading.Lock())

    def _member_brief_for(self, task: TaskNode, handover: Optional[Dict[str, str]] = None) -> str:
        return build_brief(self.graph.tasks, task, handover=handover)

    def _pool_space_error(self) -> Optional[str]:
        """成员池 Space 一致性（编排权威自守，不靠调用方预检）。

        池内混多个 Space、或成员 Space 与编排 Space 不一致，整单
        跨 Space 拒绝：space 省略时不得逐个采纳成员 Space 把两边
        都跑了再汇总混流；space 自报一侧时也不得先跑同侧再拒异侧
        （零执行）。hidden 成员不进池、不计；空 Space 成员是
        global_legacy 未绑桶，不构成跨界。
        """
        from src.common.dispatch_value import judged_dispatch_id

        spaces = {
            judged_dispatch_id(m.get("space_id"))
            for m in self.members if m.get("hidden") is not True
        } - {""}
        if len(spaces) > 1:
            return (
                "跨 Space 派活被拒绝：成员池混了不同 Space"
                f"（{'、'.join(sorted(spaces))}），跨 Space 派活默认禁止，"
                "不静默改派。"
            )
        if self.space_id and spaces and spaces != {self.space_id}:
            return (
                "跨 Space 派活被拒绝：成员属 Space "
                f"{next(iter(spaces))}，编排 Space 为 {self.space_id}。"
                "跨 Space 派活默认禁止，不静默改派。"
            )
        return None

    def register_dispatch(self, task: TaskNode, bot_id: str) -> Any:
        """同步预登记一次派活（异步派活的受理门）。

        跨 Space/环/超深在此 fail-closed 抛 DelegationRejected，调用方
        据此同步拒绝、不建任务、不标忙；登记成功后 _run_one 消费同一
        记录执行，不重复登记。成员 space 归属与 _run_one 同口径。
        """
        pool_error = self._pool_space_error()
        if pool_error:
            raise DelegationRejected(pool_error)
        from src.common.dispatch_value import judged_dispatch_id

        bot_id = judged_dispatch_id(bot_id)
        member = next(
            (m for m in self.members
             if judged_dispatch_id(m.get("id")) == bot_id), {})
        member_space = judged_dispatch_id(member.get("space_id"))
        if not isinstance(task.metadata, dict):
            task.metadata = {}
        record = self.delegation_registry.register(
            parent_agent_id=self.lead_id,
            child_agent_id=bot_id,
            space_id=self.space_id or member_space,
            child_space_id=member_space or None,
            goal=self.graph.goal.description if self.graph.goal else "",
            task_id=(judged_dispatch_id(
                task.metadata.get("delegation_task_id"))
                or judged_dispatch_id(task.id)),
            chain=current_chain(),
        )
        self._preregistered[judged_dispatch_id(task.id)] = record
        task.metadata["delegation_id"] = record.delegation_id
        return record

    def _run_one(self, task: TaskNode, bot_id: str, brief: str, attempt: int) -> str:
        if self.cap_status is not None and bot_id != self.lead_id:
            status = self.cap_status(bot_id)
            if status.get("capped"):
                raise MemberCapReached(
                    f"成员「{task.metadata.get('bot_name') or bot_id}」本月用量已达上限"
                    f"（${status.get('cap_usd')}），这件活先停。要继续，去设置里调高它的上限。"
                )
        # Lead 兜底自执行不是委派：成员池含 Lead 本人且选择器把活
        # 兜底派给 Lead 时，parent==child 是「自己干自己的活」，
        # 不是互调成环（agent_goal 的成员池恒含 Lead 作兜底）。
        # 不登记委派，但链上下文仍带上 Lead：执行中再反手派回
        # Lead 的嵌套编排照样被环检测拒绝。池 Space 一致性照守。
        if bot_id == self.lead_id and self.lead_id not in current_chain():
            pool_error = self._pool_space_error()
            if pool_error:
                raise DelegationRejected(pool_error)
            with self._bot_lock(bot_id):
                return run_with_chain(
                    current_chain() + (self.lead_id,),
                    self.runner,
                    bot_id,
                    brief,
                    idempotency_key=f"{self.graph.goal.id if self.graph.goal else 'goal'}:{task.id}:{attempt}",
                )
        from src.common.dispatch_value import judged_dispatch_id

        record = self._preregistered.pop(
            judged_dispatch_id(task.id), None)
        if record is None or record.child_agent_id != bot_id:
            if record is not None:
                self.delegation_registry.finish(
                    record.delegation_id, status="failed",
                    error="预登记执行者与实际执行者不一致，作废重登记")
            record = self.register_dispatch(task, bot_id)
            self._preregistered.pop(judged_dispatch_id(task.id), None)
        try:
            with self._bot_lock(bot_id):
                result = run_with_chain(
                    record.chain,
                    self.runner,
                    bot_id,
                    brief,
                    idempotency_key=f"{self.graph.goal.id if self.graph.goal else 'goal'}:{task.id}:{attempt}",
                )
        except BaseException as exc:
            self.delegation_registry.finish(
                record.delegation_id, status="failed", error=str(exc))
            raise
        self.delegation_registry.finish(record.delegation_id, status="completed")
        return result

    def _executor(self, agent_id: str, description: str, task: TaskNode) -> str:
        if self._cancelled.is_set():
            task.metadata["cancelled"] = True
            raise OrchestrationCancelled("用户已喊停，这个任务没有开始。")
        bot_id = task.metadata.get("bot_id")
        if not bot_id:
            raise NoMemberAvailable("群里没有能干这活的成员（成员池为空或无人匹配）。")
        by_id = {str(m["id"]): m for m in self.members}
        # retry-check-c: stock attempts garbage crashed substitute
        # retry (non-list setdefault / non-dict last row); judged rows.
        attempts: List[Dict[str, Any]] = _attempt_rows(
            task.metadata.get("attempts"))
        task.metadata["attempts"] = attempts
        tried: List[str] = []
        current = bot_id
        # I/J v6: attempt 序号跨恢复轮次推进（超时恢复后 attempts
        # 已有一行，idempotency_key 不与上一轮同键）；换人上限按
        # 本轮 tries 计，恢复轮仍可换人一次。
        attempt_no = len(attempts)
        tries = 0
        while True:
            attempt_no += 1
            tries += 1
            bot = by_id.get(current, {})
            task.metadata["bot_id"] = current
            task.metadata["bot_name"] = bot.get("name")
            task.assigned_agent = current
            handover = None
            if attempts:
                last = attempts[-1]
                handover = {"from_name": last.get("bot_name") or last.get("bot_id") or "",
                            "error": last.get("error") or ""}
            brief = self._member_brief_for(task, handover=handover)
            try:
                return self._run_one(task, current, brief, attempt_no)
            except DelegationRejected as exc:
                attempts.append({"bot_id": current, "bot_name": bot.get("name"),
                                 "error": str(exc)})
                raise
            except MemberCapReached:
                attempts.append({"bot_id": current, "bot_name": bot.get("name"),
                                 "error": "已达月度用量上限（不换人重试）"})
                raise
            except OrchestrationCancelled:
                raise
            except Exception as exc:  # 成员失败：换人重试 1 次（同岗位优先）
                attempts.append({"bot_id": current, "bot_name": bot.get("name"),
                                 "error": str(exc)})
                tried.append(current)
                if not self.allow_substitute or tries >= 2:
                    raise
                substitute = self._find_substitute(task, tried)
                if substitute is None:
                    raise
                current = substitute

    def _find_substitute(self, task: TaskNode, tried: List[str]) -> Optional[str]:
        # Judgement (same-job-first + reputation/load) is the
        # TS core's sole authority; see find_substitute above.
        return find_substitute(task, self.members, tried, self.lead_id)

    def run(
        self,
        goal_id: str,
        *,
        task_timeout_seconds: float = 300.0,
        max_parallel: int = 3,
    ) -> Dict[str, Any]:
        with self._run_lock:
            return self._run_once(
                goal_id,
                task_timeout_seconds=task_timeout_seconds,
                max_parallel=max_parallel,
            )

    def _run_once(
        self,
        goal_id: str,
        *,
        task_timeout_seconds: float = 300.0,
        max_parallel: int = 3,
    ) -> Dict[str, Any]:
        from src.ai.usage_meter import meter_scope, snapshot

        plan = self.plan(goal_id)
        tasks = self.graph.get_tasks_for_goal(goal_id)
        started = time.time()
        synthesis: Optional[str] = None
        synthesis_error: Optional[str] = None
        pool_error = self._pool_space_error()
        with meter_scope() as meter:
            if pool_error:
                # 跨 Space 整单拒绝：成员与汇总 runner 均零调用，
                # 子任务如实记 failed（不先跑同侧、不汇总混流）。
                for task in tasks:
                    if task.metadata.get("kind") == "synthesis":
                        continue
                    task.status = GraphTaskStatus.FAILED
                    task.error = pool_error
                    task.metadata["attempts"] = _attempt_rows(
                        task.metadata.get("attempts"))
                    task.metadata["attempts"].append(
                        {"bot_id": task.metadata.get("bot_id"),
                         "bot_name": task.metadata.get("bot_name"),
                         "error": pool_error})
            else:
                self.graph.execute_graph(
                    goal_id,
                    self._executor,
                    max_parallel=max_parallel,
                    task_timeout_seconds=task_timeout_seconds,
                    pass_task=True,
                )
            # 汇总：Lead 在图外追加一轮（裁决 1）。成员全失败也照样汇总，
            # 如实交代；汇总本身失败则 synthesis=None 并在聚合里注明。
            # 跨 Space 整单拒绝时不汇总（零 runner 调用）。
            if self.synthesize and not pool_error:
                brief = build_synthesis_brief(
                    self.graph.goal.description if self.graph.goal else "", tasks)
                try:
                    synthesis = self.runner(
                        self.lead_id, brief,
                        idempotency_key=f"{goal_id}:synthesis",
                    )
                except Exception as exc:  # noqa: BLE001 - 汇总失败如实标注，不假装
                    synthesis_error = str(exc)
            usage = snapshot(meter)
        result = aggregate(
            goal_id,
            self.graph.goal.description if self.graph.goal else "",
            tasks,
            synthesis=synthesis,
            usage_snapshot=usage,
        )
        result["plan"] = plan
        result["duration_seconds"] = round(time.time() - started, 2)
        if not result["usage_total"]["calls"]:
            # 生产路径下成员每轮自带计量并记入各自的账号账本（按 Bot 在
            # 用量面可查）；本聚合的 by_label 只统计直接在本作用域内上报
            # 的调用。不许拿 0 冒充「没花钱」，在此明示账的去处。
            result["usage_note"] = (
                "成员各自的用量已记入其账号账本（按 Bot 查用量）；"
                "此处仅统计编排作用域内直接上报的调用。"
            )
        if synthesis_error:
            result["synthesis_error"] = synthesis_error
        if self.state_path:
            try:
                self.graph.save_state(self.state_path)
                result["state_path"] = self.state_path
            except Exception as exc:  # noqa: BLE001 - 存档失败不改变执行结论
                result["state_error"] = str(exc)
        if self.notify is not None:
            kind = "done" if result["status"] == "completed" else "stuck"
            try:
                self.notify(kind, result)
            except Exception:  # noqa: BLE001 - 通知失败不改变执行结论
                pass
        return result
