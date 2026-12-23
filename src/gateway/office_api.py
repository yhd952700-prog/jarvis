"""办公簇 HTTP 面（2026-12-23）：src/office 六薄切片的网关入口。

排期冲突/空档、会议纪要对齐、文档批注、电子签名台账、发票字段、
名片 vCard。存量权威不重造：日历事件取 CalendarStore 可见账号集
（calendar_ledger 网关 _visible_accounts 单权威）、OCR/纪要抽取/
审批仍归各自权威，本面只调 src/office 确定性薄层。

Space 隔离 fail-closed：每端点必带 space_id，服务端验成员
（space_guard.require_space_context 单权威，非成员中性 404）；
写端点另须写角色。批注作者/签台账创建人/审批人只认令牌
principal，不认 body（不自批由 ESignStore 判定）。
legally_signed/sent_externally/auto_booked/saved 恒 False：
不发送、不宣称法律签署、不假 OCR、不自动入账/入库。
挂载时由 main.py 加人类主权闸门。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..company_space import SPACE_WRITE_ROLES
from ..office import OfficeError
from ..office.business_card import (parse_business_card_text, parse_vcard,
                                    to_vcard)
from ..office.doc_comments import DocCommentStore
from ..office.esign import ESignStore
from ..office.invoice_fields import parse_invoice_fields
from ..office.meeting_minutes import align_transcript, minutes_input
from ..office.scheduling import find_conflicts, find_free_slots
from .account_context import (AccountContext, require_account_principal,
                              require_write_account_principal)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/office", tags=["office"])


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except OfficeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _read_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id)
    return space_id


def _write_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return space_id


def _calendar_events(ctx: AccountContext) -> List[Dict[str, Any]]:
    """本人可见账号集的日历事件（账号域，calendar_ledger 单权威）。"""
    from .calendar_ledger import _calendar_store, _visible_accounts

    events = _calendar_store().list(account_ids=_visible_accounts(ctx))
    return [{"id": e.id, "title": e.title, "start": e.start,
             "end": e.end} for e in events]


def _aware_events(ctx: AccountContext, space_id: str):
    # 事件已按可见账号集过滤且调用者已验 Space 成员，标本 Space 参与判定
    return [dict(e, space_id=space_id) for e in _calendar_events(ctx)]


# ---------------------------------------------------------------- 排期

class ConflictsIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    start: datetime
    end: datetime
    buffer_minutes: int = Field(default=0, ge=0, le=1440)


class FreeSlotsIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    window_start: datetime
    window_end: datetime
    duration_minutes: int = Field(gt=0, le=10080)
    buffer_minutes: int = Field(default=0, ge=0, le=1440)
    step_minutes: int = Field(default=15, gt=0, le=1440)
    limit: int = Field(default=20, gt=0, le=100)


@router.post("/scheduling/conflicts")
def scheduling_conflicts(body: ConflictsIn,
                         ctx: AccountContext = Depends(
                             require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    conflicts = _call(find_conflicts, _aware_events(ctx, space),
                      body.start, body.end, space_id=space,
                      buffer_minutes=body.buffer_minutes)
    return {"conflicts": [
        {"id": c["id"], "title": c["title"],
         "start": c["start"].isoformat(), "end": c["end"].isoformat()}
        for c in conflicts], "count": len(conflicts)}


@router.post("/scheduling/free-slots")
def scheduling_free_slots(body: FreeSlotsIn,
                          ctx: AccountContext = Depends(
                              require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    slots = _call(find_free_slots, _aware_events(ctx, space),
                  body.window_start, body.window_end, space_id=space,
                  duration_minutes=body.duration_minutes,
                  buffer_minutes=body.buffer_minutes,
                  step_minutes=body.step_minutes, limit=body.limit)
    return {"slots": [{"start": s.isoformat(), "end": e.isoformat()}
                      for s, e in slots], "count": len(slots)}


# ------------------------------------------------------------ 会议纪要

class MinutesAlignIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    title: str = Field(default="", max_length=200)
    date: str = Field(default="", max_length=32)
    segments: List[Dict[str, Any]] = Field(default_factory=list,
                                           max_length=2000)
    turns: List[Dict[str, Any]] = Field(default_factory=list,
                                        max_length=2000)
    speaker_names: Dict[str, str] = Field(default_factory=dict)


@router.post("/meeting-minutes/align")
def meeting_minutes_align(body: MinutesAlignIn,
                          ctx: AccountContext = Depends(
                              require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    aligned = _call(align_transcript, body.segments, body.turns,
                    space_id=space, speaker_names=body.speaker_names)
    aligned["minutes_input"] = _call(
        minutes_input, body.title, body.date, body.segments, body.turns,
        space_id=space, speaker_names=body.speaker_names)
    return aligned


# ------------------------------------------------------------ 文档批注

class DocCommentIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    doc_id: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)
    anchor: Optional[Dict[str, Any]] = None
    parent_id: Optional[str] = Field(default=None, max_length=64)


class SpaceIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)


@router.get("/doc-comments")
def list_doc_comments(space_id: str = Query(min_length=1, max_length=128),
                      doc_id: str = Query(min_length=1, max_length=200),
                      include_resolved: bool = True,
                      ctx: AccountContext = Depends(
                          require_account_principal)):
    space = _read_gate(ctx, space_id)
    comments = _call(DocCommentStore().list, space, doc_id,
                     include_resolved=include_resolved)
    return {"comments": comments, "count": len(comments)}


@router.post("/doc-comments", status_code=201)
def add_doc_comment(body: DocCommentIn,
                    ctx: AccountContext = Depends(
                        require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    comment = _call(DocCommentStore().add, space, body.doc_id,
                    ctx.principal, body.body, anchor=body.anchor,
                    parent_id=body.parent_id)
    return {"comment": comment}


@router.post("/doc-comments/{comment_id}/resolve")
def resolve_doc_comment(comment_id: str, body: SpaceIn,
                        ctx: AccountContext = Depends(
                            require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    store = DocCommentStore()
    if not _call(store.resolve, space, comment_id, ctx.principal):
        raise HTTPException(404, detail="批注不存在或不在本 Space")
    return {"comment": store.get(space, comment_id)}


@router.delete("/doc-comments/{comment_id}")
def delete_doc_comment(comment_id: str,
                       space_id: str = Query(min_length=1, max_length=128),
                       ctx: AccountContext = Depends(
                           require_write_account_principal)):
    space = _write_gate(ctx, space_id)
    if not _call(DocCommentStore().delete, space, comment_id):
        raise HTTPException(404, detail="批注不存在或不在本 Space")
    return {"deleted": True, "id": comment_id}


# ---------------------------------------------------------- 电子签名台账

class ESignCreateIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=200)
    document_sha256: str = Field(min_length=64, max_length=64)
    signer_name: str = Field(min_length=1, max_length=100)
    signer_contact: str = Field(min_length=1, max_length=200)


class ESignApprovalIn(SpaceIn):
    approval_ref: str = Field(min_length=1, max_length=200)


class ESignSignatureIn(SpaceIn):
    signer_name: str = Field(min_length=1, max_length=100)
    evidence_ref: str = Field(min_length=1, max_length=200)


@router.get("/esign")
def list_esign(space_id: str = Query(min_length=1, max_length=128),
               ctx: AccountContext = Depends(require_account_principal)):
    space = _read_gate(ctx, space_id)
    requests = _call(ESignStore().list, space)
    return {"requests": requests, "count": len(requests)}


@router.post("/esign", status_code=201)
def create_esign(body: ESignCreateIn,
                 ctx: AccountContext = Depends(
                     require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    request = _call(ESignStore().create, space, body.title,
                    document_sha256=body.document_sha256,
                    signer_name=body.signer_name,
                    signer_contact=body.signer_contact,
                    created_by=ctx.principal)
    return {"request": request}


@router.post("/esign/{request_id}/request-approval")
def esign_request_approval(request_id: str, body: SpaceIn,
                           ctx: AccountContext = Depends(
                               require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    return {"request": _call(ESignStore().request_approval, space,
                             request_id, requested_by=ctx.principal)}


@router.post("/esign/{request_id}/record-approval")
def esign_record_approval(request_id: str, body: ESignApprovalIn,
                          ctx: AccountContext = Depends(
                              require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    # 审批人只认 principal；与创建/申请人相同即不自批（store 判定）
    return {"request": _call(ESignStore().record_approval, space,
                             request_id, approver=ctx.principal,
                             approval_ref=body.approval_ref)}


@router.post("/esign/{request_id}/record-external-send")
def esign_record_external_send(request_id: str, body: SpaceIn,
                               ctx: AccountContext = Depends(
                                   require_write_account_principal)):
    """只记录「已在外部渠道发送」主张；本面不发送，sent_externally 恒 False。"""
    space = _write_gate(ctx, body.space_id)
    return {"request": _call(ESignStore().record_external_send, space,
                             request_id, actor=ctx.principal)}


@router.post("/esign/{request_id}/record-signature")
def esign_record_signature(request_id: str, body: ESignSignatureIn,
                           ctx: AccountContext = Depends(
                               require_write_account_principal)):
    """只记签署证据引用；legally_signed 恒 False，不宣称法律效力。"""
    space = _write_gate(ctx, body.space_id)
    return {"request": _call(ESignStore().record_signature, space,
                             request_id, signer_name=body.signer_name,
                             evidence_ref=body.evidence_ref)}


# ------------------------------------------------------ 发票字段 / 名片

class TextParseIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=20000)


class VCardIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    card: Dict[str, Any]


@router.post("/invoice-fields/parse")
def invoice_fields_parse(body: TextParseIn,
                         ctx: AccountContext = Depends(
                             require_account_principal)):
    """只解析 OCR 已得文本；auto_booked 恒 False，不自动入账。"""
    _read_gate(ctx, body.space_id)
    return _call(parse_invoice_fields, body.text)


@router.post("/business-card/parse")
def business_card_parse(body: TextParseIn,
                        ctx: AccountContext = Depends(
                            require_account_principal)):
    """只解析 OCR 已得文本；saved 恒 False，不写联系人库。"""
    _read_gate(ctx, body.space_id)
    return _call(parse_business_card_text, body.text)


@router.post("/business-card/vcard")
def business_card_vcard(body: VCardIn,
                        ctx: AccountContext = Depends(
                            require_account_principal)):
    _read_gate(ctx, body.space_id)
    return {"vcard": _call(to_vcard, body.card), "saved": False,
            "needs_review": True}


@router.post("/business-card/parse-vcard")
def business_card_parse_vcard(body: TextParseIn,
                              ctx: AccountContext = Depends(
                                  require_account_principal)):
    _read_gate(ctx, body.space_id)
    return _call(parse_vcard, body.text)
