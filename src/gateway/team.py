"""小队网关（0.4.6，Muse+Grok 融合后端）。

Hughes 只跟一个 Jarvis 说话：``POST /v1/team/tasks`` 交一句话任务，
Jarvis 拆成子任务派给内部 worker；``GET /v1/team/tasks/{id}`` 看每
个子任务的进度（读的时候先把审批中心的结论同步回来）；需要拍板的子
任务在审批中心（``/v1/approvals``）里等 Hughes 点，点完再读本接口就
能看到结论。

没有「Bot 列表」接口：worker 不对外设入口，不能被一个一个指派。

小队成员（``/v1/team/members``）是另一回事：派活按 ``kind`` 对应的成员
执行，成员可新增、停用/启用、换模型（存在 ``team_members`` 表里）。
空白开局：首次打开不再播种 4 人，成员只在派活时按需建记录或手动新增后
出现；停用的成员对应的子任务转拍板问人。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..team import get_squad_task_store
from .account_context import (
    require_account_principal,
    require_write_account_principal,
)
from .policy import require_human_principal, require_write_principal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/team", tags=["team"])


class TeamTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500, description="一句话任务")
    auto_advance: bool = Field(
        True, description="建完立即推进：能做的子任务马上做，需要拍板的马上进审批中心"
    )


class TeamMemberRequest(BaseModel):
    kind: str = Field(..., min_length=1, max_length=64, description="成员类型（如 research/files/reminder/code，或自定）")
    name: str = Field(..., min_length=1, max_length=64, description="成员名字")
    model_id: Optional[str] = Field(
        default=None, max_length=128, description="该成员用的模型配置 id；空=未指定，用默认模型"
    )


class TeamMemberUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=64)
    kind: Optional[str] = Field(default=None, min_length=1, max_length=64)
    model_id: Optional[str] = Field(default=None, max_length=128)
    active: Optional[bool] = Field(default=None, description="停用传 false，启用传 true")


def _public_member(member: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "member_id": str(member.get("member_id") or ""),
        "kind": str(member.get("kind") or ""),
        "name": str(member.get("name") or ""),
        "model_id": member.get("model_id"),
        "active": bool(member.get("active")),
        "created_at": member.get("created_at"),
        "updated_at": member.get("updated_at"),
    }


def _push_refresh(principal: str) -> None:
    """A2b 第 16 项：小队状态变了，把真实总览/小队快照推上 WS。

    推送失败不影响本次操作（只记日志），没变化不推、下次变化再推。
    """
    try:
        from .a2b import publish_push_refresh

        publish_push_refresh(principal)
    except Exception:  # noqa: BLE001 - 推送失败不影响成员/任务操作
        import logging

        logging.getLogger(__name__).warning("team push refresh failed", exc_info=True)


@router.get("/members", response_model=Dict[str, Any])
def list_members(principal: str = Depends(require_human_principal)) -> Dict[str, Any]:
    """我的小队成员（空白开局：全新状态下是空列表；成员只在派活时按需建记录，或手动新增）。"""
    store = get_squad_task_store()
    return {"members": [_public_member(item) for item in store.list_members(principal)]}


@router.post("/members", status_code=201, response_model=Dict[str, Any])
def create_member(
    # R6 Fix-A (R6-2, C-0853): team roster is shared state -- viewer gets 403.
    req: TeamMemberRequest, principal: str = Depends(require_write_principal)
) -> Dict[str, Any]:
    """新增一个小队成员（类型 + 名字 + 可选模型）。"""
    store = get_squad_task_store()
    try:
        member = store.create_member(
            principal, req.kind, req.name, model_id=req.model_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _push_refresh(principal)
    return {"member": _public_member(member)}


@router.patch("/members/{member_id}", response_model=Dict[str, Any])
def update_member(
    member_id: str,
    req: TeamMemberUpdate,
    principal: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    """改成员：改名、换模型、停用/启用。只能改自己的成员。"""
    store = get_squad_task_store()
    changes: Dict[str, Any] = {}
    if req.name is not None:
        changes["name"] = req.name
    if req.kind is not None:
        changes["kind"] = req.kind
    if req.model_id is not None:
        changes["model_id"] = req.model_id
    if req.active is not None:
        changes["active"] = req.active
    if not changes:
        member = store.get_member(member_id, principal)
        if member is None:
            raise HTTPException(status_code=404, detail="成员不存在")
        return {"member": _public_member(member)}
    try:
        member = store.update_member(member_id, principal, **changes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if member is None:
        raise HTTPException(status_code=404, detail="成员不存在")
    _push_refresh(principal)
    return {"member": _public_member(member)}


def _sync_team_task_to_ledger(task: Dict[str, Any]) -> None:
    """任务合一：团队小队是执行视图，任务实体同步统一台账
    （source=team，旧 team- 编号原样作 task_id；子任务成果
    detail 汇入 artifacts）。失败记日志，下次触达幂等补齐。"""
    try:
        from .task_ledger import get_task_ledger

        artifacts = [
            {"kind": str(s.get("kind") or ""), "title": str(s.get("title") or ""),
             "status": str(s.get("status") or ""),
             "detail": str(s.get("detail") or "")}
            for s in task.get("subtasks") or []]
        get_task_ledger().sync_view_task(
            task_id=str(task["task_id"]), title=str(task.get("title") or ""),
            owner_account_id=str(task.get("created_by") or ""),
            status=str(task.get("status") or "running"), source="team",
            created_at=task.get("created_at"),
            updated_at=task.get("updated_at"), artifacts=artifacts)
    except Exception:  # noqa: BLE001
        import logging
        logging.getLogger(__name__).exception(
            "team task ledger sync failed: %s", task.get("task_id"))


@router.post("/tasks", response_model=Dict[str, Any])
def create_task(
    req: TeamTaskRequest, principal: str = Depends(require_write_principal)
) -> Dict[str, Any]:
    """交任务给 Jarvis：拆分子任务，派给内部 worker。"""
    store = get_squad_task_store()
    try:
        task = create_team_task(store, req.title, principal)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if req.auto_advance:
        task = advance_task(store, str(task["task_id"]), principal)
    _sync_team_task_to_ledger(task)
    _push_refresh(principal)
    return {"task": task}


@router.get("/tasks", response_model=Dict[str, Any])
def list_tasks(
    limit: int = 20, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    """我的小队任务列表（只看自己的）。"""
    store = get_squad_task_store()
    tasks = store.list_tasks(created_by=principal, limit=max(1, min(100, limit)))
    for _t in tasks:  # 存量团队任务幂等迁入台账
        _sync_team_task_to_ledger(_t)
    return {"tasks": tasks}


@router.get("/tasks/{task_id}", response_model=Dict[str, Any])
def get_task(
    task_id: str, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    """一单的详情 + 子任务进度（先同步审批中心的结论）。"""
    store = get_squad_task_store()
    task = store.get_task(task_id)
    if task is None or str(task.get("created_by")) != principal:
        raise HTTPException(status_code=404, detail="任务不存在")
    task = sync_decisions(store, task_id)
    _sync_team_task_to_ledger(task)
    return {"task": task}


@router.get("/tasks/{task_id}/events", response_model=Dict[str, Any])
def get_task_events(
    task_id: str, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    """一单的进度事件流（聊天页轮询它来显示子任务进度）。"""
    store = get_squad_task_store()
    task = store.get_task(task_id)
    if task is None or str(task.get("created_by")) != principal:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"events": store.list_events(task_id)}


@router.post("/tasks/{task_id}/advance", response_model=Dict[str, Any])
def advance(
    task_id: str, principal: str = Depends(require_write_principal)
) -> Dict[str, Any]:
    """再推进一次（只跑还排队的子任务；已拍板 / 已完成的不会重跑）。"""
    store = get_squad_task_store()
    task = store.get_task(task_id)
    if task is None or str(task.get("created_by")) != principal:
        raise HTTPException(status_code=404, detail="任务不存在")
    result = advance_task(store, task_id, principal)
    _sync_team_task_to_ledger(result)
    _push_refresh(principal)
    return {"task": result}


# ── 员工任务市场（2026-12-19）：认领 / 自动派工 / 信誉 ──────────
# 市场 = task_ledger 单账本里 pending_assignment 的任务；信誉只从
# 台账既有 completed/failed/review_verdict 投影（judge_rate Beta
# 后验判定，小样本 insufficient 不误判）；选人经 TeamOrchestrator
# .plan 唯一通道（技能/岗位匹配 + 信誉 + 当前负载）；认领是台账
# 原子条件 UPDATE，并发只有一个成功。认领/派工只定负责人、不执行，
# 执行与审批仍走既有通道，human_hold 任务不可认领。Space 守卫：
# 调用者须是任务 Space 成员（root 不限），员工须在调用者可见子树
# 且其 Space 与任务 Space 一致，跨 Space 一律中性 404。

class MarketClaimRequest(BaseModel):
    task_id: str = Field(..., min_length=1, max_length=128)
    bot_id: str = Field(..., min_length=1, max_length=128)


class MarketAutoAssignRequest(BaseModel):
    task_id: str = Field(..., min_length=1, max_length=128)
    task_type: str = Field(
        default="general", max_length=32,
        description="research/writing/data/review/tool/general")
    required_skill: str = Field(default="", max_length=64)


def _market_members(context) -> list:
    """调用者可见员工 + 信誉/负载投影（市场成员面唯一组装处）。"""
    from ..common.rate_judgement import judge_rate
    from ..workbench.store import JARVIS_ID, get_workbench_store
    from .space_guard import agent_space_member_ok
    from .task_ledger import get_task_ledger

    principals = list(context.subtree) if context.subtree else [context.principal]
    # Space 成员门（backend-five20）：owner 子树命中不绕门——祖先非
    # 成员/被移出 owner 不见 space-bound 员工名与信誉/负载计数，
    # auto-assign 选人池同此单点过滤（claim 门不变）。
    bots = [b for b in get_workbench_store().list_bots(principals)
            if not b.get("hidden") and str(b.get("id")) != JARVIS_ID
            and agent_space_member_ok(context.principal, b.get("id"),
                                      is_root=context.is_root)]
    ledger = get_task_ledger()
    projection = ledger.reputation_projection(
        assignee_ids=[str(b["id"]) for b in bots])
    members = []
    for bot in bots:
        bot_id = str(bot["id"])
        counts = projection.get(bot_id) or {
            "completed": 0, "failed": 0, "review_pass": 0,
            "review_fail": 0, "current_load": 0,
            "successes": 0, "trials": 0}
        judgement = judge_rate(counts["successes"], counts["trials"], 0.5)
        space_id = str(bot.get("space_id") or "")
        if not space_id:
            from ..company_space import resolve_bot_space
            space_id = resolve_bot_space(bot_id) or ""
        members.append({
            "id": bot_id,
            "name": str(bot.get("name") or ""),
            "job": str(bot.get("job") or ""),
            "space_id": space_id,
            "order_index": int(bot.get("order_index") or 0),
            "current_load": int(counts["current_load"]),
            "reputation_posterior": judgement["posterior_mean"],
            "reputation": {**counts, "judgement": judgement},
        })
    return members


def _market_task_or_404(context, task_id: str) -> Dict[str, Any]:
    from .space_guard import entity_space_member_ok
    from .task_ledger import get_task_ledger

    task = get_task_ledger().get_task(task_id)
    if task is None or not entity_space_member_ok(
            context.principal, task.get("space_id"),
            is_root=context.is_root):
        raise HTTPException(status_code=404, detail={
            "code": "task_not_found", "message": f"任务不存在：{task_id}"})
    return task


def _claim(context, task_id: str, member: Dict[str, Any], *,
           via: str, detail: Optional[Dict[str, Any]] = None):
    from .space_guard import agent_space_member_ok
    from .task_ledger import LedgerError, get_task_ledger

    if not agent_space_member_ok(context.principal, member["id"],
                                 is_root=context.is_root):
        raise HTTPException(status_code=404, detail={
            "code": "task_not_found", "message": f"任务不存在：{task_id}"})
    try:
        task = get_task_ledger().claim_task(
            task_id, assignee_id=member["id"],
            assignee_name=member["name"],
            claimant_space_id=member["space_id"],
            actor=context.principal, via=via, detail=detail)
    except LedgerError as exc:
        raise HTTPException(status_code=exc.status_code,
                            detail=exc.detail()) from exc
    _enqueue_claim_wake(context, task, member, via=via)
    return task


def _enqueue_claim_wake(context, task, member, *, via: str) -> None:
    """Paperclip 唤醒队列（tier1-C）：认领成功落一条唤醒，重复
    唤醒合并；执行认领在 dispatch/retry 时原子取得，防多 Bot
    双跑。唤醒落盘失败不回滚已成立的认领（如实记日志）。"""
    try:
        from src.integrations.paperclip.task_dispatch import (
            dispatch_enabled, get_dispatch_store)
        if dispatch_enabled():
            get_dispatch_store().request_wake(
                task_id=str(task["task_id"]),
                space_id=str(task.get("space_id")
                             or member["space_id"] or ""),
                agent_id=member["id"], source="task_claimed",
                reason=via, actor=context.principal)
    except Exception:  # noqa: BLE001 - 认领已成立，唤醒失败留痕
        logger.exception("task wake enqueue failed %s", task.get("task_id"))


@router.get("/market", response_model=Dict[str, Any])
def get_market(space_id: str = "", limit: int = 50, context=Depends(require_account_principal)) -> Dict[str, Any]:
    """任务市场：待分配任务 + 可见员工信誉/负载（Space 收敛）。"""
    from .space_guard import viewer_visible_space_ids
    from .task_ledger import LedgerStatus, get_task_ledger

    if space_id:
        from .space_guard import entity_space_member_ok
        if not entity_space_member_ok(context.principal, space_id,
                                      is_root=context.is_root):
            raise HTTPException(status_code=404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该 Space"})
    result = get_task_ledger().list_tasks(
        status=LedgerStatus.PENDING_ASSIGNMENT.value,
        space_id=space_id or None,
        visible_space_ids=viewer_visible_space_ids(context),
        sort_by="priority",
        limit=max(1, min(200, limit)))
    members = _market_members(context)
    if space_id:
        members = [m for m in members
                   if m["space_id"] in ("", space_id)]
    return {"open_tasks": result["items"], "open_total": result["total"],
            "members": members}


@router.post("/market/claim", response_model=Dict[str, Any])
def claim_market_task(req: MarketClaimRequest, context=Depends(require_write_account_principal)) -> Dict[str, Any]:
    """员工认领一件待分配任务（原子，并发只有一个成功）。"""
    _market_task_or_404(context, req.task_id)
    member = next((m for m in _market_members(context)
                   if m["id"] == req.bot_id), None)
    if member is None:
        raise HTTPException(status_code=404, detail={
            "code": "task_not_found",
            "message": f"任务不存在：{req.task_id}"})
    task = _claim(context, req.task_id, member, via="claim")
    _push_refresh(context.principal)
    return {"task": task, "assignee": {"id": member["id"],
                                       "name": member["name"]}}


class MarketClaimNextRequest(BaseModel):
    bot_id: str = Field(..., min_length=1, max_length=128)


@router.post("/market/claim-next", response_model=Dict[str, Any])
def claim_next_market_task(req: MarketClaimNextRequest, context=Depends(require_write_account_principal)) -> Dict[str, Any]:
    """按调度序认领下一件：有效优先级（含 aging）最高、同档
    最早的待分配任务真认领给所选员工；无可认领如实 claimed=False。"""
    from .space_guard import agent_space_member_ok, viewer_visible_space_ids
    from .task_ledger import LedgerError, get_task_ledger

    member = next((m for m in _market_members(context)
                   if m["id"] == req.bot_id), None)
    if member is None or not agent_space_member_ok(
            context.principal, member["id"], is_root=context.is_root):
        raise HTTPException(status_code=404, detail={
            "code": "task_not_found", "message": "任务不存在"})
    # 可见 Space 收敛：认领者 Space 须在调用者可见集内（root 不限）；
    # 台账 claim_next 再按任务 Space 与认领者 Space 一致收敛。
    visible = viewer_visible_space_ids(context)
    if visible is not None and member["space_id"] and \
            member["space_id"] not in visible:
        raise HTTPException(status_code=404, detail={
            "code": "task_not_found", "message": "任务不存在"})
    try:
        task = get_task_ledger().claim_next_task(
            assignee_id=member["id"], assignee_name=member["name"],
            claimant_space_id=member["space_id"],
            actor=context.principal, via="claim_next")
    except LedgerError as exc:
        raise HTTPException(status_code=exc.status_code,
                            detail=exc.detail()) from exc
    if task is None:
        return {"claimed": False, "task": None,
                "assignee": {"id": member["id"], "name": member["name"]}}
    _enqueue_claim_wake(context, task, member, via="claim_next")
    _push_refresh(context.principal)
    return {"claimed": True, "task": task,
            "assignee": {"id": member["id"], "name": member["name"]}}


@router.post("/market/auto-assign", response_model=Dict[str, Any])
def auto_assign_market_task(req: MarketAutoAssignRequest, context=Depends(require_write_account_principal)) -> Dict[str, Any]:
    """自动派工：TeamOrchestrator.plan 按技能/岗位+信誉+负载选人，
    再经台账原子认领落负责人（选后被抢则 409，不静默改派）。"""
    from src.ai.orchestration import (
        ORCHESTRATION_TASK_TYPES, TeamOrchestrator, build_preassigned_graph)

    task = _market_task_or_404(context, req.task_id)
    task_type = req.task_type if req.task_type in ORCHESTRATION_TASK_TYPES \
        else "general"
    task_space = str(task.get("space_id") or "")
    members = [m for m in _market_members(context)
               if not task_space or m["space_id"] == task_space]
    if not members:
        raise HTTPException(status_code=409, detail={
            "code": "no_member_available",
            "message": "没有可派的员工（成员池为空或不在任务 Space）"})
    graph = build_preassigned_graph(req.task_id, str(task.get("title") or ""), [{
        "id": req.task_id,
        "description": str(task.get("title") or ""),
        "task_type": task_type,
        "bot_id": "",
        "metadata": {"required_skill": req.required_skill},
    }])
    orch = TeamOrchestrator(
        graph, members, lambda *a, **k: "",
        lead_id=context.principal, space_id=task_space,
        allow_substitute=False, synthesize=False)
    plan = orch.plan(req.task_id)
    chosen_id = (plan["tasks"][0]["bot_id"] if plan["tasks"] else None)
    if not chosen_id:
        raise HTTPException(status_code=409, detail={
            "code": "no_member_available", "message": "没有可派的员工"})
    member = next(m for m in members if m["id"] == chosen_id)
    reason = plan["tasks"][0].get("select_reason") or ""
    claimed = _claim(context, req.task_id, member, via="auto_assign",
                     detail={"select_reason": reason,
                             "task_type": task_type,
                             "required_skill": req.required_skill})
    _push_refresh(context.principal)
    return {"task": claimed,
            "assignee": {"id": member["id"], "name": member["name"]},
            "select_reason": reason}


# ── 小队任务拆分与推进（原 src/team/dispatcher，第七批迁入真路由）──
# 拆分规则是关键词启发式（不调模型、不编造「已理解」）；执行编排唯一
# 权威 = TeamOrchestrator（子任务预绑定 team:<kind> 执行者，派活登记
# 唯一面 delegation_registry，跨 Space/环/超深 fail-closed 拒绝且不跑
# handler）。files/reminder 是真 handler；research/code 没有可执行的
# 真实 handler，直接建审批待办问 Hughes，批了也只记 approved_waiting，
# 绝不假装已做完。src/team/dispatcher.py 已删除，不再有第二派活面。

SUBTASK_KINDS = ("research", "files", "reminder", "code")

_KIND_KEYWORDS = (
    ("research", ("查", "搜索", "资料", "联网", "找找", "了解")),
    ("files", ("文件", "整理", "归档", "找文件", "文件夹")),
    ("reminder", ("提醒", "到点", "定时", "记得", "别忘")),
    ("code", ("代码", "改代码", "修", "写程序", "加功能", "bug", "BUG")),
)

_KIND_LABELS = {
    "research": "查资料",
    "files": "整理文件",
    "reminder": "管提醒",
    "code": "写代码",
}

#: 批了之后等的能力接线说明（写进子任务 detail，界面直接展示）。
_WAITING_NOTES = {
    "research": "已批准，等联网搜索接线（6-4）后执行；现在不会假装已查完。",
    "code": "已批准，等自改代码二期（自动提议）后执行；现在不会假装已改完。",
}


def decompose(title: str):
    """把一句话任务拆成 ``[(kind, 子任务标题)]``（至少一个，不编造）。"""
    text = str(title or "").strip()
    found = []
    for kind, keywords in _KIND_KEYWORDS:
        if any(word in text for word in keywords):
            found.append((kind, f"{_KIND_LABELS[kind]}：{text[:60]}"))
    if not found:
        found.append(("research", f"先弄清任务范围：{text[:60]}"))
    return found


def create_team_task(store, title: str, created_by: str) -> Dict[str, Any]:
    """建单 + 拆子任务 + 记事件；不执行任何子任务（执行走 advance_task）。"""
    title = str(title or "").strip()
    if not title:
        raise ValueError("任务标题不能为空")
    task = store.create_task(title, created_by)
    task_id = str(task["task_id"])
    parts = decompose(title)
    for kind, subtask_title in parts:
        store.add_subtask(task_id, kind, subtask_title)
    store.add_event(task_id, "created", f"Jarvis 把任务拆成 {len(parts)} 个子任务")
    return store.get_task(task_id) or task


def _workspace_root():
    from pathlib import Path

    from src.common.data_paths import data_root

    root = data_root()
    if root is not None:
        return root / "workspace"
    return Path(__file__).resolve().parents[2] / "data" / "workspace"


def _run_files_subtask(store, task_id: str, subtask: Dict[str, Any], title: str) -> None:
    """整理文件 worker：只读列工作区文件，返回真实匹配结果。"""
    store.update_subtask(str(subtask["subtask_id"]), status="running", progress=30)
    root = _workspace_root()
    keywords = [word for word in ("文件", "整理", "归档") if word in title]
    matched = []
    total = 0
    if root.is_dir():
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            total += 1
            if total > 500:
                break
            if not keywords or any(word in path.name for word in keywords):
                matched.append(path.name)
                if len(matched) >= 20:
                    break
    store.update_subtask(
        str(subtask["subtask_id"]),
        status="done",
        progress=100,
        detail=f"工作区共 {total} 个文件，匹配 {len(matched)} 个：{', '.join(matched[:10]) or '无'}",
    )
    store.add_event(task_id, "subtask_done", f"整理文件完成：匹配 {len(matched)} 个文件")


def _run_reminder_subtask(store, task_id: str, subtask: Dict[str, Any],
                          title: str, principal: str) -> None:
    """管提醒 worker：调提醒服务真建提醒；建不出来转拍板。"""
    store.update_subtask(str(subtask["subtask_id"]), status="running", progress=30)
    try:
        from src.tasks.reminders import get_reminder_service

        record = get_reminder_service().create(principal, title)
        store.update_subtask(
            str(subtask["subtask_id"]),
            status="done",
            progress=100,
            detail=f"提醒已建：{record.get('title') or title}（{record.get('run_at') or ''}）",
        )
        store.add_event(task_id, "subtask_done", "提醒已创建")
    except Exception as exc:  # noqa: BLE001 - 建提醒失败不算任务失败，转拍板问人
        _ask_decision(
            store, task_id, subtask, principal,
            question=f"提醒没建起来（{type(exc).__name__}）：要不要换个说法再建？原文：{title[:80]}",
        )


def _ask_decision(store, task_id: str, subtask: Dict[str, Any],
                  principal: str, *, question: str) -> None:
    """需要拍板：建审批中心待办，子任务记 needs_decision（等 Hughes 点）。"""
    from .decision_approval import TEAM_DEF_ID, create_decision_approval

    created = create_decision_approval(
        title=f"小队子任务待拍板：{subtask['title'][:60]}",
        operation="team.decision",
        reason=question,
        submitted_by=principal,
        owner_account_id=principal,
        def_id=TEAM_DEF_ID,
    )
    store.update_subtask(
        str(subtask["subtask_id"]),
        status="needs_decision",
        progress=50,
        detail=question,
        approval_id=created["approval_id"],
        run_id=created["run_id"],
    )
    store.add_event(
        task_id, "needs_decision",
        f"子任务「{subtask['title'][:30]}」已送进审批中心等拍板",
    )


def advance_task(store, task_id: str, principal: str,
                 space_id: str = "",
                 child_space_id: Optional[str] = None) -> Dict[str, Any]:
    """推进一单：只跑 queued 的子任务，经 TeamOrchestrator 唯一权威执行。

    子任务按 kind 预绑定执行者 team:<kind>（成员停用转拍板、不登记；
    未知 kind 直接记失败、不登记）；其余子任务建预绑定图串行执行，
    每件先经 delegation_registry 登记，跨 Space/环/超深拒绝即该子任务
    记 failed 且 handler 不跑，其余子任务照常推进。
    """
    from src.ai.orchestration import TeamOrchestrator, build_preassigned_graph

    task = store.get_task(task_id)
    if task is None:
        raise ValueError(f"任务不存在：{task_id}")
    title = str(task.get("title") or "")
    specs = []
    subtask_by_id: Dict[str, Dict[str, Any]] = {}
    for subtask in task.get("subtasks") or []:
        if str(subtask.get("status")) != "queued":
            continue
        kind = str(subtask.get("kind"))
        if kind not in _KIND_LABELS:
            store.update_subtask(
                str(subtask["subtask_id"]), status="failed",
                detail=f"未知的子任务类型：{kind}")
            continue
        member = None
        try:
            member = store.get_member_by_kind(principal, kind)
        except AttributeError:  # pragma: no cover - 旧替身 store 没有成员表
            member = None
        if member is None:
            # 空白开局：派活时按需为该 kind 建一条成员记录（只建这一种）。
            try:
                member = store.ensure_member_for_kind(principal, kind)
            except AttributeError:  # pragma: no cover - 旧替身 store 没有成员表
                member = None
        if member is not None and not member.get("active"):
            _ask_decision(
                store, task_id, subtask, principal,
                question=(
                    f"子任务「{_KIND_LABELS[kind]}」对应的成员"
                    f"「{member.get('name') or kind}」已被停用：先在小队里启用它"
                    "（或换个成员），再决定要不要做这一步。"
                ),
            )
            continue
        subtask_id = str(subtask["subtask_id"])
        subtask_by_id[subtask_id] = subtask
        specs.append({
            "id": subtask_id,
            "description": str(subtask.get("title") or title),
            "task_type": "general",
            "bot_id": f"team:{kind}",
            "metadata": {"delegation_task_id": task_id, "kind": kind},
        })

    if specs:
        def _runner(bot_id: str, brief: str, *, idempotency_key: str) -> str:
            # idempotency_key = f"{goal_id}:{node_id}:{attempt}"，
            # goal_id 即本单 task_id，node_id 即 subtask_id。
            subtask_id = idempotency_key.rsplit(":", 1)[0][len(task_id) + 1:]
            subtask = subtask_by_id[subtask_id]
            kind = str(subtask.get("kind"))
            if kind == "files":
                _run_files_subtask(store, task_id, subtask, title)
            elif kind == "reminder":
                _run_reminder_subtask(store, task_id, subtask, title, principal)
            else:  # research / code：无真实 handler，进审批问人
                _ask_decision(
                    store, task_id, subtask, principal,
                    question=(
                        f"子任务「{_KIND_LABELS[kind]}」需要你拍板："
                        f"范围是「{title[:80]}」，确认无误我就动手；"
                        "现在还没有自动执行这一步的能力，批了我也不会假装已做完。"
                    ),
                )
            return kind

        graph = build_preassigned_graph(task_id, title, specs)
        members = [
            {"id": f"team:{kind}", "name": _KIND_LABELS[kind],
             "space_id": child_space_id or ""}
            for kind in sorted({str(s["metadata"]["kind"]) for s in specs})
        ]
        orch = TeamOrchestrator(
            graph, members, _runner,
            lead_id=principal, space_id=space_id or "",
            allow_substitute=False, synthesize=False,
        )
        result = orch.run(task_id, task_timeout_seconds=300.0, max_parallel=1)
        for item in result.get("items") or []:
            if item.get("status") == "failed":
                subtask = subtask_by_id.get(str(item.get("task_id")))
                if subtask is None:
                    continue
                error = str(item.get("error") or "子任务执行失败")
                store.update_subtask(
                    str(subtask["subtask_id"]), status="failed", detail=error)
                store.add_event(
                    task_id, "delegation_rejected",
                    f"子任务「{subtask['title'][:30]}」委派登记被拒绝：{error}")

    task = store.get_task(task_id) or task
    statuses = [str(item.get("status")) for item in task.get("subtasks") or []]
    if statuses and all(status == "done" for status in statuses):
        store.update_task_status(task_id, "done")
    elif any(status == "needs_decision" for status in statuses):
        store.update_task_status(task_id, "waiting_decision")
    elif any(status == "failed" for status in statuses):
        store.update_task_status(task_id, "partial")
    return store.get_task(task_id) or task


def sync_decisions(store, task_id: str) -> Dict[str, Any]:
    """把审批中心的结论同步回子任务：通过→approved_waiting，拒绝→failed。"""
    from .decision_approval import decision_status

    task = store.get_task(task_id)
    if task is None:
        raise ValueError(f"任务不存在：{task_id}")
    changed = False
    for subtask in task.get("subtasks") or []:
        if str(subtask.get("status")) != "needs_decision":
            continue
        approval_id = str(subtask.get("approval_id") or "")
        if not approval_id:
            continue
        approval = decision_status(approval_id)
        if approval is None:
            continue
        status = str(approval.get("status"))
        if status == "approved":
            kind = str(subtask.get("kind"))
            store.update_subtask(
                str(subtask["subtask_id"]),
                status="approved_waiting",
                progress=60,
                detail=_WAITING_NOTES.get(kind, "已批准，等对应能力接线后执行。"),
            )
            store.add_event(task_id, "decision_approved", f"子任务「{subtask['title'][:30]}」已批准")
            changed = True
        elif status == "rejected":
            store.update_subtask(
                str(subtask["subtask_id"]),
                status="failed",
                detail="Hughes 在审批中心拒绝了这个子任务。",
            )
            store.add_event(task_id, "decision_rejected", f"子任务「{subtask['title'][:30]}」被拒绝")
            changed = True
    if changed:
        task = store.get_task(task_id) or task
        statuses = [str(item.get("status")) for item in task.get("subtasks") or []]
        if any(status == "failed" for status in statuses):
            store.update_task_status(task_id, "partial")
        elif all(status in ("done", "approved_waiting") for status in statuses) and statuses:
            store.update_task_status(task_id, "waiting_capability")
    return store.get_task(task_id) or task


__all__ = ["router"]
