"""任务台账 HTTP 接口（``/v1/tasks*``）。

为什么放在 ``src/gateway/``（旧 ``src/api`` 任务 scaffold 已删）
==============================================================
旧 ``src/api`` 任务内存 scaffold 已删（backend-five11）。本模块是**真正挂在网关上的**
任务台账接口：由 ``ai_management.router.include_router`` 编进既有的 ``/v1``
路由，因此：

* 不新增 ``main.py`` 挂载点（避免和正在做组织架构数据层的线冲突）；
* 复用同一道人类操作员鉴权（主应用的 ``require_human_principal``）；
* 复用同一套 ``GoalViewer`` 可见范围：普通账号只能看见自己子树内的任务，
  别人的任务一律 404（与 ``/v1/goals`` 完全同口径，不泄露存在性）。

端点
====
* ``GET  /v1/tasks``                     按状态/负责人/目标/分桶查询 + 分页
* ``GET  /v1/tasks/{task_id}``           任务详情（含子步骤与执行记录）
* ``GET  /v1/tasks/{task_id}/steps``     子步骤
* ``GET  /v1/tasks/{task_id}/runs``      执行记录（最新在前）
* ``POST /v1/tasks/{task_id}/retry``     失败重试（委托现有 ``retry_task``）
* ``POST /v1/tasks/{task_id}/takeover``  人工接管（执行中 409）
* ``POST /v1/tasks/{task_id}/material-supplied`` 缺材料补齐解除受阻
* ``POST /v1/tasks/{task_id}/subtasks``  新建子任务
* ``PATCH /v1/tasks/{task_id}/subtasks/{step_key}``  改子任务（改名/改状态/改负责人）
* ``DELETE /v1/tasks/{task_id}/subtasks/{step_key}`` 删子任务
* ``PATCH /v1/tasks/{task_id}/priority``  改优先级（critical/high/medium/low）
* ``POST /v1/tasks/batch``               批量改状态 / 批量派活 / 批量删除 / 批量移桶 / 批量改优先级
* ``GET  /v1/tasks/ledger/status``       台账概览 + 落后自检（仅根账号）
* ``POST /v1/tasks/ledger/migrate``      幂等迁移（仅根账号）
* ``POST /v1/tasks/ledger/repair``       写穿透失败后的补偿（仅根账号）
* ``POST /v1/tasks/ledger/rollback``     回滚一次迁移（仅根账号）
"""

from __future__ import annotations

import logging
import os
import threading
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from src.common.coded_error import CodedError
from src.common.query_value import query_offset
from src.common.filter_value import enum_filter, normalize_filter_text
from src.common.task_value import (
    goal_http_parts,
    owners_list,
    task_id_text,
    task_mapping,
    task_text,
)

from .idempotency import idempotent_response
from .task_ledger import ALL_STATUSES, PRIORITIES, LedgerError, get_task_ledger

logger = logging.getLogger(__name__)


class RetryRequest(BaseModel):
    step_key: Optional[str] = Field(
        default=None,
        description="要重试的子步骤 key（内核 task id）；缺省取第一个失败步骤",
    )
    reason: Optional[str] = Field(default=None, max_length=500)


class WakeRequest(BaseModel):
    agent_id: str = Field(default="", max_length=128)
    source: str = Field(default="manual", max_length=64)
    reason: str = Field(default="", max_length=500)
    idempotency_key: Optional[str] = Field(default=None, max_length=256)
    force_fresh: bool = False


class DispatchClaimRequest(BaseModel):
    agent_id: str = Field(default="", max_length=128)
    wake_id: Optional[str] = Field(default=None, max_length=128)
    approval_state: str = Field(default="approved", max_length=32)


class ReviewVote(BaseModel):
    reviewer_id: str = Field(min_length=1, max_length=128)
    score: Optional[int] = Field(default=None, ge=1, le=10)
    passed: bool
    reason: str = Field(min_length=1, max_length=2000)


class ReviewRequest(BaseModel):
    # author_id 已弃用为判定输入：作者以账本 assignee 服务端真值
    # 为准（客户端自报可绕自审门）；字段保留仅兼容旧调用方。
    author_id: str = Field(default="", max_length=128)
    votes: List[ReviewVote] = Field(..., min_length=1, max_length=50)


class TakeoverRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


class MaterialSuppliedRequest(BaseModel):
    bot_id: str = Field(default="", max_length=128)


class CreateSubtaskRequest(BaseModel):
    name: str = Field(min_length=1, max_length=500, description="子任务名字")
    description: str = Field(default="", max_length=2000)
    status: str = Field(default="pending", max_length=64, description="七态之一，默认待执行")
    assignee_type: str = Field(default="none", max_length=32)
    assignee_id: str = Field(default="", max_length=128)
    assignee_name: str = Field(default="", max_length=128)


class UpdateSubtaskRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=500)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[str] = Field(default=None, max_length=64, description="七态之一")
    assignee_type: Optional[str] = Field(default=None, max_length=32)
    assignee_id: Optional[str] = Field(default=None, max_length=128)
    assignee_name: Optional[str] = Field(default=None, max_length=128)


class BatchTasksRequest(BaseModel):
    task_ids: List[str] = Field(..., min_length=1, max_length=200, description="要批量操作的任务 id")
    action: str = Field(..., description="set_status（批量改状态）/ assign（批量派活）/ delete（批量删除）/ set_deferred（批量移桶）/ set_priority（批量改优先级）")
    status: Optional[str] = Field(default=None, max_length=64, description="set_status 用：七态之一")
    assignee_type: Optional[str] = Field(default=None, max_length=32, description="assign 用：human/employee/agent")
    assignee_id: Optional[str] = Field(default=None, max_length=128)
    assignee_name: Optional[str] = Field(default=None, max_length=128)
    deferred: Optional[bool] = Field(default=None, description="set_deferred 用：true=移到以后再说，false=移回进行中")
    priority: Optional[str] = Field(default=None, max_length=32, description="set_priority 用：critical/high/medium/low（别名 urgent/normal）")


#: 台账七态 -> task.lifecycle event（吉祥物适配层映射见
#: avatar_state_adapters.TASK_LIFECYCLE_EVENT_MAP）。
_LEDGER_STATUS_EVENT = {
    "pending_assignment": "queued",
    "pending": "queued",
    "running": "started",
    "reviewing": "waiting_human",
    "completed": "completed",
    "failed": "failed",
    "cancelled": "cancelled",
}


def _emit_task_lifecycle(task_id: str, status: str, *, title: str = "",
                         assignee: dict[str, Any] | None = None,
                         event: str = "") -> None:
    """任务台账真实变化 -> emit_task_event（吉祥物生产者）。

    归属只认 assignee_type=employee/agent 且 assignee_id 为已存在
    员工（旧台账名字 id/人类负责人不归属，适配层丢弃计数）。
    """
    try:
        from src.avatar_state_adapters import resolve_known_bot_id

        judged_id = task_id_text(task_id)
        if not judged_id:
            return
        bot_id = ""
        judged_assignee = task_mapping(assignee)
        if judged_assignee.get("type") in ("employee", "agent"):
            bot_id = resolve_known_bot_id(
                task_id_text(judged_assignee.get("id")))
        from .a2b import emit_task_event

        judged_status = task_text(status, 64)
        emit_task_event(
            judged_id,
            task_text(event, 64) or _LEDGER_STATUS_EVENT.get(
                judged_status.lower(), "started"),
            status=judged_status, title=task_text(title),
            bot_id=bot_id)
    except Exception:  # noqa: BLE001 - 状态面故障不拖垮任务操作
        logger.warning("task lifecycle emit failed", exc_info=True)


def _task_space_member_ok(viewer: Any, task: Dict[str, Any]) -> bool:
    """任务 Space 成员门（backend-five10）：任务 space_id 非空时，
    非 root 调用者须本人是该 Space 成员——owner 命中/自报省略
    都不绕门（审批五六同口径）；root/内部调用不限域。判定故障
    fail-closed。"""
    from .ai_management import _as_viewer
    from .space_guard import entity_space_member_ok

    real = _as_viewer(viewer)
    if real is None:
        return True
    return entity_space_member_ok(
        real.principal, task.get("space_id"), is_root=real.is_root)


def _visible_task_or_none(ledger, viewer: Any, task_id: str) -> Optional[Dict[str, Any]]:
    """可见性收敛的单条取任务：不可见与不存在都返回 None（不抛 404，批量汇总用）。"""
    task = ledger.get_task(task_id)
    if task is None:
        return None
    from .ai_management import _as_viewer

    real = _as_viewer(viewer)
    if real is not None and not real.sees(task):
        return None
    if not _task_space_member_ok(viewer, task):
        return None
    return task


class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500, description="任务标题")
    description: str = Field(default="", max_length=4000)
    space_id: Optional[str] = Field(default=None, max_length=128)
    assignee_type: str = Field(default="none", max_length=32)
    assignee_id: str = Field(default="", max_length=128)
    assignee_name: str = Field(default="", max_length=128)
    priority: Optional[str] = Field(default=None, max_length=32)


class MigrateRequest(BaseModel):
    force: bool = Field(default=False, description="源指纹未变也重跑一次")


class TaskMigrationRollbackRequest(BaseModel):
    migration_id: str = Field(min_length=1, max_length=256)


def _no_viewer() -> None:  # pragma: no cover - 仅在没有鉴权依赖时兜底
    return None


_http_from_ledger = CodedError.http_exception


def _http_from_goal(exc: BaseException) -> HTTPException:
    status_code, code, detail = goal_http_parts(exc)
    return HTTPException(status_code=status_code, detail={"code": code, "message": detail})


def _settle_retry_claim(task: Dict[str, Any], run_id: str,
                        outcome: str, error: str) -> None:
    """结算 tasks-retry 的 dispatch claim（成功/失败/异常全覆盖）。

    claim 不结算会永久 live：挡下一次重试、只能等 watchdog 过期
    回收。结算失败只记日志，不掩盖重试本身的结果。
    """
    judged_run = task_id_text(run_id)
    if not judged_run:
        return
    judged_task = task_mapping(task)
    try:
        from src.integrations.paperclip.task_dispatch import (
            get_dispatch_store)

        get_dispatch_store().settle(
            run_id=judged_run,
            space_id=task_id_text(judged_task.get("space_id")),
            outcome=task_text(outcome, 64), error=task_text(error, 2000))
    except Exception:  # noqa: BLE001 - 结算失败不掩盖原结果
        logger.exception(
            "dispatch settle failed %s",
            task_id_text(judged_task.get("task_id")))


def _heartbeat_interval_seconds() -> float:
    """续租间隔：远小于 900s 租约；env 可调（测试注入小间隔）。"""
    from src.common.lease_value import heartbeat_interval_seconds
    try:
        value = float(os.environ.get(
            "JARVIS_DISPATCH_HEARTBEAT_SECONDS", "300"))
    except (TypeError, ValueError):
        return 300.0
    return heartbeat_interval_seconds(value)


class _DispatchLeaseRenewer:
    """retry 同步执行期间后台续租 dispatch claim（Paperclip A）。

    无心跳时 >15 分钟的同步重试会被 watchdog 误回收、双跑。
    续租失败（已结算/非本 Space/不存在）停续租记日志，不杀执行；
    settle/返回路径 stop()。entry 仍 running 返回后停续租，租约
    自然过期由 watchdog 回收（保持既有语义，不永久续命）。
    """

    def __init__(self, run_id: str, space_id: str,
                 interval: Optional[float] = None) -> None:
        from src.common.lease_value import (
            heartbeat_interval_seconds, id_or_none)
        self._run_id = id_or_none(run_id) or ""
        self._space_id = id_or_none(space_id) or ""
        self._interval = (heartbeat_interval_seconds(interval)
                          if interval is not None
                          else _heartbeat_interval_seconds())
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> "_DispatchLeaseRenewer":
        if not self._run_id:
            return self
        if self._thread is not None and self._thread.is_alive():
            return self
        # stop() 置位的事件必须清掉，否则重起的续租线程立刻退出
        # （假运行，close-reopen2）。
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name="dispatch-lease-renewer",
            daemon=True)
        self._thread.start()
        return self

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            try:
                from src.integrations.paperclip.task_dispatch import (
                    get_dispatch_store)

                get_dispatch_store().heartbeat(
                    run_id=self._run_id, space_id=self._space_id)
            except Exception:  # noqa: BLE001 - 停续租不杀执行
                logger.warning(
                    "dispatch heartbeat stopped run=%s", self._run_id,
                    exc_info=True)
                return

    def stop(self) -> None:
        self._stop.set()
        thread, self._thread = self._thread, None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)


def _owners_for(viewer: Any) -> Optional[List[str]]:
    """把请求视角翻译成 SQL 可见 owner 集合（与 ``GoalViewer.sees`` 同口径）。"""
    from .ai_management import _as_viewer, default_account_id

    real = _as_viewer(viewer)
    if real is None:
        return None  # 内部调用/测试：不做成员收敛（与 goals 旧行为一致）
    extra = default_account_id() if real.standalone else None
    return owners_list(real.principal, real.subtree, extra)


def _scope_label(viewer: Any) -> str:
    from .ai_management import _visible_scope

    return _visible_scope(viewer)


def _require_visible(ledger, viewer: Any, task_id: str) -> Dict[str, Any]:
    judged_id = task_id_text(task_id)
    task = ledger.get_task(judged_id) if judged_id else None
    if not isinstance(task, dict):
        task = None
    real_owner_ok = task is not None
    if real_owner_ok:
        from .ai_management import _as_viewer

        real = _as_viewer(viewer)
        if real is not None and not real.sees(task):
            real_owner_ok = False
    if not real_owner_ok:
        # 不可见与不存在同一响应：不泄露 id 是否存在。
        raise HTTPException(
            status_code=404,
            detail={"code": "task_not_found", "message": f"任务不存在：{task_id_text(task_id)}"},
        )
    return task


def _require_visible_space(ledger, viewer: Any, task_id: str, space_id) -> Dict[str, Any]:
    """fullaudit-F3：可见性 + Space 上下文双门；跨 Space 与不存在同形 404。"""
    task = _require_visible(ledger, viewer, task_id)
    if not _task_space_member_ok(viewer, task):
        raise HTTPException(
            status_code=404,
            detail={"code": "task_not_found", "message": f"任务不存在：{task_id_text(task_id)}"},
        )
    if space_id and task.get("space_id") != space_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "task_not_found", "message": f"任务不存在：{task_id_text(task_id)}"},
        )
    return task


def _require_root(viewer: Any) -> None:
    from .ai_management import _as_viewer

    real = _as_viewer(viewer)
    if real is not None and not real.is_root:
        raise HTTPException(
            status_code=403,
            detail={"code": "root_required", "message": "台账运维操作仅限主账号"},
        )


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    """构造台账路由。

    ``viewer_dependency`` 由 ``ai_management`` 注入（同一个 ``_goal_viewer``），
    测试可注入自己的 viewer；不传则不做可见性收敛。
    """
    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/tasks", tags=["task-ledger"])

    def _ledger():
        return get_task_ledger()

    # ── 运维/自检（静态路径，先于 /{task_id} 注册）────────────

    @router.get("/ledger/status")
    def ledger_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """台账概览 + 落后自检：缺多少条、偏差多少条、写穿透失败几次。"""
        _require_root(viewer)
        from .ai_management import AIStateManager

        try:
            return AIStateManager().task_ledger_status()
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc

    @router.post("/ledger/migrate")
    def ledger_migrate(
        req: Optional[MigrateRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """幂等迁移（同一源指纹只导入一次；force=True 重跑补新目标）。"""
        _require_root(viewer)
        from .ai_management import AIStateManager

        body = req or MigrateRequest()
        try:
            return AIStateManager().task_ledger_migrate(force=bool(body.force))
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc

    @router.post("/ledger/repair")
    def ledger_repair(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """写穿透失败后的补偿：按热文件重放投影（幂等）。"""
        _require_root(viewer)
        from .ai_management import AIStateManager

        try:
            return AIStateManager().task_ledger_repair()
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc

    @router.post("/ledger/rollback")
    def ledger_rollback(
        req: TaskMigrationRollbackRequest,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """回滚一次迁移：删掉该次导入的台账行，源文件不受影响。"""
        _require_root(viewer)
        try:
            return _ledger().rollback_migration(req.migration_id)
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc

    # ── 创建（任务合一统一入口，2026-12-21）─────────────────

    @router.post("", status_code=201)
    def create_task(
        req: CreateTaskRequest,
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(
            None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """统一台账创建：空间/团队/定时视图之外的人工派任务入口。
        owner 取服务端 viewer 真值；带 space_id 须本人是该 Space
        成员（root 不限），跨 Space 中性 404。"""
        from .ai_management import _as_viewer, default_account_id

        real = _as_viewer(viewer)
        owner = real.principal if real is not None else default_account_id()
        if req.space_id and real is not None:
            from ..company_space import get_company_space_store

            _store = get_company_space_store()
            _visible = _store.get_space(req.space_id, [real.principal])
            if not _visible and not (
                    real.is_root and _store.get_space(req.space_id)):
                raise HTTPException(
                    404, detail={"code": "company_or_space_not_found",
                                 "message": "找不到该 Space"})

        def _do():
            try:
                task = _ledger().create_task(
                    title=req.title, description=req.description,
                    owner_account_id=owner, space_id=req.space_id,
                    assignee_type=req.assignee_type,
                    assignee_id=req.assignee_id,
                    assignee_name=req.assignee_name,
                    priority=req.priority, source="manual")
            except LedgerError as exc:
                raise _http_from_ledger(exc) from exc
            _emit_task_lifecycle(
                str(task["task_id"]), str(task["status"]),
                title=str(task.get("title") or ""),
                assignee=task.get("assignee"))
            return {"task": task}

        return idempotent_response(
            owner, idempotency_key, "POST", "/v1/tasks",
            req.model_dump(), 201, _do)

    # ── 查询 ────────────────────────────────────────────────

    @router.get("")
    def list_tasks(
        status: Optional[str] = Query(default=None),
        assignee_type: Optional[str] = Query(default=None),
        assignee_id: Optional[str] = Query(default=None),
        assignee_name: Optional[str] = Query(default=None),
        goal_id: Optional[str] = Query(default=None),
        deferred: Optional[bool] = Query(default=None, description="true=只看以后再说，false=只看进行中"),
        priority: Optional[str] = Query(default=None, max_length=32, description="按优先级过滤 critical/high/medium/low"),
        limit: int = Query(default=20, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        sort_by: str = Query(default="created_at"),
        sort_order: str = Query(default="desc"),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        try:
            status = enum_filter(status, ALL_STATUSES)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "invalid_status",
                    "message": f"未知状态：{status}；可选 {', '.join(ALL_STATUSES)}",
                },
            )
        priority = normalize_filter_text(priority)
        # realfix2-B：space_id 真列过滤（tasks.space_id）；存量 NULL 行
        # 先按员工绑定回填一次（幂等），无主行留 NULL 不进任何 Space。
        if space_id:
            from ..company_space import get_company_space_store
            # space-tighten: Space 可见性非 root 只认本人
            # membership/owner; 任务 owner 可见范围仍走 _owners_for。
            from .ai_management import _as_viewer as _av
            _real = _av(viewer)
            owners = (_owners_for(viewer) if _real is None
                      or _real.is_root else [_real.principal])
            store = get_company_space_store()
            if owners is not None and not store.get_space(space_id, owners):
                raise HTTPException(404, detail={"code": "company_or_space_not_found", "message": "找不到该 Space"})
            _ledger().backfill_space_ids()
        from .ai_management import _as_viewer as _av2
        from .space_guard import viewer_visible_space_ids
        _visible_spaces = viewer_visible_space_ids(_av2(viewer))
        try:
            result = _ledger().list_tasks(
                status=status,
                assignee_type=assignee_type,
                assignee_id=assignee_id,
                assignee_name=assignee_name,
                goal_id=goal_id,
                owners=_owners_for(viewer),
                deferred=deferred,
                priority=priority,
                limit=limit,
                offset=query_offset(offset),
                space_id=space_id,
                visible_space_ids=_visible_spaces,
                sort_by=sort_by,
                sort_order=sort_order,
            )
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc
        if space_id:
            result["space_id"] = space_id
        result["visible_scope"] = _scope_label(viewer)
        return result

    @router.get("/{task_id}")
    def get_task(
        task_id: str,
        run_limit: int = Query(default=50, ge=1, le=200),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        ledger = _ledger()
        _task = _require_visible_space(ledger, viewer, task_id, space_id)
        if space_id and _task.get("space_id") != space_id:
            # 跨 Space 单查与不存在同形 404（既有口径，不泄露存在性）。
            raise HTTPException(
                status_code=404,
                detail={"code": "task_not_found", "message": f"任务不存在：{task_id_text(task_id)}"},
            )
        detail = ledger.task_detail(task_id, run_limit=run_limit)
        if detail is None:  # pragma: no cover - 竞态下被删
            raise HTTPException(
                status_code=404,
                detail={"code": "task_not_found", "message": f"任务不存在：{task_id_text(task_id)}"},
            )
        return detail

    @router.get("/{task_id}/steps")
    def list_steps(
        task_id: str,
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        steps = ledger.list_steps(task_id)
        return {"task_id": task_id, "count": len(steps), "steps": steps}

    @router.get("/{task_id}/runs")
    def list_runs(
        task_id: str,
        limit: int = Query(default=50, ge=1, le=200),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        runs = ledger.list_runs(task_id, limit=limit)
        return {"task_id": task_id, "count": len(runs), "runs": runs}

    # ── 动作 ────────────────────────────────────────────────

    @router.post("/{task_id}/retry")
    def retry_task_endpoint(
        task_id: str,
        req: Optional[RetryRequest] = Body(default=None),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """失败重试：委托 ``AIStateManager.retry_task``，不另造执行路径。"""
        from .ai_management import AIStateManager, GoalWorkError, _as_viewer

        body = req or RetryRequest()
        ledger = _ledger()
        task = _require_visible_space(ledger, viewer, task_id, space_id)
        real = _as_viewer(viewer)
        from src.common.dispatch_value import dispatch_task_facts
        task_facts = dispatch_task_facts(task)
        if task_facts["human_hold"]:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "human_takeover_active",
                    "message": "任务已被人工接管，自动重试不可用",
                },
            )
        steps = ledger.list_steps(task_id)
        step = None
        if body.step_key:
            step = next(
                (item for item in steps if item["step_key"] == body.step_key), None
            )
            if step is None:
                raise HTTPException(
                    status_code=404,
                    detail={
                        "code": "step_not_found",
                        "message": f"任务 {task_id} 下不存在子步骤 {body.step_key}",
                    },
                )
            if step.get("status") != "failed":
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "step_not_retryable",
                        "message": f"子步骤当前状态为 {step.get('status')}，只有失败步骤可重试",
                    },
                )
        else:
            step = next(
                (item for item in steps if item.get("status") == "failed"), None
            )
            if step is None:
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "no_retryable_step",
                        "message": (
                            "该任务没有失败的子步骤；若失败发生在拆解阶段，"
                            "请重新提交目标或使用 replan"
                        ),
                    },
                )
        principal = real.principal if real is not None else ""
        # Paperclip 防重复派发（tier1-C）：并发双 retry 都见 failed 步时，
        # 唤醒幂等键 + 执行认领只放行一个，另一个 409 不双跑。开关关
        # 时透传旧行为（回滚）。认领失败/执行抛错结算释放，下一次
        # 真重试（attempt 已变）可再派。
        dispatch_run_id = ""
        from src.integrations.paperclip.task_dispatch import (
            dispatch_enabled, get_dispatch_store)
        if dispatch_enabled():
            from src.common.dispatch_value import (
                dispatch_claim_result, dispatch_wake_id)
            store = get_dispatch_store()
            task_space = task_facts["space_id"]
            # 幂等键世代 = 已结算 claim 数：同世代并发同键 coalesce
            # 不双跑；上次结算后下一次是新世代新键。旧键只认台账
            # step attempt_count（goal retry 不递增它），第二次重试
            # 命中已终态 wake 永久 409。
            generation = store.settled_claim_count(
                task_id=task_id, space_id=task_space)
            wake = store.request_wake(
                task_id=task_id, space_id=task_space,
                agent_id=task_facts["agent_id"],
                source="task_retry", reason=body.reason or "",
                idempotency_key=(
                    f"task-retry:{task_id}:{step['step_key']}:"
                    f"{int(step.get('attempt_count') or 0)}:{generation}"),
                actor=principal)
            claimed = dispatch_claim_result(store.claim_dispatch(
                task_id=task_id, space_id=task_space,
                agent_id=task_facts["agent_id"],
                wake_id=dispatch_wake_id(wake),
                approval_state=("human_hold" if task_facts["human_hold"]
                                else "approved")))
            if not claimed["claimed"]:
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "task_retry_already_dispatched",
                        "message": "这件任务的重试已在执行中，不能重复派发",
                        "reason": claimed["reason"],
                    },
                )
            dispatch_run_id = claimed["run_id"]
        renewer = _DispatchLeaseRenewer(
            dispatch_run_id, task_facts["space_id"]).start()
        try:
            ledger.record_retry_request(
                task_id, step_key=step["step_key"],
                principal=principal, reason=body.reason or "",
            )
            entry = AIStateManager().retry_task(
                goal_id=str(task["goal_id"]),
                task_id=str(step["step_key"]),
                principal=principal,
                viewer=real,
                dispatch_claimed=bool(dispatch_run_id),
            )
        except (LedgerError, GoalWorkError) as exc:
            renewer.stop()
            _settle_retry_claim(task, dispatch_run_id, "failed",
                                "retry dispatch failed")
            if isinstance(exc, LedgerError):
                raise _http_from_ledger(exc) from exc
            raise _http_from_goal(exc) from exc
        except Exception:
            renewer.stop()
            _settle_retry_claim(task, dispatch_run_id, "failed",
                                "retry dispatch failed")
            raise
        # 终态路径同样结算 claim：此前只在异常路径 settle，终态
        # claim 永久 live 挡下一次重试、靠 watchdog 过期回收。
        # 仍 running 时 claim 保持 live，防并发双提交双跑。
        renewer.stop()
        if entry.get("state") in (
                "completed", "failed", "cancelled", "interrupted"):
            _settle_retry_claim(
                task, dispatch_run_id,
                "completed" if entry.get("state") == "completed"
                else "failed",
                "" if entry.get("state") == "completed"
                else str(entry.get("error") or "retry failed"))
        _emit_task_lifecycle(
            task_id, "running", title=str(task.get("title") or ""),
            assignee=step.get("assignee") or task.get("assignee"),
            event="started")
        return {
            "task_id": task_id,
            "step_key": step["step_key"],
            "goal_state": entry.get("state"),
            "task": ledger.get_task(task_id),
        }

    # ── Paperclip 唤醒/派发防重复（tier1-C）──────────────────

    @router.post("/{task_id}/wake")
    def wake_task_endpoint(
        task_id: str,
        req: WakeRequest = Body(...),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """请求唤醒一件任务：重复唤醒合并，不产生第二次执行。"""
        from src.integrations.paperclip.task_dispatch import (
            DispatchError, get_dispatch_store)

        from src.common.dispatch_value import dispatch_task_facts
        ledger = _ledger()
        task = _require_visible_space(ledger, viewer, task_id, space_id)
        try:
            wake = get_dispatch_store().request_wake(
                task_id=task_id,
                space_id=dispatch_task_facts(task)["space_id"],
                agent_id=req.agent_id, source=req.source,
                reason=req.reason, idempotency_key=req.idempotency_key,
                force_fresh=req.force_fresh)
        except DispatchError as exc:
            raise HTTPException(status_code=exc.status_code,
                                detail=exc.detail()) from exc
        return {"wake": wake}

    @router.post("/{task_id}/dispatch")
    def dispatch_task_endpoint(
        task_id: str,
        req: DispatchClaimRequest = Body(...),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """原子认领执行权：一件任务同时只有一个活运行。

        前任仍在跑/审批未批/人工保持/准入关闭时 claimed=False
        并给稳定 reason，唤醒留队不丢、不双跑。
        """
        from src.integrations.paperclip.task_dispatch import (
            DispatchError, get_dispatch_store)

        from src.common.dispatch_value import dispatch_task_facts
        ledger = _ledger()
        task = _require_visible_space(ledger, viewer, task_id, space_id)
        facts = dispatch_task_facts(task)
        approval = ("human_hold" if facts["human_hold"]
                    else req.approval_state)
        try:
            result = get_dispatch_store().claim_dispatch(
                task_id=task_id,
                space_id=facts["space_id"],
                agent_id=req.agent_id, wake_id=req.wake_id,
                approval_state=approval)
        except DispatchError as exc:
            raise HTTPException(status_code=exc.status_code,
                                detail=exc.detail()) from exc
        return result

    @router.get("/{task_id}/dispatch")
    def dispatch_status_endpoint(
        task_id: str,
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """活执行认领 + 活动唤醒（本 Space 内）。"""
        from src.integrations.paperclip.task_dispatch import (
            get_dispatch_store)

        from src.common.dispatch_value import dispatch_task_facts
        ledger = _ledger()
        task = _require_visible_space(ledger, viewer, task_id, space_id)
        return get_dispatch_store().status(
            task_id=task_id,
            space_id=dispatch_task_facts(task)["space_id"])

    @router.post("/{task_id}/review")
    def review_task_endpoint(
        task_id: str,
        req: ReviewRequest = Body(...),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """Peer-review verdict (V4): TS review core judges, ledger applies.

        Judgement lives only in sidecar/src/review-debate.ts
        (Agno judge aggregation + CrewAI guardrail contract form);
        sidecar unavailable fails closed 503 and the task stays
        reviewing -- never a fabricated pass. Review is a quality
        gate, not approval: sensitive actions still always-ask.
        """
        from src.dual_engine.computer import SidecarUnavailableError
        from src.dual_engine.review_debate import (
            ReviewDebateContractError,
            default_client,
        )

        ledger = _ledger()
        task = _require_visible_space(ledger, viewer, task_id, space_id)
        task_space = str(task.get("space_id") or "")
        if not task_space:
            raise HTTPException(
                status_code=409,
                detail={"code": "task_space_missing",
                        "message": "任务未绑定 Space，不能审查"},
            )
        # 独立性强制门在账本（唯一实现）：判定前预检自审/跨
        # Space 审查者/非 reviewing，拒绝零副作用、不烧判定核；
        # author 取账本 assignee 真值，绝不信客户端自报。
        reviewers = [vote.reviewer_id for vote in req.votes]
        try:
            ledger.assert_review_independence(
                task_id, space_id=task_space, reviewers=reviewers)
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc
        author_id = str((task.get("assignee") or {}).get("id") or "")
        try:
            outcome = default_client().call(
                "judge_stats", task_space,
                {
                    "author_id": author_id,
                    "votes": [vote.model_dump() for vote in req.votes],
                },
            )
        except SidecarUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"code": "review_core_unavailable",
                        "message": f"审查判定核不可用，任务保持待审核：{exc}"},
            ) from exc
        except ReviewDebateContractError as exc:
            raise HTTPException(
                status_code=400,
                detail={"code": "review_refused", "message": str(exc)},
            ) from exc
        try:
            updated = ledger.record_review_verdict(
                task_id, space_id=task_space,
                verdict=str(outcome.get("verdict") or ""),
                reviewers=[str(r) for r in outcome.get("reviewers", [])],
                detail={
                    "pass_rate": outcome.get("pass_rate"),
                    "avg_score": outcome.get("avg_score"),
                    "std_dev_score": outcome.get("std_dev_score"),
                    "count": outcome.get("count"),
                },
            )
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc
        _emit_task_lifecycle(
            task_id, str(updated.get("status") or ""),
            title=str(task.get("title") or ""),
            assignee=task.get("assignee"),
            event="review_verdict")
        response: Dict[str, Any] = {
            "task_id": task_id, "review": outcome, "task": updated,
            "review_approval": updated.get("review_approval")}
        if str(outcome.get("verdict") or "") == "escalate":
            # escalate/human_hold 汇入 workflow_approvals 既有审批面
            # （单一审批权威）；建卡失败如实回错误字段，任务保持
            # reviewing+human_hold，不造假已汇入。
            from .ai_management import _as_viewer, default_account_id
            from .review_orchestration import escalate_to_approval

            real = _as_viewer(viewer)
            owner = str(task.get("owner_account_id") or "") or (
                real.principal if real is not None
                else default_account_id())
            try:
                card = escalate_to_approval(
                    task_id, ledger=ledger, owner_account_id=owner,
                    submitted_by=real.principal if real is not None else "",
                    detail={"reviewers": outcome.get("reviewers", [])})
                response["approval"] = {
                    "approval_id": card.get("approval_id"),
                    "kind": card.get("kind"), "status": card.get("status")}
            except Exception as exc:  # noqa: BLE001 - 如实回错不造假
                logger.warning("review escalate approval failed",
                               exc_info=True)
                response["approval_error"] = f"{type(exc).__name__}: {exc}"
        return response

    @router.post("/{task_id}/review/assign")
    def assign_reviewer_endpoint(
        task_id: str,
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """自动选同 Space 非作者审查 Bot 派活（进 reviewing 时的编排）。

        无可用审查者如实 assigned=False 停 reviewing，不造假通过；
        跨 Space 中性 404（可见性+Space 双门在前）。
        """
        from .review_orchestration import assign_reviewer

        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        try:
            result = assign_reviewer(task_id, ledger=ledger)
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc
        return {"task_id": task_id, "review_assignment": result,
                "task": ledger.get_task(task_id)}

    @router.post("/{task_id}/takeover")
    def takeover_task(
        task_id: str,
        req: Optional[TakeoverRequest] = Body(default=None),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """人工接管：转给人类操作员，状态落"待执行"，不伪造执行。"""
        from .ai_management import _as_viewer

        body = req or TakeoverRequest()
        real = _as_viewer(viewer)
        if real is None:
            raise HTTPException(
                status_code=401,
                detail={"code": "principal_required", "message": "人工接管需要操作员身份"},
            )
        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        try:
            task = ledger.takeover(
                task_id, principal=real.principal, reason=body.reason or ""
            )
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc
        return {"task": task}

    @router.patch("/{task_id}/priority")
    def set_task_priority(
        task_id: str,
        req: Dict[str, Any] = Body(...),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """改任务优先级：重要先做的调度输入。

        Space 门沿既有口径：可见性 + Space 成员双门，跨 Space
        与不存在同形 404；非法档位 400 不落盘。
        """
        from .ai_management import _as_viewer

        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        real = _as_viewer(viewer)
        try:
            task = ledger.set_priority(
                task_id, priority=req.get("priority"),
                actor=real.principal if real is not None else "")
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc
        return {"task": task}

    @router.post("/{task_id}/material-supplied")
    def material_supplied_task(
        task_id: str,
        req: Optional[MaterialSuppliedRequest] = Body(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """缺材料补齐：解除 waiting_material 受阻（正式任务面）。

        自旧 ``/v1/a2b/tasks/{id}/material-supplied`` 迁移
        （2026-12-20 api196 剩余 7）：受阻记录以 task_id 为键、
        未必在台账内，故不做台账可见性门；仍须操作员身份，
        解除逻辑唯一走 ``a2b.resolve_missing_material`` 单权威，
        无在等记录如实回 not_waiting 不冒充。
        """
        from .ai_management import _as_viewer
        from .a2b import resolve_missing_material

        body = req or MaterialSuppliedRequest()
        real = _as_viewer(viewer)
        if real is None:
            raise HTTPException(
                status_code=401,
                detail={"code": "principal_required",
                        "message": "补材料需要操作员身份"},
            )
        return resolve_missing_material(
            task_id, owner=real.principal, bot_id=body.bot_id)

    # ── 手动子任务 ────────────────────────────────────────────

    @router.post("/{task_id}/subtasks", status_code=201)
    def create_subtask_endpoint(
        task_id: str,
        req: CreateSubtaskRequest,
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """手动给任务拆一个子任务（挂父任务下、带七态；与 goal 投影步骤同一张表）。
        Idempotency-Key 同键同体只拆一条。"""
        from .ai_management import _as_viewer

        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        real = _as_viewer(viewer)

        def _do():
            try:
                step = ledger.create_subtask(
                    task_id,
                    name=req.name,
                    description=req.description,
                    status=req.status,
                    assignee_type=req.assignee_type,
                    assignee_id=req.assignee_id,
                    assignee_name=req.assignee_name,
                    actor=real.principal if real is not None else "",
                )
            except LedgerError as exc:
                raise _http_from_ledger(exc) from exc
            _emit_task_lifecycle(
                task_id, str(step.get("status") or ""),
                title=str(step.get("name") or ""),
                assignee=step.get("assignee"))
            return {"task_id": task_id, "step": step}
        return idempotent_response(
            real.principal if real is not None else "",
            idempotency_key, "POST", f"/v1/tasks/{task_id}/subtasks",
            {"body": req.model_dump(), "space_id": space_id}, 201, _do)

    @router.patch("/{task_id}/subtasks/{step_key}")
    def update_subtask_endpoint(
        task_id: str,
        step_key: str,
        req: UpdateSubtaskRequest,
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """改一个子任务：改名 / 改状态 / 改负责人。"""
        from .ai_management import _as_viewer

        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        real = _as_viewer(viewer)
        try:
            step = ledger.update_subtask(
                task_id,
                step_key,
                name=req.name,
                description=req.description,
                status=req.status,
                assignee_type=req.assignee_type,
                assignee_id=req.assignee_id,
                assignee_name=req.assignee_name,
                actor=real.principal if real is not None else "",
            )
        except LedgerError as exc:
            raise _http_from_ledger(exc) from exc
        if req.status is not None or req.assignee_id is not None:
            _emit_task_lifecycle(
                task_id, str(step.get("status") or ""),
                title=str(step.get("name") or ""),
                assignee=step.get("assignee"),
                event="" if req.status is not None else "queued")
        return {"task_id": task_id, "step": step}

    @router.delete("/{task_id}/subtasks/{step_key}")
    def delete_subtask_endpoint(
        task_id: str,
        step_key: str,
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """删一个子任务（删前记一条执行记录，可追溯）。"""
        from .ai_management import _as_viewer

        ledger = _ledger()
        _require_visible_space(ledger, viewer, task_id, space_id)
        real = _as_viewer(viewer)
        if not ledger.delete_subtask(
            task_id, step_key, actor=real.principal if real is not None else ""
        ):
            raise HTTPException(
                status_code=404,
                detail={"code": "step_not_found", "message": f"任务 {task_id} 下不存在子任务 {step_key}"},
            )
        return {"task_id": task_id, "step_key": step_key, "deleted": True}

    # ── 批量操作 ──────────────────────────────────────────────

    @router.post("/batch")
    def batch_tasks(
        req: BatchTasksRequest,
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(write_dependency),
    ) -> Dict[str, Any]:
        """批量操作一批任务：批量改状态 / 批量派活 / 批量删除 / 批量移桶。

        逐条汇总结果：看不见的任务按 ``not_found`` 计（与不存在同形，
        不泄露存在性）；某条失败不影响其他条。批量删除来自目标同步的
        任务时，响应里如实提醒"下次同步可能重新出现"。
        """
        from .ai_management import _as_viewer

        action = str(req.action or "").strip()
        if action not in ("set_status", "assign", "delete", "set_deferred", "set_priority"):
            raise HTTPException(
                status_code=400,
                detail={"code": "invalid_batch_action", "message": "action 只能是 set_status / assign / delete / set_deferred / set_priority"},
            )
        if action == "set_status":
            if req.status is None or str(req.status).strip().lower() not in ALL_STATUSES:
                raise HTTPException(
                    status_code=400,
                    detail={"code": "invalid_status", "message": f"未知状态：{req.status}；可选 {', '.join(ALL_STATUSES)}"},
                )
        if action == "set_deferred" and req.deferred is None:
            raise HTTPException(
                status_code=400,
                detail={"code": "deferred_required", "message": "批量移桶要指定 deferred（true=以后再说，false=进行中）"},
            )
        if action == "set_priority":
            from src.common.task_priority import normalize_priority

            if normalize_priority(req.priority) is None:
                raise HTTPException(
                    status_code=400,
                    detail={"code": "invalid_priority",
                            "message": f"未知优先级：{req.priority}；可选 {', '.join(PRIORITIES)}"},
                )
        if action == "assign" and not (req.assignee_id or req.assignee_name):
            raise HTTPException(
                status_code=400,
                detail={"code": "assignee_required", "message": "批量派活要指定负责人（assignee_id 或 assignee_name）"},
            )
        from src.common.batch_result import batch_ids_or_raise

        try:
            task_ids = [str(v) for v in batch_ids_or_raise(req.task_ids)]
            for value, limit in ((req.assignee_id, 128), (req.assignee_name, 128),
                                 (req.assignee_type, 32), (req.status, 32)):
                if value is not None and (
                        not isinstance(value, str) or len(value) > limit
                        or "\n" in value or "\r" in value):
                    raise ValueError("batch field invalid")
            if req.deferred is not None and not isinstance(req.deferred, bool):
                raise ValueError("deferred must be bool")
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail={"code": "invalid_batch", "message": str(exc)},
            ) from exc
        ledger = _ledger()
        real = _as_viewer(viewer)
        actor = real.principal if real is not None else ""
        results: List[Dict[str, Any]] = []
        goal_sourced_deleted = False
        for task_id in dict.fromkeys(task_ids):
            task = _visible_task_or_none(ledger, viewer, task_id)
            if task is not None and space_id and task.get("space_id") != space_id:
                task = None  # 跨 Space 批量项按 not_found 计（同形）
            if task is None:
                results.append({"task_id": task_id, "status": "not_found"})
                continue
            try:
                if action == "set_status":
                    new_status = str(req.status or "").strip().lower()
                    ledger.set_task_status(
                        task_id, status=new_status, actor=actor
                    )
                    if new_status == "reviewing":
                        # 进 reviewing 自动选审查 Bot 派活；无可用者
                        # 如实停 reviewing（结果随批量项回），不造假。
                        from .review_orchestration import assign_reviewer

                        try:
                            assignment = assign_reviewer(
                                task_id, ledger=ledger)
                        except Exception as exc:  # noqa: BLE001
                            assignment = {
                                "assigned": False,
                                "reason": "assign_failed",
                                "message": f"{type(exc).__name__}: {exc}"}
                        results.append({
                            "task_id": task_id, "status": "ok",
                            "review_assignment": assignment})
                        _emit_task_lifecycle(
                            task_id, new_status,
                            title=str(task.get("title") or ""),
                            assignee=task.get("assignee"))
                        continue
                    _emit_task_lifecycle(
                        task_id, new_status,
                        title=str(task.get("title") or ""),
                        assignee=task.get("assignee"))
                elif action == "assign":
                    ledger.set_assignee(
                        task_id,
                        assignee_type=str(req.assignee_type or "human"),
                        assignee_id=str(req.assignee_id or ""),
                        assignee_name=str(req.assignee_name or ""),
                        actor=actor,
                    )
                    _emit_task_lifecycle(
                        task_id, str(task.get("status") or "pending"),
                        title=str(task.get("title") or ""),
                        assignee={
                            "type": str(req.assignee_type or "human"),
                            "id": str(req.assignee_id or ""),
                        },
                        event="queued")
                elif action == "set_deferred":
                    ledger.set_deferred(
                        task_id, deferred=bool(req.deferred), actor=actor
                    )
                elif action == "set_priority":
                    ledger.set_priority(
                        task_id, priority=req.priority, actor=actor
                    )
                else:
                    summary = ledger.delete_task(task_id)
                    if summary is not None and summary.get("source") == "goal":
                        goal_sourced_deleted = True
                results.append({"task_id": task_id, "status": "ok"})
            except LedgerError as exc:
                results.append(
                    {"task_id": task_id, "status": "error", **exc.detail()}
                )
        succeeded = sum(1 for item in results if item["status"] == "ok")
        response: Dict[str, Any] = {
            "action": action,
            "results": results,
            "succeeded": succeeded,
            "failed": len(results) - succeeded,
        }
        if goal_sourced_deleted:
            response["warning"] = (
                "其中有来自目标同步的任务被删掉，下次目标同步/迁移时可能重新出现；"
                "要彻底去掉请先在目标侧取消该目标。"
            )
        return response

    return router


#: 无鉴权依赖时自测用（部署态由 ai_management 注入真实 ``_goal_viewer``）
router = build_router()
