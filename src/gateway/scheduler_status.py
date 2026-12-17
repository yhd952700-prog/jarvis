"""调度器查询面（能力阶段，宪章决定 ④）。

执行记录可查的网关入口：读网关进程内托管的那份 LocalScheduler
（``app.state.local_scheduler_host.scheduler``）。本进程未托管时
如实 503，不编数据——独立 ``jarvis-scheduler`` 进程的队列不在
本进程可见范围内。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from .approvals import _no_viewer

logger = logging.getLogger(__name__)


def build_router(viewer_dependency: Optional[Any] = None) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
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

    @router.get("/stats")
    def scheduler_stats(request: Request, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        scheduler = _scheduler(request)
        return {
            "running": bool(scheduler.running),
            "registered_jobs": scheduler.registered_jobs(),
            "by_status": scheduler.stats(),
            "dead_letters": scheduler.dead_letter_count(),
            "db_path": str(getattr(scheduler, "db_path", "")),
        }

    @router.get("/jobs")
    def list_scheduler_jobs(
        request: Request,
        status: Optional[str] = Query(default=None),
        limit: int = Query(default=100, ge=1, le=500),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        scheduler = _scheduler(request)
        return {"jobs": scheduler.list_jobs(status=status, limit=limit)}

    @router.get("/jobs/{job_id}")
    def get_scheduler_job(
        job_id: int, request: Request, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        scheduler = _scheduler(request)
        job = scheduler.get_job(int(job_id))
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
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        scheduler = _scheduler(request)
        return {"dead_letters": scheduler.list_dead_letters(limit=limit)}

    return router
