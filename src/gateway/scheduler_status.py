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
from typing import Any, Callable, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..common.filter_value import enum_filter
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
        cleaned = (space_id or "").strip() or None
        if real is None or real.is_root or getattr(real, "standalone", False):
            if cleaned is None:
                return UNSCOPED
            if real is not None and not getattr(real, "standalone", False):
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
        return {
            "running": bool(scheduler.running),
            "timing_trigger": scheduler.timing_status(),
            "registered_jobs": scheduler.registered_jobs(),
            "by_status": scheduler.stats(space_id=scope),
            "queue": scheduler.queue_status(space_id=scope),
            "dead_letters": scheduler.dead_letter_count(space_id=scope),
            "load_shed": scheduler.shed_status(),
            "db_path": str(getattr(scheduler, "db_path", "")),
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
                    "message": f"未知调度作业状态：{status}（可选 {'/'.join(JOB_STATUSES)}）",
                },
            )
        return {"jobs": scheduler.list_jobs(status=status, limit=limit, space_id=scope)}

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
        return {"job": job}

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
        return {"job": job}

    @router.get("/dead-letters")
    def list_dead_letters(
        request: Request,
        limit: int = Query(default=100, ge=1, le=500),
        space_id: Optional[str] = Query(default=None),
        viewer: Any = Depends(dependency),
    ) -> dict:
        scheduler = _scheduler(request)
        scope = _scope(viewer, space_id)
        return {"dead_letters": scheduler.list_dead_letters(limit=limit, space_id=scope)}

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
                detail={"code": "job_not_dead", "message": str(exc)},
            ) from exc
        except QueueFull as exc:
            raise HTTPException(
                status_code=429,
                detail={"code": "queue_full", "message": str(exc)},
            ) from exc
        if new_id is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "job_not_found", "message": f"调度作业不存在：{job_id}"},
            )
        return {
            "job": scheduler.get_job(new_id, space_id=scope),
            "redriven_from": int(job_id),
        }

    return router
