"""技能草稿复盘漏斗：真实复盘/失败信号 → 草稿自动产出入口。

实查（2026-12-16）：仓内没有独立的「复盘完成」漏斗；真实存在的
复盘信号是目标终态条目里的 evaluation（outcome/summary/replan）+
逐子任务 status/result/error/verification，以及队员任务失败终态
（team_store.fail_task）。本模块把这些已有信号组装成复盘记录，
喂入 skill_draft_auto.on_skill_draft_event 的
retrospective_completed 事件——校验（Hermes/分级/风险扫描）、
待审队列、审批卡、去重、限频全部沿用既有链，绝不绕过。

触发口径（明确、可测）：

* 目标：终态 state ∈ {completed, failed} 且有真实证据（评估摘要 /
  子任务 result / error / verification 任一）才复盘；cancelled /
  interrupted / running 不复盘（没有可复盘的结局证据）。
* 队员任务：fail_task 落终态后复盘失败教训；完成路径已有
  team_task_completed，不重复。
* 工作流运行：终态 status ∈ {completed, failed} 且有真实证据
  （步骤 outputs 文本 / 步骤 error / run error 任一）才复盘；
  cancelled（含审批拒绝/超时）/waiting/running 不复盘。员工归属
  只认 run inputs 里服务端盖章/派活方写明的
  bot_id/from_bot/agent_id/employee_id，submitted_by 是账号不猜
  员工。喂 retrospective_completed（如实结局），不喂
  workflow_run_completed 的完成口径（failed 会被完成守卫拒）。
* 失败不冒充成功：outcome 由终态+evaluation+子任务成败推导，
  completed 但评估 partial/off_track/needs_human/failed 或有子任务
  失败一律 partial；failed 一律 failed。标题与正文行都标明
  成功/部分/失败，失败行写「失败教训」不写「成功做法」。
* flag 默认关：本模块不自带开关，统一受
  JARVIS_SKILL_DRAFT_AUTO_ENABLED（默认关）与草稿链 flag 约束，
  入口永不抛异常，复盘产出失败不影响主任务终态。
* 来源可追溯：metadata 带 review_source_kind/id、review_outcome、
  review_employee_id、review_occurred_at（目标终态时间）、
  review_task_ids、评估 outcome 与子任务成败计数。
* 跨源合并（agent 节点流程：目标复盘与工作流复盘是同一份工作）：
  组装器另收集原始证据载荷 review_evidence_texts（auto 漏斗归一化
  哈希成指纹落盘，原文不重复存）与关联源 id
  review_linked_source_ids（工作流步骤 outputs 的 goal_id）；
  同证据/同关联目标只产一份，第二来源并入既有草稿
  review_merged_sources（见 skill_draft_auto）。

判定权威（dual145 A）：可复盘终态门、子任务/步骤分区、outcome
推导、证据选取序与错误去重、400 字证据截断上限、id 去重与
20 上限、员工归属键优先、步骤证据键优先，唯一权威在 TS 核心
sidecar/src/skill-draft-review-judgement.ts（IPC
skill.draft_review，global_legacy 信封）；本模块只抽 typed
facts（等值事实/存在布尔/长度/等值 token），标题/证据/错误/
名称/id 原文不进 IPC、本地回填。核心不可用 fail-closed 抛错、
不编造复盘（on_* wrapper 照旧转 status=failed，不拖垮终态）。
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)

#: 可复盘的目标终态（登记名；判定在 TS 核心）。
REVIEWABLE_GOAL_STATES = {"completed", "failed"}
#: 可复盘的工作流运行终态（登记名；判定在 TS 核心）。
REVIEWABLE_WORKFLOW_STATUSES = {"completed", "failed"}
# 状态/键词表：adapter 只按词表抽等值/存在事实，集合判定在 TS。
_TERMINAL_VALUES = ("completed", "failed")
_DONE_TASK_VALUES = ("completed", "completed_unattributed", "skipped")
_DONE_STEP_VALUES = ("completed",)
_BAD_STEP_VALUES = ("failed", "rejected", "cancelled")
_STEP_EVIDENCE_KEYS = ("summary", "result", "message", "output",
                       "text", "conclusion")
_PARTIAL_EVAL_VALUES = ("partial", "off_track", "needs_human", "failed")
_EMPLOYEE_KEYS = ("bot_id", "from_bot", "agent_id", "employee_id")
_OUTCOME_LABELS = {
    "succeeded": "成功复盘",
    "partial": "部分复盘",
    "failed": "失败复盘",
}


def _text(value: Any) -> str:
    return str(value or "").strip()


def _collapsed(value: Any) -> str:
    return " ".join(_text(value).split())


def _iso(epoch: Any) -> str:
    try:
        return datetime.fromtimestamp(
            float(epoch), tz=UTC).isoformat()
    except (TypeError, ValueError, OSError):
        return datetime.fromtimestamp(
            time.time(), tz=UTC).isoformat()


class _SkillDraftFacts:
    """Typed-fact extraction: captured conversion errors
    replay only when the TS core reaches them in the old
    evaluation order; equality tokens keep text local."""

    def __init__(self) -> None:
        self.errors: list[BaseException] = []
        self.tokens: dict[str, int] = {}

    def capture(self, produce: Callable[[], Any]) -> tuple[int | None, Any]:
        try:
            return None, produce()
        except BaseException as exc:  # replayed verbatim by TS order
            self.errors.append(exc)
            return len(self.errors) - 1, None

    def token(self, text: str) -> int:
        if text not in self.tokens:
            self.tokens[text] = len(self.tokens)
        return self.tokens[text]

    def replay(self, verdict: dict[str, Any]) -> None:
        if verdict.get("outcome") == "replay":
            raise self.errors[int(verdict["ref"])]


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import skill_draft_review as contract

    return contract.judge(method, "", params)


def _status_fact(facts: _SkillDraftFacts, produce: Callable[[], Any],
                 values: tuple[str, ...]) -> tuple[dict[str, Any], str]:
    ref, text = facts.capture(lambda: _text(produce()).lower())
    text = text or ""
    return {"conv_ref": ref, "eq": [text == v for v in values],
            "present": bool(text)}, text


def _text_fact(facts: _SkillDraftFacts,
               produce: Callable[[], Any]) -> tuple[dict[str, Any], str]:
    ref, text = facts.capture(lambda: _text(produce()))
    text = text or ""
    return {"conv_ref": ref, "present": bool(text)}, text


def _clip_fact(facts: _SkillDraftFacts,
               produce: Callable[[], Any]) -> tuple[dict[str, Any], str]:
    ref, text = facts.capture(lambda: _collapsed(produce()))
    text = text or ""
    return {"conv_ref": ref, "length": len(text)}, text


def _id_facts(facts: _SkillDraftFacts, row: dict[str, Any],
              key: str) -> tuple[dict[str, Any], dict[str, Any], str]:
    cond, cond_text = _text_fact(facts, lambda: row.get(key))
    if cond_text:
        value, value_text = _text_fact(facts, lambda: row.get(key))
    else:
        value, value_text = {"conv_ref": None, "present": False}, ""
    return cond, value, value_text


def build_goal_retrospective(
    entry: dict[str, Any],
) -> dict[str, Any] | None:
    """目标终态条目 → 复盘记录；不满足触发口径返回 None。

    判定在 TS 核心（见模块头）；本函数只抽 typed facts 并按
    核心证据计划本地回填原文。核心不可用抛错（fail-closed）。
    """
    facts = _SkillDraftFacts()
    if not isinstance(entry, dict):
        verdict = _judge("goal", {"is_dict": False})
        facts.replay(verdict)
        return None
    state_fact, state = _status_fact(
        facts, lambda: entry.get("state"), _TERMINAL_VALUES)
    eval_ref, raw_eval = facts.capture(
        lambda: entry.get("evaluation") or {})
    evaluation = raw_eval if isinstance(raw_eval, dict) else {}
    outcome_fact, eval_outcome = _status_fact(
        facts, lambda: evaluation.get("outcome"), _PARTIAL_EVAL_VALUES)
    tasks_ref, rows = facts.capture(
        lambda: [t for t in (entry.get("tasks") or [])
                 if isinstance(t, dict)])
    rows = rows or []
    row_facts: list[dict[str, Any]] = []
    local: list[dict[str, Any]] = []
    for row in rows:
        done_fact, _ = _status_fact(
            facts, lambda row=row: row.get("status"), _DONE_TASK_VALUES)
        row_facts.append({
            "done_ref": done_fact["conv_ref"],
            "done_eq_fact": {"eq": done_fact["eq"]},
        })
        local.append({})
    for i, row in enumerate(rows):
        failed_fact, _ = _status_fact(
            facts, lambda row=row: row.get("status"), _DONE_TASK_VALUES)
        row_facts[i]["failed_ref"] = failed_fact["conv_ref"]
        row_facts[i]["failed_eq_fact"] = {"eq": failed_fact["eq"]}
    summary_fact, summary = _clip_fact(
        facts, lambda: evaluation.get("summary"))
    for i, row in enumerate(rows):
        result_fact, result = _clip_fact(
            facts, lambda row=row: row.get("result"))
        name_fact, name = _text_fact(facts, lambda row=row: row.get("name"))
        row_facts[i]["result"] = result_fact
        row_facts[i]["name_done"] = name_fact
        local[i]["result"] = result
        local[i]["name_done"] = name
    for i, row in enumerate(rows):
        error_fact, error = _clip_fact(
            facts, lambda row=row: row.get("error"))
        name_fact, name = _text_fact(facts, lambda row=row: row.get("name"))
        row_facts[i]["error"] = error_fact
        row_facts[i]["name_failed"] = name_fact
        local[i]["error"] = error
        local[i]["name_failed"] = name
    for i, row in enumerate(rows):
        verif_fact, verification = _text_fact(
            facts, lambda row=row: row.get("verification"))
        score_ref, score = facts.capture(lambda row=row: row.get("score"))
        name_fact, name = _text_fact(facts, lambda row=row: row.get("name"))
        row_facts[i]["verification"] = verif_fact
        row_facts[i]["score"] = {
            "conv_ref": score_ref,
            "numeric": isinstance(score, (int, float)),
        }
        row_facts[i]["name_verification"] = name_fact
        local[i]["verification"] = verification
        local[i]["score"] = score
        local[i]["name_verification"] = name
    natural_fact, natural = _text_fact(
        facts, lambda: entry.get("natural_language"))
    replan_ref, replan = facts.capture(
        lambda: bool(evaluation.get("replan_required")))
    natural_value_fact, natural_value = _text_fact(
        facts, lambda: entry.get("natural_language"))
    goal_id_fact, goal_id = _text_fact(facts, lambda: entry.get("goal_id"))
    employee_fact, employee = _text_fact(
        facts, lambda: entry.get("assigned_agent"))
    occurred_ref, occurred = facts.capture(
        lambda: _iso(entry.get("completed_at")))
    for i, row in enumerate(rows):
        cond, value, id_text = _id_facts(facts, row, "id")
        row_facts[i]["id"] = cond
        row_facts[i]["id_value"] = value
        local[i]["id"] = id_text

    verdict = _judge("goal", {
        "is_dict": True,
        "state": state_fact,
        "evaluation": {
            "conv_ref": eval_ref,
            "outcome": outcome_fact,
            "summary": summary_fact,
            "replan": {"conv_ref": replan_ref, "truthy": bool(replan)},
        },
        "tasks": {"conv_ref": tasks_ref, "rows": row_facts},
        "natural": natural_fact,
        "natural_value": natural_value_fact,
        "goal_id": goal_id_fact,
        "employee": employee_fact,
        "occurred": {"conv_ref": occurred_ref},
    })
    facts.replay(verdict)
    if verdict.get("outcome") != "review":
        return None

    outcome = str(verdict["review_outcome"])
    label = _OUTCOME_LABELS[outcome]

    def evidence_line(entry_plan: dict[str, Any]) -> str:
        kind = entry_plan["kind"]
        index = int(entry_plan["index"])
        take = int(entry_plan.get("take") or 0)
        if kind == "summary":
            return f"评估摘要：{summary[:take]}"
        if kind == "done_result":
            name = local[index]["name_done"] or "未命名"
            return (f"成功做法（子任务「{name}」）："
                    f"{local[index]['result'][:take]}")
        if kind == "failed_error":
            name = local[index]["name_failed"] or "未命名"
            return (f"失败教训（子任务「{name}」）："
                    f"{local[index]['error'][:take]}"
                    "——下次同类任务先避开这个失败点，再动手。")
        name = local[index]["name_verification"] or "未命名"
        score_text = (f"，得分 {local[index]['score']}"
                      if entry_plan.get("numeric_score") else "")
        return (f"验证结论（子任务「{name}」）："
                f"{local[index]['verification']}{score_text}。")

    def evidence_text(entry_plan: dict[str, Any]) -> str:
        kind = entry_plan["kind"]
        index = int(entry_plan["index"])
        take = int(entry_plan.get("take") or 0)
        if kind == "summary":
            return summary[:take]
        if kind == "done_result":
            return local[index]["result"][:take]
        return local[index]["error"][:take]

    evidence = [evidence_line(p) for p in verdict["evidence"]]
    lines = [
        f"复盘结论：目标{natural or '（未命名）'}"
        f"结局为{label}（终态 {state}"
        + (f"，评估 {eval_outcome}"
           if verdict.get("eval_outcome_present") else "")
        + f"，子任务完成 {verdict['completed_count']}"
          f"/{verdict['total_count']}，未完成 {verdict['failed_count']}）。",
        *evidence,
    ]
    if verdict.get("replan"):
        lines.append("复盘提醒：评估标记需要重新规划，下次先调整计划再执行。")
    return {
        "outcome": outcome,
        "title": f"{label}：{natural_value or '未命名目标'}",
        "text": "\n".join(lines),
        "goal_id": goal_id,
        "employee_id": employee,
        "occurred_at": occurred,
        "task_ids": [local[i]["id"] for i in verdict["id_indices"]],
        "evaluation_outcome": eval_outcome,
        "completed_task_count": verdict["completed_count"],
        "failed_task_count": verdict["failed_count"],
        "evidence_texts": [evidence_text(p)
                           for p in verdict["evidence_texts"]],
    }


def on_goal_retrospective(
    entry: dict[str, Any],
    *,
    submitted_by: str = "",
    owner_account_id: str = "",
    employee_id: str = "",
    role: str = "",
    store: Any = None,
    approval_store: Any = None,
) -> dict[str, Any]:
    """目标终态复盘 → 草稿漏斗。永不抛异常，返回 outcome dict。"""
    try:
        review = build_goal_retrospective(entry)
        if review is None:
            return {"status": "skipped",
                    "reason": "goal not reviewable or no evidence"}
        from . import skill_draft_auto

        employee = employee_id or review["employee_id"]
        return skill_draft_auto.on_skill_draft_event(
            "retrospective_completed",
            task_title=review["title"],
            result_text=review["text"],
            status=review["outcome"],
            source_id=review["goal_id"],
            role=role,
            submitted_by=submitted_by or employee,
            owner_account_id=owner_account_id,
            employee_id=employee,
            store=store,
            approval_store=approval_store,
            extra_metadata={
                "review_source_kind": "goal",
                "review_source_id": review["goal_id"],
                "review_outcome": review["outcome"],
                "review_employee_id": employee,
                "review_occurred_at": review["occurred_at"],
                "review_task_ids": review["task_ids"],
                "review_evaluation_outcome": review["evaluation_outcome"],
                "review_completed_task_count":
                    review["completed_task_count"],
                "review_failed_task_count": review["failed_task_count"],
                "review_evidence_texts": review["evidence_texts"],
            },
        )
    except Exception as exc:  # noqa: BLE001 - 复盘不拖垮目标终态
        logger.warning("goal retrospective draft failed: %s", exc)
        return {"status": "failed", "reason": f"{type(exc).__name__}: {exc}"}


def on_team_task_failure_retrospective(
    *,
    task_title: str,
    error_text: str,
    task_id: str = "",
    employee_id: str = "",
    role: str = "",
    owner_account_id: str = "",
    store: Any = None,
    approval_store: Any = None,
) -> dict[str, Any]:
    """队员任务失败终态 → 失败复盘草稿。永不抛异常。

    跳过/截断判定在 TS 核心；核心不可用转 status=failed
    （fail-closed，不编造复盘），不拖垮派活。
    """
    try:
        facts = _SkillDraftFacts()
        error_fact, collapsed = _clip_fact(facts, lambda: error_text)
        title_fact, title_text = _text_fact(facts, lambda: task_title)
        verdict = _judge("team_failure", {
            "error": error_fact, "title": title_fact,
        })
        facts.replay(verdict)
        if verdict.get("outcome") != "review":
            return {"status": "skipped", "reason": "no failure evidence"}
        error = collapsed[:int(verdict["take"])]
        from . import skill_draft_auto

        title = title_text or "未命名任务"
        text = "\n".join([
            f"复盘结论：队员任务「{title}」失败，未交付结果。",
            f"失败教训：{error}——下次同类任务先避开这个失败点，再动手。",
            "下次同类任务先确认输入与依赖齐全，失败时保留错误原文再决定重试。",
        ])
        return skill_draft_auto.on_skill_draft_event(
            "retrospective_completed",
            task_title=f"失败复盘：{title}",
            result_text=text,
            status="failed",
            source_id=task_id,
            role=role,
            submitted_by=employee_id,
            owner_account_id=owner_account_id,
            employee_id=employee_id,
            store=store,
            approval_store=approval_store,
            extra_metadata={
                "review_source_kind": "team_task",
                "review_source_id": task_id,
                "review_outcome": "failed",
                "review_employee_id": employee_id,
                "review_occurred_at": _iso(time.time()),
                "review_task_ids": [task_id] if task_id else [],
                "review_evidence_texts": [error],
            },
        )
    except Exception as exc:  # noqa: BLE001 - 复盘不拖垮派活
        logger.warning("team task failure retrospective failed: %s", exc)
        return {"status": "failed", "reason": f"{type(exc).__name__}: {exc}"}


def build_workflow_retrospective(
    run: dict[str, Any],
    steps: Any = None,
) -> dict[str, Any] | None:
    """工作流运行终态 + 步骤 → 复盘记录；不满足触发口径返回 None。

    判定在 TS 核心（见模块头）；本函数只抽 typed facts 并按
    核心证据计划本地回填原文。核心不可用抛错（fail-closed）。
    """
    facts = _SkillDraftFacts()
    if not isinstance(run, dict):
        verdict = _judge("workflow", {"is_dict": False})
        facts.replay(verdict)
        return None
    status_fact, status = _status_fact(
        facts, lambda: run.get("status"), _TERMINAL_VALUES)
    steps_ref, rows = facts.capture(
        lambda: [s for s in (steps or []) if isinstance(s, dict)])
    rows = rows or []
    row_facts: list[dict[str, Any]] = []
    local: list[dict[str, Any]] = []
    for row in rows:
        done_fact, _ = _status_fact(
            facts, lambda row=row: row.get("status"), _DONE_STEP_VALUES)
        row_facts.append({
            "done_ref": done_fact["conv_ref"],
            "done_eq_fact": {"eq": done_fact["eq"]},
        })
        local.append({})
    for i, row in enumerate(rows):
        bad_fact, _ = _status_fact(
            facts, lambda row=row: row.get("status"), _BAD_STEP_VALUES)
        row_facts[i]["bad_ref"] = bad_fact["conv_ref"]
        row_facts[i]["bad_eq_fact"] = {"eq": bad_fact["eq"]}
    for i, row in enumerate(rows):
        outputs_ref, outputs = facts.capture(
            lambda row=row: row.get("outputs"))
        if isinstance(outputs, dict):
            goal_fact, goal_id = _text_fact(
                facts, lambda outputs=outputs: outputs.get("goal_id"))
        else:
            goal_fact, goal_id = {"conv_ref": None, "present": False}, ""
        goal_fact = dict(goal_fact)
        goal_fact["token"] = facts.token(goal_id)
        row_facts[i]["outputs_ref"] = outputs_ref
        row_facts[i]["goal_id"] = goal_fact
        local[i]["goal_id"] = goal_id
    for i, row in enumerate(rows):
        outputs_ref, outputs = facts.capture(
            lambda row=row: row.get("outputs"))
        key_facts: list[dict[str, Any]] = []
        key_texts: list[str] = []
        for key in _STEP_EVIDENCE_KEYS:
            if isinstance(outputs, dict):
                key_fact, key_text = _clip_fact(
                    facts,
                    lambda outputs=outputs, key=key: outputs.get(key))
            else:
                key_fact, key_text = {"conv_ref": None, "length": 0}, ""
            key_facts.append(key_fact)
            key_texts.append(key_text)
        name_fact, name = _text_fact(facts, lambda row=row: row.get("name"))
        node_fact, node = _text_fact(
            facts, lambda row=row: row.get("node_id"))
        row_facts[i]["evidence_outputs_ref"] = outputs_ref
        row_facts[i]["evidence_keys"] = key_facts
        row_facts[i]["name_done"] = name_fact
        row_facts[i]["node_done"] = node_fact
        local[i]["evidence_keys"] = key_texts
        local[i]["name_done"] = name
        local[i]["node_done"] = node
    for i, row in enumerate(rows):
        error_fact, error = _clip_fact(
            facts, lambda row=row: row.get("error"))
        error_fact = dict(error_fact)
        error_fact["token"] = facts.token(error[:400])
        name_fact, name = _text_fact(facts, lambda row=row: row.get("name"))
        node_fact, node = _text_fact(
            facts, lambda row=row: row.get("node_id"))
        row_facts[i]["error"] = error_fact
        row_facts[i]["name_bad"] = name_fact
        row_facts[i]["node_bad"] = node_fact
        local[i]["error"] = error
        local[i]["name_bad"] = name
        local[i]["node_bad"] = node
    run_error_fact, run_error = _clip_fact(facts, lambda: run.get("error"))
    run_error_fact = dict(run_error_fact)
    run_error_fact["token"] = facts.token(run_error[:400])
    name_fact, name_text = _text_fact(facts, lambda: run.get("name"))
    run_id_fact, run_id = _text_fact(facts, lambda: run.get("run_id"))
    def_id_fact, definition_id = _text_fact(facts, lambda: run.get("def_id"))
    inputs_ref, inputs = facts.capture(lambda: run.get("inputs"))
    employee_key_facts: list[dict[str, Any]] = []
    employee_values: list[str] = []
    for key in _EMPLOYEE_KEYS:
        if isinstance(inputs, dict):
            key_ref, value = facts.capture(
                lambda inputs=inputs, key=key: inputs.get(key))
        else:
            key_ref, value = None, None
        is_str = isinstance(value, str)
        stripped = value.strip() if is_str else ""
        employee_key_facts.append({
            "conv_ref": key_ref, "is_str": is_str,
            "present": bool(stripped),
        })
        employee_values.append(stripped)
    occurred_ref, occurred = facts.capture(
        lambda: _iso(run.get("finished_at")))
    for i, row in enumerate(rows):
        cond, value, id_text = _id_facts(facts, row, "step_id")
        row_facts[i]["id"] = cond
        row_facts[i]["id_value"] = value
        local[i]["id"] = id_text

    verdict = _judge("workflow", {
        "is_dict": True,
        "status": status_fact,
        "steps": {"conv_ref": steps_ref, "rows": row_facts},
        "run_error": run_error_fact,
        "name": name_fact,
        "run_id": run_id_fact,
        "definition_id": def_id_fact,
        "employee": {"conv_ref": inputs_ref, "keys": employee_key_facts},
        "occurred": {"conv_ref": occurred_ref},
    })
    facts.replay(verdict)
    if verdict.get("outcome") != "review":
        return None

    outcome = str(verdict["review_outcome"])
    label = _OUTCOME_LABELS[outcome]
    name = name_text or "未命名流程"

    def step_name(index: int, suffix: str) -> str:
        return (local[index][f"name_{suffix}"]
                or local[index][f"node_{suffix}"] or "未命名")

    def evidence_text(entry_plan: dict[str, Any]) -> str:
        kind = entry_plan["kind"]
        index = int(entry_plan["index"])
        take = int(entry_plan.get("take") or 0)
        if kind == "done_step":
            return local[index]["evidence_keys"][
                int(entry_plan["key_index"])][:take]
        if kind == "bad_error":
            return local[index]["error"][:take]
        return run_error[:take]

    def evidence_line(entry_plan: dict[str, Any]) -> str:
        kind = entry_plan["kind"]
        index = int(entry_plan["index"])
        text = evidence_text(entry_plan)
        if kind == "done_step":
            return f"成功做法（步骤「{step_name(index, 'done')}」）：{text}"
        if kind == "bad_error":
            return (f"失败教训（步骤「{step_name(index, 'bad')}」）：{text}"
                    "——下次同类流程先避开这个失败点，再动手。")
        return (f"失败教训（运行终态）：{text}"
                "——下次同类流程先避开这个失败点，再动手。")

    evidence = [evidence_line(p) for p in verdict["evidence"]]
    lines = [
        f"复盘结论：工作流「{name}」结局为{label}（终态 {status}"
        f"，步骤完成 {verdict['completed_count']}"
        f"/{verdict['total_count']}，失败 {verdict['failed_count']}）。",
        *evidence,
    ]
    employee_index = int(verdict["employee_key_index"])
    return {
        "outcome": outcome,
        "title": f"{label}：{name}",
        "text": "\n".join(lines),
        "run_id": run_id,
        "definition_id": definition_id,
        "employee_id": (employee_values[employee_index]
                        if employee_index >= 0 else ""),
        "occurred_at": occurred,
        "step_ids": [local[i]["id"] for i in verdict["id_indices"]],
        "completed_step_count": verdict["completed_count"],
        "failed_step_count": verdict["failed_count"],
        "evidence_texts": [evidence_text(p)
                           for p in verdict["evidence_texts"]],
        "goal_ids": [local[i]["goal_id"]
                     for i in verdict["goal_id_indices"]],
    }


def on_workflow_run_retrospective(
    run: dict[str, Any],
    steps: Any = None,
    *,
    submitted_by: str = "",
    owner_account_id: str = "",
    store: Any = None,
    approval_store: Any = None,
) -> dict[str, Any]:
    """工作流运行终态复盘 → 草稿漏斗。永不抛异常，返回 outcome dict。

    flag 先行：自动产出关时不组装、不读库，关时零影响（引擎钩子
    同样先查 flag 再读 steps，这里是第二道）。
    """
    try:
        from . import skill_draft_auto

        if not skill_draft_auto.auto_enabled():
            return {"status": "disabled", "reason": "auto flag off"}
        review = build_workflow_retrospective(run, steps)
        if review is None:
            return {"status": "skipped",
                    "reason": "workflow run not reviewable or no evidence"}
        employee = review["employee_id"]
        return skill_draft_auto.on_skill_draft_event(
            "retrospective_completed",
            task_title=review["title"],
            result_text=review["text"],
            status=review["outcome"],
            source_id=review["run_id"],
            role="工作流",
            submitted_by=submitted_by or employee
            or _text(run.get("submitted_by")),
            owner_account_id=owner_account_id
            or _text(run.get("owner_account_id")),
            employee_id=employee,
            store=store,
            approval_store=approval_store,
            extra_metadata={
                "review_source_kind": "workflow_run",
                "review_source_id": review["run_id"],
                "review_outcome": review["outcome"],
                "review_employee_id": employee,
                "review_occurred_at": review["occurred_at"],
                "review_step_ids": review["step_ids"],
                "review_definition_id": review["definition_id"],
                "review_completed_step_count":
                    review["completed_step_count"],
                "review_failed_step_count": review["failed_step_count"],
                "review_evidence_texts": review["evidence_texts"],
                "review_linked_source_ids": review["goal_ids"],
            },
        )
    except Exception as exc:  # noqa: BLE001 - 复盘不拖垮工作流终态
        logger.warning("workflow retrospective draft failed: %s", exc)
        return {"status": "failed", "reason": f"{type(exc).__name__}: {exc}"}


__all__ = [
    "REVIEWABLE_GOAL_STATES",
    "REVIEWABLE_WORKFLOW_STATUSES",
    "build_goal_retrospective",
    "build_workflow_retrospective",
    "on_goal_retrospective",
    "on_team_task_failure_retrospective",
    "on_workflow_run_retrospective",
]
