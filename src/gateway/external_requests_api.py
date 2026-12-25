"""通用外部请求处理 HTTP 面（能力扩展第二轮分片C）。

唯一权威 ``src.ai.external_requests``；本模块只适配 HTTP 与权限：
读须 Space 成员、写须 member+ 角色（``SPACE_WRITE_ROLES``），
非成员中性 404（space_guard 单权威）。发送动作只建既有审批中心
action_card（审计先行、与工作流审批同一张表），批准后同步为
「待发送」——本面没有任何外发路径，真发送等 Hughes 定邮箱后
另批。破毛利底线 409 拦截，绝不建审批卡。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from ..ai import external_requests as ext
from ..company_space import SPACE_WRITE_ROLES
from .account_context import (
    AccountContext, require_account_principal,
    require_write_account_principal)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/external-requests",
                   tags=["external-requests"])


def _store_path() -> Optional[Path]:
    return None  # 核心默认账本（JARVIS_EXTERNAL_REQUESTS_STORE 可覆盖）


class ProfileBody(BaseModel):
    space_id: str
    name: str = ""
    catalog: List[Dict[str, Any]] = []
    pricing_adapter: Optional[str] = None
    floor_margin: str = "0.25"
    followup_days: int = 3
    draft_template: Optional[str] = None


class RegisterBody(BaseModel):
    space_id: str
    raw_text: str
    source: str = "paste"


class SpaceBody(BaseModel):
    space_id: str


class PriceBody(BaseModel):
    space_id: str
    sku: str
    unit_price: str


class FollowupBody(BaseModel):
    space_id: str
    due_in_days: float = 3


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, path=_store_path(), **kwargs)
    except ext.ExternalRequestBlocked as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ext.ExternalRequestError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _create_approval_card(req: Dict[str, Any], principal: str) -> str:
    """建发送审批卡：审计先行 fail-closed，卡进既有审批中心。"""
    from src.workflow.store import get_workflow_store, new_approval_id

    from .approvals import approval_audit_event

    approval_id = new_approval_id()
    contact = req["contact"].get("email") or req["contact"].get(
        "name") or req["id"]
    audit = approval_audit_event(
        "workflow.approval.card_created",
        principal_id=principal, outcome="success",
        details={"approval_id": approval_id,
                 "action_text": "外部请求回复发送审批",
                 "targets": [contact], "source": "external_request",
                 "request_id": req["id"]},
        correlation_id=approval_id)
    if not audit["ok"]:
        raise HTTPException(
            status_code=503,
            detail=f"审批卡未创建：审计事件写失败（{audit['error']}）")
    card = get_workflow_store().create_action_card(
        title="外部请求回复发送审批",
        action_text=("批准后仅标记待发送，本批不真发。草稿：\n"
                     + req["draft"]["body"])[:2000],
        targets=[contact],
        risk_note="；".join(req["flags"]) or req["draft"][
            "generation_note"],
        impact="回复草稿将标记为待发送",
        consequence="批准不等于已发送；真发送等邮箱定版后另批执行",
        proposer="jarvis", source="external_request",
        submitted_by=principal, owner_account_id=principal,
        timeout_seconds=7 * 24 * 3600, approval_id=approval_id,
        space_id=req["space_id"])
    return str(card["approval_id"])


def _approval_status(approval_id: str,
                     space_id: Optional[str] = None) -> Optional[str]:
    """审批状态只认本 Space、本来源的卡。

    只按 approval_id 查状态时，账本里被换成他 Space/他来源已批准
    卡的 id 也能把请求同步成 ready_to_send（审批伪造面）。
    """
    from src.workflow.store import get_workflow_store

    row = get_workflow_store().get_approval(approval_id)
    if not row:
        return None
    if space_id is not None and str(
            row.get("space_id") or "") != space_id:
        return None
    if str(row.get("source") or "") != "external_request":
        return None
    return str(row["status"])


@router.put("/profile")
def configure_profile(
        body: ProfileBody,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(ext.configure_profile, space_id=body.space_id,
                 name=body.name, catalog=body.catalog,
                 pricing_adapter=body.pricing_adapter,
                 floor_margin=body.floor_margin,
                 followup_days=body.followup_days,
                 draft_template=body.draft_template)


@router.get("/status")
def request_status(
        space_id: str = Query(...),
        ctx: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return _call(ext.status, space_id=space_id)


@router.get("")
def list_requests(
        space_id: str = Query(...),
        ctx: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    rows = _call(ext.list_requests, space_id=space_id)
    return {"requests": rows, "total": len(rows)}


@router.post("", status_code=201)
def register_request(
        body: RegisterBody,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(ext.register_request, space_id=body.space_id,
                 raw_text=body.raw_text, source=body.source)


@router.get("/{request_id}")
def get_request(
        request_id: str, space_id: str = Query(...),
        ctx: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    space_ctx = require_space_context(ctx, space_id)
    existing = _call(ext.get_request, request_id, space_id=space_id)
    if existing is None:
        req = None
    elif getattr(space_ctx, "role", None) in SPACE_WRITE_ROLES:
        # 同步审批状态是写操作：viewer 只读 GET 不得推进状态。
        req = _call(
            ext.sync_approval_status, request_id, space_id=space_id,
            approval_lookup=lambda aid: _approval_status(
                aid, space_id))
    else:
        req = existing
    if req is None:
        raise HTTPException(status_code=404,
                            detail="请求不存在")
    return req


@router.post("/{request_id}/request-send-approval")
def request_send_approval(
        request_id: str, body: SpaceBody,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(
        ext.request_send_approval, request_id, space_id=body.space_id,
        card_creator=lambda req: _create_approval_card(
            req, ctx.principal))


@router.patch("/{request_id}/price")
def update_price(
        request_id: str, body: PriceBody,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(ext.update_draft_price, request_id,
                 space_id=body.space_id, sku=body.sku,
                 unit_price=body.unit_price)


@router.post("/{request_id}/followup")
def reschedule_followup(
        request_id: str, body: FollowupBody,
        ctx: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id, SPACE_WRITE_ROLES)
    return _call(ext.reschedule_followup, request_id,
                 space_id=body.space_id,
                 due_at=time.time() + body.due_in_days * 86400)
