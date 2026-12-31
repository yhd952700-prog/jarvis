"""外部请求分诊 HTTP 面（CAP-02，``/v1/inbox/triage*``）。

闭环：到达（inbox_store 外部消息）→ 分类/要点/草稿/待办
（``src.ai.inbox_triage`` 唯一语义）→ 人工改草稿 → 申请审批
（decision_approval 单一审批账，绑草稿哈希）→ 批准后一次性
消费审批单才发送（Gmail 官方 API）→ 发送回执 + 归档可查。
未批/待批/草稿已改：零发送。日历冲突只读计算进列表（不复制
日历数据、不另起账本）。

隔离：与统一收件箱同一可见性口径（owner 子树 + Space
membership，非成员中性 404）；分诊状态挂消息本体 ``triage``
子记录（inbox_store 单一真相）。正文注入检查在分类核心，
本面不执行正文任何指令。
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from email.utils import parseaddr
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..common.filter_value import enum_filter
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

OPERATION = "inbox.triage.send"
_STATUSES = ("new", "triaged", "awaiting_approval", "sent", "archived")


def _audit(action: str, principal: str, details: Dict[str, Any]) -> None:
    try:
        from src.common.state_audit import state_change_audit

        state_change_audit(action, principal, "ok", details,
                           fallback_principal="inbox_triage",
                           log_label="inbox triage audit failed",
                           logger=logger)
    except Exception:  # noqa: BLE001 - 审计不可用不阻断机制本身
        logger.warning("inbox triage audit failed: %s", action,
                       exc_info=True)


def _gmail_client(space_id: Optional[str] = None) -> Any:
    from src.integrations.google_workspace import GmailClient

    return GmailClient(space_id=space_id or None)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _draft_hash(draft: str) -> str:
    from src.common.inbox_value import inbox_text_or_empty

    return hashlib.sha256(
        inbox_text_or_empty(draft, 100_000).encode("utf-8")).hexdigest()


def _not_found(message_id: str) -> HTTPException:
    from src.common.inbox_value import inbox_id_or_none

    judged = inbox_id_or_none(message_id) or ""
    return HTTPException(status_code=404, detail={
        "code": "inbox_message_not_found",
        "message": f"消息不存在：{judged}"})


def _visible_messages(viewer: Any,
                      space_filter: Optional[str] = None
                      ) -> List[Dict[str, Any]]:
    from . import inbox, inbox_store

    real = inbox._real_viewer(viewer)
    member_spaces = inbox._member_space_ids(real)
    from src.common.inbox_value import clean_external_row

    out: List[Dict[str, Any]] = []
    for raw_entry in inbox_store.load_external_messages():
        entry = clean_external_row(raw_entry)
        if entry is None:
            continue
        owner = entry.get("owner_account_id", "")
        space_id = entry.get("space_id", "")
        if not inbox._visible(real, member_spaces, owner=owner,
                              space_id=space_id):
            continue
        if space_filter is not None:
            if space_filter == "" and space_id:
                continue
            if space_filter and space_id not in ("", space_filter):
                continue
        out.append(entry)
    out.sort(key=lambda e: str(e.get("created_at") or ""), reverse=True)
    return out


def _item(entry: Dict[str, Any]) -> Dict[str, Any]:
    """消息 + 分诊记录归一化；未分诊时实时分类预览（读不落盘）。"""
    from src.common.inbox_value import clean_external_row, clean_triage

    cleaned = clean_external_row(entry)
    if cleaned is None:
        cleaned = {"id": "", "channel": "", "source": "", "title": "",
                   "sender": "", "text": "", "created_at": None,
                   "read": False}
    triage = clean_triage(cleaned.get("triage"))
    if triage is None:
        from src.ai.inbox_triage import classify_message

        triage = clean_triage({**classify_message(
            sender=cleaned["sender"], title=cleaned["title"],
            text=cleaned["text"], channel=cleaned["channel"]),
            "status": "new"}) or {}
    text = cleaned["text"]
    return {
        "id": cleaned["id"], "channel": cleaned["channel"],
        "source": cleaned["source"], "title": cleaned["title"],
        "sender": cleaned["sender"],
        "snippet": " ".join(text.split())[:200],
        "created_at": cleaned["created_at"], "read": cleaned["read"],
        "space_id": cleaned.get("space_id", ""),
        "category": triage.get("category", "other"),
        "priority": triage.get("priority", "normal"),
        "reasons": triage.get("reasons", []),
        "points": triage.get("points", []),
        "draft_reply": triage.get("draft_reply", ""),
        "todo": triage.get("todo", ""),
        "method": triage.get("method", "rule"),
        "needs_owner_attention": triage.get("needs_owner_attention", False),
        "status": triage.get("status", "new"),
        "approval_id": triage.get("approval_id", ""),
        "send_receipt": triage.get("send_receipt"),
        "triaged_at": triage.get("triaged_at"),
    }


def _calendar_conflicts(viewer: Any) -> List[Dict[str, Any]]:
    """本人可见日程的重叠对（只读计算，冲突判定复用 be_suggest_c）。"""
    from . import inbox

    real = inbox._real_viewer(viewer)
    if real is None:
        return []
    try:
        from src.calendar_ledger.calendar_store import CalendarStore

        from src.common.inbox_value import inbox_label_or_empty

        subtree = getattr(real, "subtree", None)
        raw_accounts = subtree if type(subtree) in (list, tuple, set) \
            else (getattr(real, "principal", None),)
        accounts = [a for a in (inbox_label_or_empty(v)
                                for v in list(raw_accounts)[:1000]) if a]
        if getattr(real, "is_root", False) is True:
            accounts.append("")
        from types import SimpleNamespace

        from src.common.triage_value import clean_calendar_event

        raw_events = CalendarStore().list(account_ids=accounts)
        events = [SimpleNamespace(**cleaned)
                  for cleaned in (clean_calendar_event(e) for e in
                                  list(raw_events)[:500]
                                  if type(raw_events) in (list, tuple))
                  if cleaned is not None]
    except Exception:  # noqa: BLE001 - 日历不可用不阻断分诊列表
        logger.warning("calendar conflicts unavailable", exc_info=True)
        return []
    items: List[Dict[str, Any]] = []
    for i, first in enumerate(events):
        for second in events[i + 1:]:
            from .be_suggest_c import calendar_conflicts

            if not calendar_conflicts([second], first.start, first.end):
                continue
            items.append({
                "id": f"calendar:{first.id}:{second.id}",
                "channel": "calendar",
                "source": "calendar_ledger",
                "title": f"日程冲突：{first.title} / {second.title}",
                "sender": "",
                "snippet": (f"{first.start.isoformat()} 与 "
                            f"{second.start.isoformat()} 时间重叠"),
                "created_at": first.start.isoformat(),
                "read": False,
                "space_id": "",
                "category": "calendar_conflict",
                "priority": "high",
                "reasons": ["两个日程时间重叠"],
                "points": [f"{first.title} {first.start.isoformat()}",
                           f"{second.title} {second.start.isoformat()}"],
                "draft_reply": "",
                "todo": "确认保留哪个日程或改期",
                "method": "rule",
                "needs_owner_attention": False,
                "status": "triaged",
                "approval_id": "",
                "send_receipt": None,
                "triaged_at": None,
            })
            if len(items) >= 50:
                return items
    return items


class InboxRunBody(BaseModel):
    space_id: Optional[str] = Field(default=None, max_length=200)


class PatchBody(BaseModel):
    draft_reply: Optional[str] = Field(default=None, max_length=20000)
    category: Optional[str] = Field(default=None, max_length=40)
    todo: Optional[str] = Field(default=None, max_length=500)


class SendBody(BaseModel):
    approval_id: Optional[str] = Field(default=None, max_length=200)


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/v1/inbox/triage", tags=["inbox-triage"])

    def _principal(viewer: Any) -> str:
        from . import inbox

        from src.common.inbox_value import inbox_label_or_empty

        real = inbox._real_viewer(viewer)
        return inbox_label_or_empty(
            getattr(real, "principal", None)) or "owner"

    def _validate_space(viewer: Any, space_id: Optional[str]) -> None:
        from . import inbox

        inbox._validate_space_filter(viewer, space_id)

    def _find(viewer: Any, message_id: str) -> Dict[str, Any]:
        for entry in _visible_messages(viewer):
            if entry.get("id") == message_id:
                return entry
        raise _not_found(message_id)

    @router.get("")
    def list_triage(viewer: Any = Depends(dependency),
                    space_id: Optional[str] = Query(default=None,
                                                    max_length=200),
                    status: Optional[str] = Query(default=None),
                    category: Optional[str] = Query(default=None),
                    limit: int = Query(default=100, ge=1, le=500),
                    ) -> Dict[str, Any]:
        _validate_space(viewer, space_id)
        from src.ai.inbox_triage import CATEGORIES

        try:
            status = enum_filter(status, ("active",) + _STATUSES)
            category = enum_filter(category, CATEGORIES + ("calendar_conflict",))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_filter", "message": str(exc)}) from exc
        items = [_item(e) for e in _visible_messages(viewer, space_id)]
        # 日历无 Space 归属：指定 Space 时不混入，避免串空间。
        if not space_id:
            items.extend(_calendar_conflicts(viewer))
        if status == "active":
            items = [i for i in items if i["status"] not in
                     ("archived", "sent")]
        elif status:
            items = [i for i in items if i["status"] == status]
        if category:
            items = [i for i in items if i["category"] == category]
        by_category: Dict[str, int] = {}
        for item in items:
            by_category[item["category"]] = \
                by_category.get(item["category"], 0) + 1
        return {"items": items[:limit], "total": len(items),
                "by_category": by_category}

    @router.post("/run")
    def run_triage(body: Optional[InboxRunBody] = None,
                   viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        """对可见未分诊消息落盘分类；已分诊不覆盖人工改动（幂等）。"""
        from src.ai.inbox_triage import classify_message

        from . import inbox_store

        space_id = body.space_id if body else None
        _validate_space(viewer, space_id)
        triaged = 0
        for entry in _visible_messages(viewer, space_id):
            if isinstance(entry.get("triage"), dict):
                continue
            record = {**classify_message(
                sender=str(entry.get("sender") or ""),
                title=str(entry.get("title") or ""),
                text=str(entry.get("text") or ""),
                channel=str(entry.get("channel") or "")),
                "status": "triaged", "triaged_at": _now(),
                "triaged_by": _principal(viewer)}
            # injection 明细不落盘（只留旗标），避免把指令原文存档扩散。
            record.pop("injection", None)
            if inbox_store.update_external_message(
                    str(entry["id"]), {"triage": record}) is not None:
                triaged += 1
        _audit("inbox.triage.run", _principal(viewer),
               {"triaged": triaged, "space_id": space_id or ""})
        return {"triaged": triaged}

    @router.patch("/{message_id}")
    def patch_triage(message_id: str, body: PatchBody,
                     viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        from src.ai.inbox_triage import CATEGORIES

        from . import inbox_store

        entry = _find(viewer, message_id)
        triage = entry.get("triage") if isinstance(
            entry.get("triage"), dict) else None
        if triage is None:
            raise HTTPException(status_code=409, detail={
                "code": "not_triaged",
                "message": "先运行分诊再改草稿"})
        if triage.get("status") in ("sent", "archived"):
            raise HTTPException(status_code=409, detail={
                "code": "triage_closed",
                "message": "已发送/已归档的分诊不可再改"})
        if body.category is not None and body.category not in CATEGORIES:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_category",
                "message": f"类别只能是 {list(CATEGORIES)}"})
        updated = dict(triage)
        for field in ("draft_reply", "category", "todo"):
            value = getattr(body, field)
            if value is not None:
                updated[field] = value
        updated["edited_at"] = _now()
        updated["edited_by"] = _principal(viewer)
        saved = inbox_store.update_external_message(
            message_id, {"triage": updated})
        if saved is None:
            raise _not_found(message_id)
        _audit("inbox.triage.patch", _principal(viewer),
               {"message_id": message_id,
                "fields": [f for f in ("draft_reply", "category", "todo")
                           if getattr(body, f) is not None]})
        return {"item": _item(saved)}

    @router.post("/{message_id}/archive")
    def archive_triage(message_id: str,
                       viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        from . import inbox_store

        entry = _find(viewer, message_id)
        triage = entry.get("triage") if isinstance(
            entry.get("triage"), dict) else {}
        # 归档是终态处置，不是状态覆盖：已发送不可改写成已归档
        # （与 patch 的 triage_closed 同口径，sent 证据不得丢失）；
        # 已归档重复归档幂等返回，不刷新时间戳。
        if triage.get("status") == "sent":
            raise HTTPException(status_code=409, detail={
                "code": "triage_closed",
                "message": "已发送的分诊不可归档改写"})
        if triage.get("status") == "archived":
            return {"item": _item(entry)}
        # 待批/已批未发时归档 = 放弃发送：旧发送审批必须作废并
        # 清除绑定，否则归档后仍可凭已批单把回复发出去。
        old_id = str(triage.get("approval_id") or "")
        if old_id:
            try:
                from src.workflow.store import get_workflow_store

                get_workflow_store().supersede_approval(
                    old_id, comment="分诊已归档，发送审批作废")
            except Exception:  # noqa: BLE001 - 旧单已终态时无需作废
                pass
        updated = {**triage, "status": "archived", "approval_id": "",
                   "archived_at": _now(),
                   "archived_by": _principal(viewer)}
        saved = inbox_store.update_external_message(
            message_id, {"triage": updated, "read": True})
        if saved is None:
            raise _not_found(message_id)
        _audit("inbox.triage.archive", _principal(viewer),
               {"message_id": message_id})
        return {"item": _item(saved)}

    @router.post("/{message_id}/request-send")
    def request_send(message_id: str,
                     viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        """建发送审批单（绑草稿哈希/收件人/主题）；本步零发送。"""
        from . import inbox_store
        from .decision_approval import create_decision_approval

        entry = _find(viewer, message_id)
        triage = entry.get("triage") if isinstance(
            entry.get("triage"), dict) else None
        if triage is None or triage.get("status") not in (
                "triaged", "awaiting_approval"):
            raise HTTPException(status_code=409, detail={
                "code": "not_sendable",
                "message": "只有已分诊未发送的条目可申请发送审批"})
        if str(entry.get("channel") or "") != "email":
            raise HTTPException(status_code=422, detail={
                "code": "channel_not_sendable",
                "message": "本分诊发送面只发邮件渠道"})
        draft = str(triage.get("draft_reply") or "").strip()
        if not draft:
            raise HTTPException(status_code=422, detail={
                "code": "empty_draft", "message": "草稿为空，不能申请发送"})
        _name, recipient = parseaddr(str(entry.get("sender") or ""))
        subject = str(entry.get("title") or "").strip()
        if not subject.lower().startswith("re:"):
            subject = f"Re: {subject}" if subject else "Re: your message"
        # 收件人/主题（来信标题可带 CRLF）/草稿在建审批单之前过
        # 唯一校验权威：不可发送的回复不建单、不消耗审批。
        from src.integrations.mail_imap import (
            MailError, validate_send_fields)

        try:
            recipient = validate_send_fields(recipient, subject, draft)
        except MailError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_recipient",
                "message": f"回复不可发送：{exc}"}) from exc
        principal = _principal(viewer)
        # 旧单作废（改草稿重申请时旧批准不得再用）。
        old_id = str(triage.get("approval_id") or "")
        if old_id:
            try:
                from src.workflow.store import get_workflow_store

                get_workflow_store().supersede_approval(
                    old_id, comment="分诊草稿更新，旧发送审批作废")
            except Exception:  # noqa: BLE001 - 旧单已终态时无需作废
                pass
        created = create_decision_approval(
            title=f"发送分诊回复：{subject[:80]}",
            operation=OPERATION,
            reason=(f"向 {recipient} 发送已编辑草稿"
                    f"（类别 {triage.get('category')}，"
                    f"要点：{'；'.join(triage.get('points') or [])[:200]}）"),
            submitted_by=principal,
            owner_account_id=principal,
            approvers=[principal],
            space_id=str(entry.get("space_id") or ""),
            extra_inputs={
                "triage_message_id": message_id,
                "draft_sha256": _draft_hash(draft),
                "to": recipient,
                "subject": subject,
            },
        )
        updated = {**triage, "status": "awaiting_approval",
                   "approval_id": created["approval_id"],
                   "draft_sha256": _draft_hash(draft),
                   "send_to": recipient, "send_subject": subject}
        saved = inbox_store.update_external_message(
            message_id, {"triage": updated})
        _audit("inbox.triage.request_send", principal,
               {"message_id": message_id,
                "approval_id": created["approval_id"]})
        return {"approval_id": created["approval_id"],
                "item": _item(saved or entry)}

    @router.post("/{message_id}/send")
    def send_triage(message_id: str, body: Optional[SendBody] = None,
                    viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """批准后发送：消费审批单（一次性）才调 Gmail，零批零发。"""
        from . import inbox_store
        from .decision_approval import TEAM_DEF_ID

        entry = _find(viewer, message_id)
        triage = entry.get("triage") if isinstance(
            entry.get("triage"), dict) else {}
        if triage.get("status") == "sent":
            raise HTTPException(status_code=409, detail={
                "code": "already_sent", "message": "这条回复已经发送过了"})
        if triage.get("status") == "archived":
            # 归档/未申请发送的条目不可发送（归档已作废审批，
            # 此处再守一层，防旧绑定残留绕过）。
            raise HTTPException(status_code=409, detail={
                "code": "not_sendable",
                "message": "已归档的分诊不可发送"})
        approval_id = str((body.approval_id if body else "") or "")
        if not approval_id or approval_id != str(
                triage.get("approval_id") or ""):
            raise HTTPException(status_code=403, detail={
                "code": "approval_required",
                "message": "对外发送恒审批：须带本条已批准的审批单号"})
        draft = str(triage.get("draft_reply") or "").strip()
        if _draft_hash(draft) != str(triage.get("draft_sha256") or ""):
            raise HTTPException(status_code=409, detail={
                "code": "draft_changed_after_approval",
                "message": "草稿在申请审批后被改过，须重新申请审批"})
        from src.workflow.store import get_workflow_store

        store = get_workflow_store()
        approval = store.get_approval(approval_id)
        if approval is None or approval.get("status") != "approved":
            raise HTTPException(status_code=403, detail={
                "code": "approval_required",
                "message": "审批单未批准，未发送"})
        run = store.get_run(str(approval.get("run_id") or "")) or {}
        inputs = run.get("inputs") or {}
        if inputs.get("triage_message_id") != message_id or \
                inputs.get("draft_sha256") != _draft_hash(draft):
            raise HTTPException(status_code=409, detail={
                "code": "approval_binding_mismatch",
                "message": "审批单与本条草稿不绑定，未发送"})
        principal = _principal(viewer)
        consumed = store.consume_approval(
            approval_id, operation=OPERATION, def_id=TEAM_DEF_ID,
            owner_account_id=principal, submitted_by=principal,
            decided_after=0)
        if not consumed:
            raise HTTPException(status_code=403, detail={
                "code": "approval_required",
                "message": "审批单不可消费（已用/绑定不符），未发送"})
        try:
            client = _gmail_client(str(entry.get("space_id") or "") or None)
            receipt = client.send_message(
                str(triage.get("send_to") or ""),
                str(triage.get("send_subject") or "Re: your message"),
                draft)
        except Exception as exc:  # noqa: BLE001 - 如实报失败不假装已发
            failed = {**triage, "status": "triaged",
                      "approval_id": "",
                      "send_error": f"send failed ({type(exc).__name__})"}
            inbox_store.update_external_message(
                message_id, {"triage": failed})
            _audit("inbox.triage.send_failed", principal,
                   {"message_id": message_id,
                    "error": type(exc).__name__})
            raise HTTPException(status_code=502, detail={
                "code": "send_failed",
                "message": "发送失败（审批已消费，须重新申请）"}
            ) from exc
        from src.common.triage_value import judged_receipt

        receipt = judged_receipt(receipt)
        updated = {**triage, "status": "sent", "sent_at": _now(),
                   "sent_by": principal, "send_receipt": receipt,
                   "archived_at": _now()}
        saved = inbox_store.update_external_message(
            message_id, {"triage": updated, "read": True})
        _audit("inbox.triage.sent", principal,
               {"message_id": message_id, "approval_id": approval_id})
        return {"item": _item(saved or entry), "receipt": receipt}

    return router


__all__ = ["OPERATION", "build_router"]
