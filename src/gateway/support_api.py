"""支持通道端点（E20）：反馈提交 + 工单创建/查询/关闭。

不建公开社区。非法状态转移 409、工单不存在 404、标题为空 422。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.support import tickets as store

router = APIRouter(prefix="/v1/support", tags=["support"])


class FeedbackIn(BaseModel):
    subject: str = Field(..., min_length=1, max_length=200)
    body: str = Field(default="", max_length=8000)
    category: str = Field(default="feedback", max_length=64)


class StatusIn(BaseModel):
    status: str = Field(..., min_length=1, max_length=32)


@router.post("/feedback", status_code=201)
def submit_feedback(payload: FeedbackIn) -> Dict[str, Any]:
    """控制台反馈入口：提交即生成一张 open 工单。"""
    try:
        ticket = store.create_ticket(
            subject=payload.subject, body=payload.body, category=payload.category
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"ticket": ticket}


@router.post("/tickets", status_code=201)
def create_ticket(payload: FeedbackIn) -> Dict[str, Any]:
    return submit_feedback(payload)


@router.get("/tickets")
def list_tickets(status: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    try:
        items = store.list_tickets(status=status)
    except store.InvalidTicketTransition as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"tickets": items, "count": len(items)}


@router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str) -> Dict[str, Any]:
    try:
        return {"ticket": store.get_ticket(ticket_id)}
    except store.TicketNotFound as exc:
        raise HTTPException(status_code=404, detail="工单不存在") from exc


@router.patch("/tickets/{ticket_id}/status")
def patch_ticket_status(ticket_id: str, payload: StatusIn) -> Dict[str, Any]:
    try:
        return {"ticket": store.transition_ticket(ticket_id, payload.status)}
    except store.TicketNotFound as exc:
        raise HTTPException(status_code=404, detail="工单不存在") from exc
    except store.InvalidTicketTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/tickets/{ticket_id}/close")
def close_ticket(ticket_id: str) -> Dict[str, Any]:
    return patch_ticket_status(ticket_id, StatusIn(status="closed"))
