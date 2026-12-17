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
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

#: 可复盘的目标终态；其余（cancelled/interrupted/running/…）不触发。
REVIEWABLE_GOAL_STATES = {"completed", "failed"}
#: 可复盘的工作流运行终态；cancelled（取消/拒绝/超时）无结局证据不触发。
REVIEWABLE_WORKFLOW_STATUSES = {"completed", "failed"}
_DONE_STEP_STATUSES = {"completed"}
_BAD_STEP_STATUSES = {"failed", "rejected", "cancelled"}
#: 步骤 outputs 里可作复盘证据的文本键（id/状态类键不作证据）。
_STEP_EVIDENCE_KEYS = ("summary", "result", "message", "output",
                       "text", "conclusion")
#: completed 目标里出现这些评估结论时，复盘 outcome 降为 partial。
_PARTIAL_EVAL_OUTCOMES = {"partial", "off_track", "needs_human", "failed"}
_DONE_TASK_STATUSES = {"completed", "completed_unattributed", "skipped"}
_OUTCOME_LABELS = {
    "succeeded": "成功复盘",
    "partial": "部分复盘",
    "failed": "失败复盘",
}
_MAX_EVIDENCE_CHARS = 400


def _text(value: Any) -> str:
    return str(value or "").strip()


def _clip(value: Any) -> str:
    text = " ".join(_text(value).split())
    return text[:_MAX_EVIDENCE_CHARS]


def _iso(epoch: Any) -> str:
    try:
        return datetime.fromtimestamp(
            float(epoch), tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return datetime.fromtimestamp(
            time.time(), tz=timezone.utc).isoformat()


def build_goal_retrospective(
    entry: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """目标终态条目 → 复盘记录；不满足触发口径返回 None。

    只用条目里已有的真实证据组装，不编结论：没有评估摘要、子任务
    result/error/verification 任何一项时返回 None（薄证据不编草稿，
    入口的薄结果守卫是第二道）。
    """
    if not isinstance(entry, dict):
        return None
    state = _text(entry.get("state")).lower()
    if state not in REVIEWABLE_GOAL_STATES:
        return None
    evaluation = entry.get("evaluation") or {}
    if not isinstance(evaluation, dict):
        evaluation = {}
    eval_outcome = _text(evaluation.get("outcome")).lower()
    tasks = [t for t in (entry.get("tasks") or []) if isinstance(t, dict)]
    done = [t for t in tasks
            if _text(t.get("status")).lower() in _DONE_TASK_STATUSES]
    failed = [t for t in tasks
              if _text(t.get("status")).lower() not in _DONE_TASK_STATUSES]

    if state == "failed":
        outcome = "failed"
    elif eval_outcome in _PARTIAL_EVAL_OUTCOMES or failed:
        outcome = "partial"
    else:
        outcome = "succeeded"

    evidence: List[str] = []
    # 原始证据载荷（跨源指纹用；验证结论等短泛化文本不入，
    # 防「verified」这类词把无关复盘误合并）。
    evidence_texts: List[str] = []
    summary = _clip(evaluation.get("summary"))
    if summary:
        evidence.append(f"评估摘要：{summary}")
        evidence_texts.append(summary)
    for task in done:
        result = _clip(task.get("result"))
        if result:
            evidence.append(
                f"成功做法（子任务「{_text(task.get('name')) or '未命名'}」）："
                f"{result}")
            evidence_texts.append(result)
    for task in failed:
        error = _clip(task.get("error"))
        if error:
            evidence.append(
                f"失败教训（子任务「{_text(task.get('name')) or '未命名'}」）："
                f"{error}——下次同类任务先避开这个失败点，再动手。")
            evidence_texts.append(error)
    for task in tasks:
        verification = _text(task.get("verification"))
        if verification:
            score = task.get("score")
            score_text = f"，得分 {score}" if isinstance(
                score, (int, float)) else ""
            evidence.append(
                f"验证结论（子任务「{_text(task.get('name')) or '未命名'}」）："
                f"{verification}{score_text}。")
    if not evidence:
        return None

    label = _OUTCOME_LABELS[outcome]
    lines = [
        f"复盘结论：目标{_text(entry.get('natural_language')) or '（未命名）'}"
        f"结局为{label}（终态 {state}"
        + (f"，评估 {eval_outcome}" if eval_outcome else "")
        + f"，子任务完成 {len(done)}/{len(tasks)}，未完成 {len(failed)}）。",
        *evidence,
    ]
    if evaluation.get("replan_required"):
        lines.append("复盘提醒：评估标记需要重新规划，下次先调整计划再执行。")
    return {
        "outcome": outcome,
        "title": f"{label}：{_text(entry.get('natural_language')) or '未命名目标'}",
        "text": "\n".join(lines),
        "goal_id": _text(entry.get("goal_id")),
        "employee_id": _text(entry.get("assigned_agent")),
        "occurred_at": _iso(entry.get("completed_at")),
        "task_ids": [_text(t.get("id")) for t in tasks if _text(t.get("id"))][:20],
        "evaluation_outcome": eval_outcome,
        "completed_task_count": len(done),
        "failed_task_count": len(failed),
        "evidence_texts": evidence_texts,
    }


def on_goal_retrospective(
    entry: Dict[str, Any],
    *,
    submitted_by: str = "",
    owner_account_id: str = "",
    employee_id: str = "",
    role: str = "",
    store: Any = None,
    approval_store: Any = None,
) -> Dict[str, Any]:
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
) -> Dict[str, Any]:
    """队员任务失败终态 → 失败复盘草稿。永不抛异常。

    只记真实错误原文与通用避坑提醒，不编失败原因之外的结论。
    """
    try:
        error = _clip(error_text)
        if not error:
            return {"status": "skipped", "reason": "no failure evidence"}
        from . import skill_draft_auto

        title = _text(task_title) or "未命名任务"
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


def _workflow_employee_id(run: Dict[str, Any]) -> str:
    """员工归属只认 inputs 盖章/写明键（与吉祥物归属同一口径）。"""
    inputs = run.get("inputs") if isinstance(run, dict) else None
    if not isinstance(inputs, dict):
        return ""
    for key in ("bot_id", "from_bot", "agent_id", "employee_id"):
        value = inputs.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _step_evidence_text(step: Dict[str, Any]) -> str:
    outputs = step.get("outputs")
    if not isinstance(outputs, dict):
        return ""
    for key in _STEP_EVIDENCE_KEYS:
        text = _clip(outputs.get(key))
        if text:
            return text
    return ""


def build_workflow_retrospective(
    run: Dict[str, Any],
    steps: Any = None,
) -> Optional[Dict[str, Any]]:
    """工作流运行终态 + 步骤 → 复盘记录；不满足触发口径返回 None。

    只用已落盘的真实证据组装：步骤 outputs 文本 / 步骤 error /
    run error 全无时返回 None（空跑/只有 end 节点不编草稿）。
    """
    if not isinstance(run, dict):
        return None
    status = _text(run.get("status")).lower()
    if status not in REVIEWABLE_WORKFLOW_STATUSES:
        return None
    step_rows = [s for s in (steps or []) if isinstance(s, dict)]
    done = [s for s in step_rows
            if _text(s.get("status")).lower() in _DONE_STEP_STATUSES]
    bad = [s for s in step_rows
           if _text(s.get("status")).lower() in _BAD_STEP_STATUSES]

    if status == "failed":
        outcome = "failed"
    elif bad:
        outcome = "partial"
    else:
        outcome = "succeeded"

    evidence: List[str] = []
    evidence_texts: List[str] = []
    # agent/task 节点步骤 outputs 带 goal_id：与目标复盘的跨源关联键
    # （同一目标在流程里跑完，目标复盘与流程复盘只产一份）。
    goal_ids: List[str] = []
    for step in step_rows:
        outputs = step.get("outputs")
        if isinstance(outputs, dict):
            goal_id = _text(outputs.get("goal_id"))
            if goal_id and goal_id not in goal_ids:
                goal_ids.append(goal_id)
    for step in done:
        text = _step_evidence_text(step)
        if text:
            evidence.append(
                f"成功做法（步骤「{_text(step.get('name')) or _text(step.get('node_id')) or '未命名'}」）："
                f"{text}")
            evidence_texts.append(text)
    seen_errors = set()
    for step in bad:
        error = _clip(step.get("error"))
        if error and error not in seen_errors:
            seen_errors.add(error)
            evidence.append(
                f"失败教训（步骤「{_text(step.get('name')) or _text(step.get('node_id')) or '未命名'}」）："
                f"{error}——下次同类流程先避开这个失败点，再动手。")
            evidence_texts.append(error)
    run_error = _clip(run.get("error"))
    if run_error and run_error not in seen_errors:
        evidence.append(
            f"失败教训（运行终态）：{run_error}"
            "——下次同类流程先避开这个失败点，再动手。")
        evidence_texts.append(run_error)
    if not evidence:
        return None

    name = _text(run.get("name")) or "未命名流程"
    label = _OUTCOME_LABELS[outcome]
    lines = [
        f"复盘结论：工作流「{name}」结局为{label}（终态 {status}"
        f"，步骤完成 {len(done)}/{len(step_rows)}，失败 {len(bad)}）。",
        *evidence,
    ]
    return {
        "outcome": outcome,
        "title": f"{label}：{name}",
        "text": "\n".join(lines),
        "run_id": _text(run.get("run_id")),
        "definition_id": _text(run.get("def_id")),
        "employee_id": _workflow_employee_id(run),
        "occurred_at": _iso(run.get("finished_at")),
        "step_ids": [_text(s.get("step_id")) for s in step_rows
                     if _text(s.get("step_id"))][:20],
        "completed_step_count": len(done),
        "failed_step_count": len(bad),
        "evidence_texts": evidence_texts,
        "goal_ids": goal_ids[:20],
    }


def on_workflow_run_retrospective(
    run: Dict[str, Any],
    steps: Any = None,
    *,
    submitted_by: str = "",
    owner_account_id: str = "",
    store: Any = None,
    approval_store: Any = None,
) -> Dict[str, Any]:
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
