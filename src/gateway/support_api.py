"""支持通道端点（E20）：反馈提交 + 工单创建/查询/关闭。

不建公开社区。非法状态转移 409、工单不存在 404、标题为空 422。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from src.common.filter_value import normalize_filter_text
from src.support import tickets as store

from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .idempotency import idempotent_response

router = APIRouter(prefix="/v1/support", tags=["support"])


class FeedbackIn(BaseModel):
    subject: str = Field(..., min_length=1, max_length=200)
    body: str = Field(default="", max_length=8000)
    category: str = Field(default="feedback", max_length=64)


class StatusIn(BaseModel):
    status: str = Field(..., min_length=1, max_length=32)


def _visible(context: AccountContext, ticket: Dict[str, Any]) -> bool:
    """工单归属门（backend-five22）：root 全见；成员只见自己
    reporter 的工单；无 reporter 的 legacy 工单只给 root。"""
    if context.is_root:
        return True
    return str(ticket.get("reporter") or "") == context.principal


def _get_visible(context: AccountContext, ticket_id: str) -> Dict[str, Any]:
    try:
        ticket = store.get_ticket(ticket_id)
    except store.TicketNotFound as exc:
        raise HTTPException(status_code=404, detail="工单不存在") from exc
    if not _visible(context, ticket):
        raise HTTPException(status_code=404, detail="工单不存在")
    return ticket


def _create_ticket(payload: FeedbackIn, context: AccountContext,
                   path: str,
                   idempotency_key: Optional[str]) -> Dict[str, Any]:
    """建单唯一面：Idempotency-Key 同键同体只建一张，回放原工单。"""

    def _do():
        try:
            ticket = store.create_ticket(
                subject=payload.subject, body=payload.body,
                category=payload.category, reporter=context.principal,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422,
                                detail=str(exc)) from exc
        return {"ticket": ticket}

    return idempotent_response(
        context.principal, idempotency_key, "POST", path,
        payload.model_dump(mode="json"), 201, _do)


@router.post("/feedback", status_code=201)
def submit_feedback(
    payload: FeedbackIn,
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(
        None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """控制台反馈入口：提交即生成一张 open 工单（reporter 盖章）。"""
    return _create_ticket(payload, context, "/v1/support/feedback",
                          idempotency_key)


@router.post("/tickets", status_code=201)
def create_ticket(
    payload: FeedbackIn,
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(
        None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    return _create_ticket(payload, context, "/v1/support/tickets",
                          idempotency_key)


@router.get("/tickets")
def list_tickets(
    status: Optional[str] = Query(default=None),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    status = normalize_filter_text(status)
    if status is not None:
        status = status.casefold()
    try:
        items = [t for t in store.list_tickets(status=status)
                 if _visible(context, t)]
    except store.InvalidTicketTransition as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"tickets": items, "count": len(items)}


@router.get("/tickets/{ticket_id}")
def get_ticket(
    ticket_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return {"ticket": _get_visible(context, ticket_id)}


@router.patch("/tickets/{ticket_id}/status")
def patch_ticket_status(
    ticket_id: str,
    payload: StatusIn,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    _get_visible(context, ticket_id)
    try:
        return {"ticket": store.transition_ticket(ticket_id, payload.status)}
    except store.TicketNotFound as exc:
        raise HTTPException(status_code=404, detail="工单不存在") from exc
    except store.InvalidTicketTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/tickets/{ticket_id}/close")
def close_ticket(
    ticket_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return patch_ticket_status(ticket_id, StatusIn(status="closed"), context)
