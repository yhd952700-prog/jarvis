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
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

#: 可复盘的目标终态；其余（cancelled/interrupted/running/…）不触发。
REVIEWABLE_GOAL_STATES = {"completed", "failed"}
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
    summary = _clip(evaluation.get("summary"))
    if summary:
        evidence.append(f"评估摘要：{summary}")
    for task in done:
        result = _clip(task.get("result"))
        if result:
            evidence.append(
                f"成功做法（子任务「{_text(task.get('name')) or '未命名'}」）："
                f"{result}")
    for task in failed:
        error = _clip(task.get("error"))
        if error:
            evidence.append(
                f"失败教训（子任务「{_text(task.get('name')) or '未命名'}」）："
                f"{error}——下次同类任务先避开这个失败点，再动手。")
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
            },
        )
    except Exception as exc:  # noqa: BLE001 - 复盘不拖垮派活
        logger.warning("team task failure retrospective failed: %s", exc)
        return {"status": "failed", "reason": f"{type(exc).__name__}: {exc}"}


__all__ = [
    "REVIEWABLE_GOAL_STATES",
    "build_goal_retrospective",
    "on_goal_retrospective",
    "on_team_task_failure_retrospective",
]
