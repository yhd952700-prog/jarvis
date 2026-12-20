"""贾维斯之间协作 HTTP 面（V3-V10 下一档 E，2026-12-19）。

协议唯一权威 = 官方 a2a-sdk（src/federation/core）；本模块只适配
HTTP 与账号/Space 门。对外发送永远审批：propose 只建待办，
dispatch 只在批准后发出。入站只登记待批，绝不自动执行。
公开面只有 Agent Card（无凭证/内部数据）。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel

from ..federation import (
    FederationError,
    build_agent_card,
    dispatch_approved,
    federation_status,
    list_negotiations,
    list_peers,
    propose_message,
    receive_inbound,
    register_peer,
)
from .account_context import (
    require_account_principal,
    require_write_account_principal,
)
from .space_guard import effective_space_scope, require_space_context

router = APIRouter(prefix="/v1/federation", tags=["federation"])
public_router = APIRouter(tags=["federation-public"])


def _fail(exc: FederationError) -> HTTPException:
    status = {
        "peer_not_found": 404,
        "negotiation_not_found": 404,
        "unauthorized": 401,
        "not_approved": 409,
        "a2a_sdk_unavailable": 503,
        "peer_unreachable": 502,
        "peer_error": 502,
    }.get(exc.code, 422)
    return HTTPException(
        status_code=status, detail={"code": exc.code, "message": str(exc)}
    )


@public_router.get("/.well-known/agent-card.json")
def agent_card(request: Request) -> Dict[str, Any]:
    base = str(request.base_url).rstrip("/")
    try:
        return build_agent_card(base)
    except FederationError as exc:
        raise _fail(exc)


@router.get("/status")
def status(
    space_id: Optional[str] = None,
    context=Depends(require_account_principal),
) -> Dict[str, Any]:
    scope = effective_space_scope(context, space_id)
    from ..ai.routing_quality import quality_status

    out = federation_status(space_id=scope)
    out["routing_quality"] = quality_status()
    return out


@router.get("/routing-quality")
def routing_quality(
    context=Depends(require_account_principal),
) -> Dict[str, Any]:
    from ..ai.routing_quality import quality_status

    return quality_status()


@router.get("/peers")
def peers(
    space_id: Optional[str] = None,
    context=Depends(require_account_principal),
) -> Dict[str, Any]:
    scope = effective_space_scope(context, space_id)
    rows = list_peers(space_id=scope)
    return {"peers": rows, "total": len(rows)}


class RegisterPeerBody(BaseModel):
    card_url: str
    space_id: str = ""


@router.post("/peers")
def create_peer(
    body: RegisterPeerBody,
    context=Depends(require_write_account_principal),
) -> Dict[str, Any]:
    if body.space_id:
        require_space_context(context, body.space_id)
    try:
        return register_peer(
            body.card_url,
            space_id=body.space_id,
            owner=context.principal,
        )
    except FederationError as exc:
        raise _fail(exc)


class ProposeBody(BaseModel):
    text: str
    space_id: str = ""


@router.post("/peers/{peer_id}/propose")
def propose(
    peer_id: str,
    body: ProposeBody,
    context=Depends(require_write_account_principal),
) -> Dict[str, Any]:
    if body.space_id:
        require_space_context(context, body.space_id)
    try:
        return propose_message(
            peer_id,
            body.text,
            space_id=body.space_id,
            submitted_by=context.principal,
            owner=context.principal,
        )
    except FederationError as exc:
        raise _fail(exc)


@router.post("/negotiations/{negotiation_id}/dispatch")
def dispatch(
    negotiation_id: str,
    context=Depends(require_write_account_principal),
) -> Dict[str, Any]:
    try:
        return dispatch_approved(negotiation_id)
    except FederationError as exc:
        raise _fail(exc)


@router.get("/negotiations")
def negotiations(
    space_id: Optional[str] = None,
    context=Depends(require_account_principal),
) -> Dict[str, Any]:
    scope = effective_space_scope(context, space_id)
    rows = list_negotiations(space_id=scope)
    return {"negotiations": rows, "total": len(rows)}


@public_router.post("/v1/federation/inbound")
async def inbound(
    request: Request,
    authorization: str = Header(default=""),
) -> Dict[str, Any]:
    token = authorization[7:].strip() if authorization.lower().startswith(
        "bearer "
    ) else ""
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=422, detail="请求不是 JSON")
    try:
        return receive_inbound(token, payload)
    except FederationError as exc:
        raise _fail(exc)
