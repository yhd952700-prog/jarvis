"""记忆睡眠整理状态面（V3-V10 前五项之二，2026-12-19）。

唯一权威 kernels/memory（MemoryKernel.sleep_consolidate /
sleep_status）；本模块只适配 HTTP。管理员面，只回计数不摊记忆
内容；space_id 精确隔离，别的 Space 的计数绝不混入。无 HTTP
触发入口：整理只由 LocalScheduler 夜间系统作业跑。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..kernels.memory import get_memory_kernel
from .policy import require_admin_principal

router = APIRouter(
    prefix="/v1/memory",
    tags=["memory-sleep"],
    dependencies=[Depends(require_admin_principal)],
)


@router.get("/sleep-status")
def sleep_status(
    space_id: Optional[str] = Query(default=None, max_length=128),
) -> Dict[str, Any]:
    try:
        return get_memory_kernel().sleep_status(space_id=space_id)
    except Exception as exc:  # noqa: BLE001 - 读不到如实 503，不造假状态
        raise HTTPException(
            status_code=503, detail=f"memory sleep status unavailable: {exc}"
        ) from exc
