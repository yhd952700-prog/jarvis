"""审查自动派活 + escalate 汇审批（V3-V10 收口分片 B，Hughes 批准）。

只做适配、接既有成熟面，不自研新核（Hughes 2026-12-19 不要自研先）：
- 审查 Bot 候选 = company_space ``bots_in_space``（Space 绑定唯一权威）；
- 派活登记 = delegation_registry（Hermes 移植，跨 Space/环/超深
  fail-closed）；派活落点 = task_ledger 子任务（单一任务账本），
  审查者在本 Space 任务里真看到待审活，不建第二账本；
- escalate 待办 = workflow_approvals（单一审批权威，kind=
  ``review_escalation``），决定走既有 ``apply_approval_decision``
  漏斗（workflow/engine.py 同 skill_draft 先例回落本模块），
  Hughes 裁决后账本状态机推进（批准=完成/拒绝=打回 running）。

不变量：自审拒绝（作者不在候选）、跨 Space 中性 404、委派链内
成员不选（环）、无可用审查者如实停 reviewing 留痕、绝不造假通过；
敏感对外发送/发布永远问的审批面不变，审查不替代审批。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Sequence

from .task_ledger import LedgerError

logger = logging.getLogger(__name__)

APPROVAL_KIND = "review_escalation"
APPROVAL_DEF_ID = "review-escalation"
APPROVAL_OPERATION = "review_escalation_decide"


def _author_of(task: Dict[str, Any], author_id: str = "") -> str:
    if str(author_id or "").strip():
        return str(author_id).strip()
    assignee = task.get("assignee") or {}
    if str(assignee.get("type") or "") in ("employee", "agent"):
        return str(assignee.get("id") or "").strip()
    return ""


def select_reviewer(
    candidates: Sequence[Dict[str, Any]], *, author_id: str = "",
    chain: Sequence[str] = (),
) -> Optional[Dict[str, Any]]:
    """同 Space 候选里选非作者、非委派链成员的第一名（绑定序确定性）。

    候选已由 bots_in_space 限定同 Space；此处再剔作者（自审拒绝）
    与链内成员（环），无可用返回 None（调用方如实停 reviewing）。
    """
    excluded = {str(author_id or "").strip()} | {str(c) for c in chain}
    for cand in candidates:
        bot_id = str(cand.get("bot_id") or "").strip()
        if bot_id and bot_id not in excluded:
            return cand
    return None


def _latest_assignment(ledger: Any, task_id: str) -> Optional[Dict[str, Any]]:
    detail = ledger.task_detail(task_id)
    if detail is None:
        return None
    return detail.get("review_assignment")


def _author_set(detail: Optional[Dict[str, Any]], author: str) -> set:
    """自审门作者集同口径：负责人 + 创建者 + 工作步执行者。

    审查步骤（kind/capability_id/status_source=peer_review）不算
    作者；自动派活跳过全集，派到的人落结论不被自审门拒。
    """
    authors = {str(author or "").strip()}
    if detail:
        authors.add(str(detail.get("owner_account_id") or "").strip())
        for step in detail.get("steps") or []:
            if not isinstance(step, dict):
                continue
            inputs = step.get("inputs") if isinstance(
                step.get("inputs"), dict) else {}
            if "peer_review" in (
                    str(step.get("kind") or "").strip(),
                    str(step.get("capability_id") or "").strip(),
                    str(step.get("status_source") or "").strip(),
                    str(inputs.get("kind") or "").strip()):
                continue
            assignee = step.get("assignee") or {}
            authors.add(str(assignee.get("id") or "").strip()
                        if isinstance(assignee, dict)
                        else str(assignee or "").strip())
    authors.discard("")
    return authors


def assign_reviewer(
    task_id: str, *, ledger: Any, space_store: Any = None,
    registry: Any = None, author_id: str = "",
    chain: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """任务进 reviewing 时自动选同 Space 非作者审查 Bot 并派活。

    返回 {assigned, reviewer_id?, delegation_id?, step_key?, reason?}。
    跨 Space/不存在中性 404（LedgerError），非 reviewing 409；
    无候选/登记拒绝不抛错：留痕停 reviewing，assigned=False。
    同 attempt 已派活则幂等返回既有派活，不重复派。
    """
    task = ledger.get_task(task_id)
    if task is None:
        raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
    space_id = str(task.get("space_id") or "")
    if str(task.get("status") or "") != "reviewing":
        raise LedgerError(
            409, "task_not_reviewing",
            f"任务不在待审核状态：{task.get('status')}")
    if not space_id:
        ledger.record_review_assignment(
            task_id, space_id=space_id, assigned=False,
            detail={"reason": "task_space_missing"})
        return {"assigned": False, "reason": "task_space_missing",
                "task_id": task_id}
    detail = ledger.task_detail(task_id)
    existing = (detail or {}).get("review_assignment")
    if existing and existing.get("assigned") and int(
            existing.get("attempt") or 0) == int(task.get("attempt_count") or 0):
        return {"assigned": True, "idempotent": True, "task_id": task_id,
                "reviewer_id": existing.get("reviewer_id"),
                "delegation_id": existing.get("delegation_id"),
                "step_key": existing.get("step_key")}
    author = _author_of(task, author_id)
    if space_store is None:
        from ..company_space import get_company_space_store

        space_store = get_company_space_store()
    candidates = space_store.bots_in_space(space_id)
    # 候选绑定 Space 复核：绑定表若混入异 Space 行（数据损坏/注入），
    # 一律剔除，绝不跨 Space 派活。
    candidates = [c for c in candidates
                  if str(c.get("space_id") or "") == space_id]
    from ..ai.delegation_registry import REGISTRY, DelegationRejected, current_chain

    effective_chain = tuple(chain) if chain is not None else current_chain()
    # 排除集 = 委派链 ∪ 作者集（负责人/创建者/工作步执行者，与
    # 账本自审门同口径）：派到步作者头上落结论必被拒，等于白派。
    excluded = tuple(effective_chain) + tuple(
        sorted(_author_set(detail, author)))
    chosen = select_reviewer(
        candidates, author_id=author, chain=excluded)
    if chosen is None:
        reason = "no_reviewer_available"
        if not (existing and not existing.get("assigned")
                and existing.get("reason") == reason
                and int(existing.get("attempt") or 0)
                == int(task.get("attempt_count") or 0)):
            ledger.record_review_assignment(
                task_id, space_id=space_id, assigned=False,
                detail={"reason": reason, "author_id": author,
                        "attempt": int(task.get("attempt_count") or 0),
                        "candidates": len(candidates)})
        return {"assigned": False, "reason": reason, "task_id": task_id,
                "author_id": author}
    reviewer_id = str(chosen.get("bot_id") or "")
    registry = registry or REGISTRY
    parent = author or "jarvis"
    try:
        record = registry.register(
            parent_agent_id=parent, child_agent_id=reviewer_id,
            space_id=space_id, parent_space_id=space_id,
            child_space_id=str(chosen.get("space_id") or ""),
            goal=f"审查任务 {task_id}：{task.get('title') or ''}",
            task_id=task_id, chain=effective_chain)
    except DelegationRejected as exc:
        ledger.record_review_assignment(
            task_id, space_id=space_id, assigned=False,
            detail={"reason": "delegation_rejected", "message": str(exc),
                    "author_id": author, "reviewer_id": reviewer_id,
                    "attempt": int(task.get("attempt_count") or 0)})
        return {"assigned": False, "reason": "delegation_rejected",
                "message": str(exc), "task_id": task_id,
                "reviewer_id": reviewer_id}
    try:
        step = ledger.create_subtask(
            task_id, name=f"审查：{task.get('title') or task_id}",
            description=(
                "互相审查/挑错：核交付物是否达成任务目标，给出 "
                "pass/fail/escalate 结论与理由（POST /v1/tasks/"
                f"{task_id}/review）。自审禁止；分歧升级 Hughes 裁决。"),
            status="pending", assignee_type="employee",
            assignee_id=reviewer_id, assignee_name=reviewer_id,
            actor="peer_review", kind="peer_review")
    except Exception:
        registry.finish(record.delegation_id, status="failed",
                        error="review subtask create failed")
        raise
    registry.finish(record.delegation_id, status="completed")
    ledger.record_review_assignment(
        task_id, space_id=space_id, assigned=True,
        detail={"reviewer_id": reviewer_id, "author_id": author,
                "delegation_id": record.delegation_id,
                "step_key": step.get("step_key"),
                "attempt": int(task.get("attempt_count") or 0)})
    return {"assigned": True, "task_id": task_id,
            "reviewer_id": reviewer_id,
            "delegation_id": record.delegation_id,
            "step_key": step.get("step_key")}


def escalate_to_approval(
    task_id: str, *, ledger: Any, approval_store: Any = None,
    owner_account_id: str, submitted_by: str = "",
    detail: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """review escalate/human_hold 汇入 workflow_approvals 既有审批面。

    同任务已有 pending 的 review_escalation 卡则幂等返回既有卡，
    不重复建单。任务须 reviewing+human_hold（escalate 形态），
    跨 Space 由账本侧校验（调用方传 task 自身 space）。
    """
    task = ledger.get_task(task_id)
    if task is None:
        raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
    space_id = str(task.get("space_id") or "")
    if str(task.get("status") or "") != "reviewing" or not task.get(
            "human_hold"):
        raise LedgerError(
            409, "task_not_escalated",
            "任务不在 escalate 待裁决状态（reviewing+human_hold）")
    if approval_store is None:
        from ..workflow.store import get_workflow_store

        approval_store = get_workflow_store()
    for card in approval_store.list_approvals(status="pending", limit=200):
        # 与账本侧 kind='task_review' 同一 escalate 待办：已有任一
        # kind 的 pending 卡即复用，绝不双建（单一审批权威）。
        if str(card.get("kind") or "") in (APPROVAL_KIND, "task_review") and str(
                card.get("ref_id") or "") == task_id:
            return card
    reviewers = (detail or {}).get("reviewers") or []
    return approval_store.create_approval(
        run_id="", step_id="", node_id="", def_id=APPROVAL_DEF_ID,
        title=f"审查分歧待裁决：{task.get('title') or task_id}",
        operation=APPROVAL_OPERATION,
        reason=(
            f"任务 {task_id} 互相审查结论 escalate（审查者 "
            f"{', '.join(str(r) for r in reviewers) or '未知'} 分歧/低分），"
            "任务停 reviewing+human_hold。批准=接受交付完成任务；"
            "拒绝=打回重做（running，attempt+1）。"),
        approvers=[owner_account_id],
        submitted_by=submitted_by or owner_account_id,
        owner_account_id=owner_account_id,
        timeout_seconds=0, kind=APPROVAL_KIND,
        proposer=submitted_by or "peer_review",
        impact="批准后任务完成；拒绝后任务打回重做",
        consequence="未裁决前任务保持 reviewing+human_hold，不自动通过",
        targets=[task_id],
        action_text=f"裁决审查分歧 {task_id}",
        source="review_escalation", ref_id=task_id,
        space_id=space_id,
        agent_id=str((task.get("assignee") or {}).get("id") or ""),
    )


def apply_escalation_decision(
    task_id: str, *, decision: str, decided_by: str = "",
    approval_id: str = "", comment: str = "", space_id: str = "",
    ledger: Any = None,
) -> Dict[str, Any]:
    """决定漏斗回落：Hughes 裁决推进账本状态机（跨 Space 中性 404）。"""
    if ledger is None:
        from .task_ledger import get_task_ledger

        ledger = get_task_ledger()
    task = ledger.apply_review_escalation_decision(
        task_id, space_id=space_id, decision=decision,
        decided_by=decided_by, approval_id=approval_id, comment=comment)
    return {"task_id": task_id, "decision": decision,
            "status": task.get("status"), "task": task}
