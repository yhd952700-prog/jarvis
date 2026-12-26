"""机会与风险雷达 HTTP 面（V3-V10 前五项之三）。

唯一权威 ``src.ai.opportunity_radar``；本模块只适配 HTTP。
管理员面：信号登记/扫描是机主面。状态计数-only 不摊名单/路径；
发现列举必带 space_id 按 Space 隔离。方案只备不执行，涉及
花钱/对外发送 ``requires_approval`` 明示，审批边界不绕过。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from ..ai import opportunity_radar as radar
from .policy import require_admin_principal

router = APIRouter(prefix="/v1/radar", tags=["radar"],
                   dependencies=[Depends(require_admin_principal)])


class SignalBody(BaseModel):
    space_id: str
    kind: str
    label: str
    values: Optional[List[Any]] = None
    intervals: Optional[List[Dict[str, Any]]] = None
    file_path: Optional[str] = None
    favorable: str = "down"


@router.get("/status")
def radar_status(space_id: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    return radar.status(space_id=space_id or None)


@router.post("/signals")
def ingest(body: SignalBody) -> Dict[str, Any]:
    try:
        signal = radar.ingest_signal(
            space_id=body.space_id, kind=body.kind, label=body.label,
            values=body.values, intervals=body.intervals,
            file_path=body.file_path, favorable=body.favorable)
    except radar.RadarError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"id": signal["id"], "kind": signal["kind"],
            "space_id": signal["space_id"]}


@router.post("/scan")
async def scan() -> Dict[str, Any]:
    result = await radar.scan_once()
    return {k: v for k, v in result.items() if k != "findings"}


@router.get("/findings")
def findings(space_id: str = Query(...),
             limit: int = Query(default=50, ge=0, le=500)) -> Dict[str, Any]:
    try:
        rows = radar.list_findings(space_id=space_id, limit=limit)
        total = radar.count_findings(space_id=space_id)
    except radar.RadarError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"findings": rows, "count": len(rows), "total": total,
            "truncated": len(rows) < total}
