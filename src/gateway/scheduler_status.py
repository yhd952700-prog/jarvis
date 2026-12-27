"""调度器查询/操作面（能力阶段，宪章决定 ④；正式包门 1 Space 收口）。

读网关进程内托管的那份 LocalScheduler
（``app.state.local_scheduler_host.scheduler``）。本进程未托管时
如实 503，不编数据——独立 ``jarvis-scheduler`` 进程的队列不在
本进程可见范围内。

Space 口径（与 ``space_guard`` 同源）：

* root（含零账号本地会话）管理面全通，行为与旧版一致；带
  ``space_id`` 时收敛到该 Space（服务端验可见性）。
* 非 root 成员必须带 ``space_id``，服务端验本人 membership 后
  只看/只动该 Space 的 job；不带一律 403（旧版任一成员可读
  全部 job payload，含他 Space 数据）。跨 Space 的 job 与不存在
  同形 404，不泄漏存在性。
* cancel / 死信重投是写操作：非 root 须该 Space 的 owner/admin；
  cancel 幂等，终态（completed/dead）不被覆盖；重投建新 job，
  原死信保留可查，cancelled 不可重投（409）。
"""

from __future__ import annotations

import logging
import os
from typing import Any, Callable, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..common.filter_value import enum_filter
from ..common.log_value import judged_jsonable
from ..common.scheduler_value import (
    count_or_zero, enabled_flag, label_or_empty, name_list,
    stats_dict)
from ..company_space.roles import SPACE_ADMIN_ROLES
from .approvals import _no_viewer

logger = logging.getLogger(__name__)


def build_router(
    viewer_dependency: Optional[Any] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/v1/scheduler", tags=["scheduler"])

    def _scheduler(request: Request):
        host = getattr(request.app.state, "local_scheduler_host", None)
        scheduler = getattr(host, "scheduler", None) if host is not None else None
        if scheduler is None:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "scheduler_not_hosted",
                    "message": "本进程未托管本地排程器（生产部署由独立 jarvis-scheduler 进程运行），调度队列不在此查询。",
                },
            )
        return scheduler

    def _scope(viewer: Any, space_id: Optional[str], *, write: bool = False):
        """把已认证身份换成队列范围：UNSCOPED 哨兵或校验过的 space_id。

        viewer 取不到（内部直调/旧测试）按 root 管理面旧行为；
        HTTP 请求永远有真实 viewer。成员自报 space_id 不构成权限，
        必须过 ``require_space_context`` 的服务端 membership 校验。
        """
        from src.tasks.local_scheduler import UNSCOPED

        from .ai_management import _as_viewer

        real = _as_viewer(viewer)
        cleaned = label_or_empty(space_id).strip() or None
        if space_id is not None and cleaned is None:
            raise HTTPException(
                status_code=422,
                detail={"code": "invalid_space_id",
                        "message": "space_id 形状无效。"})
        is_root = real is not None and enabled_flag(real.is_root)
        standalone = real is not None and enabled_flag(
            getattr(real, "standalone", False))
        if real is None or is_root or standalone:
            if cleaned is None:
                return UNSCOPED
            if real is not None and not standalone:
                from .space_guard import require_space_context

                require_space_context(real, cleaned)  # type: ignore[arg-type]
            return cleaned
        if cleaned is None:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "space_context_required",
                    "message": "成员查看调度队列必须带 space_id 上下文。",
                },
            )
        from .space_guard import require_space_context

        roles = SPACE_ADMIN_ROLES if write else None
        require_space_context(real, cleaned, roles)  # type: ignore[arg-type]
        return cleaned

    @router.get("/stats")
    def scheduler_stats(
        request: Request,
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(dependency),
    ) -> dict:
        scheduler = _scheduler(request)
        scope = _scope(viewer, space_id)
        timing = judged_jsonable(scheduler.timing_status())
        queue = judged_jsonable(scheduler.queue_status(space_id=scope))
        shed = judged_jsonable(scheduler.shed_status())
        return {
            "running": enabled_flag(scheduler.running),
            "timing_trigger": timing if isinstance(timing, dict) else {},
            "registered_jobs": name_list(scheduler.registered_jobs()),
            "by_status": stats_dict(scheduler.stats(space_id=scope)),
            "queue": queue if isinstance(queue, dict) else {},
            "dead_letters": count_or_zero(
                scheduler.dead_letter_count(space_id=scope),
                cap=10 ** 9),
            "load_shed": shed if isinstance(shed, dict) else {},
            "db_path": label_or_empty(
                str(getattr(scheduler, "db_path", ""))
                if isinstance(getattr(scheduler, "db_path", ""),
                              (str, os.PathLike)) else ""),
        }

    @router.get("/jobs")
    def list_scheduler_jobs(
        request: Request,
        status: Optional[str] = Query(default=None),
        limit: int = Query(default=100, ge=1, le=500),
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(dependency),
    ) -> dict:
        scheduler = _scheduler(request)
        scope = _scope(viewer, space_id)
        from src.tasks.local_scheduler import JOB_STATUSES

        try:
            status = enum_filter(status, JOB_STATUSES)
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "invalid_job_status",
                    "message": f"未知调度作业状态（可选 {'/'.join(JOB_STATUSES)}）",
                },
            )
        jobs = scheduler.list_jobs(
            status=status, limit=limit, space_id=scope)
        judged = judged_jsonable(jobs)
        return {"jobs": judged if isinstance(judged, list) else []}

    @router.get("/jobs/{job_id}")
    def get_scheduler_job(
        job_id: int,
        request: Request,
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(dependency),
    ) -> dict:
        scheduler = _scheduler(request)
        scope = _scope(viewer, space_id)
        job = scheduler.get_job(int(job_id), space_id=scope)
        if job is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "job_not_found", "message": f"调度作业不存在：{job_id}"},
            )
        judged = judged_jsonable(job)
        return {"job": judged if isinstance(judged, dict) else {}}

    @router.post("/jobs/{job_id}/cancel")
    def cancel_scheduler_job(
        job_id: int,
        request: Request,
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> dict:
        scheduler = _scheduler(request)
        scope = _scope(viewer, space_id, write=True)
        job = scheduler.cancel_job(int(job_id), space_id=scope)
        if job is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "job_not_found", "message": f"调度作业不存在：{job_id}"},
            )
        judged = judged_jsonable(job)
        return {"job": judged if isinstance(judged, dict) else {}}

    @router.get("/dead-letters")
    def list_dead_letters(
        request: Request,
        limit: int = Query(default=100, ge=1, le=500),
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(dependency),
    ) -> dict:
        scheduler = _scheduler(request)
        scope = _scope(viewer, space_id)
        letters = scheduler.list_dead_letters(
            limit=limit, space_id=scope)
        judged = judged_jsonable(letters)
        return {"dead_letters": judged if isinstance(judged, list) else []}

    @router.post("/dead-letters/{job_id}/redrive")
    def redrive_dead_letter(
        job_id: int,
        request: Request,
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(write_dependency),
    ) -> dict:
        from src.tasks.local_scheduler import QueueFull

        scheduler = _scheduler(request)
        scope = _scope(viewer, space_id, write=True)
        try:
            new_id = scheduler.redrive_dead_letter(int(job_id), space_id=scope)
        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail={"code": "job_not_dead",
                        "message": "只有死信作业可以重投。"},
            ) from exc
        except QueueFull as exc:
            raise HTTPException(
                status_code=429,
                detail={"code": "queue_full",
                        "message": "调度队列已满，请稍后再试。"},
            ) from exc
        if new_id is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "job_not_found", "message": f"调度作业不存在：{job_id}"},
            )
        judged = judged_jsonable(
            scheduler.get_job(new_id, space_id=scope))
        return {
            "job": judged if isinstance(judged, dict) else {},
            "redriven_from": count_or_zero(job_id, cap=10 ** 9),
        }

    return router
