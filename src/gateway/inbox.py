"""统一收件箱 HTTP 接口（``/v1/inbox*``）。

只做**入站消息的统一只读聚合 + 标已读**，不改任何已有模块、不接管
审批（审批仍走 ``/v1/approvals``，待确认走 ``/v1/approvals-center``；旧 a3m ``/v1/a3m/inbox`` 已于 legacy 批5 删除），
挂载由收口员做（本模块只提供 ``build_router``）。

消息来源对照（实测，非编造）：
* ``a2a_state.json`` 的 ``notifications``（``src/gateway/a2a.py`` 的
  ``push_notice`` 写入，字段 id/kind/title/body/owner/created_at/acked）：
  系统内通知，存储本身**没有 channel 字段**，故 channel 标为 ``"a2a"``
  （内部通知渠道），source 为 ``"notification"``；已读即 ``acked``，
  标已读走既有 ``a2a.ack_notice`` 写回。
* 同一状态文件的 ``pending_confirmations``（``src/gateway/a3m.py`` 的
  ``record_pending_confirmation`` 写入，字段 id/source_account_id/
  source_account_name/bot_name/kind/title/detail/status/created_at）：
  待确认条目，同样**没有 channel 字段**，channel 标为 ``"a2a"``，
  source 为 ``"pending_confirmation"``；标已读**绝不改 status**（改
  status 等于替人表态），只把 id 记进同一状态文件的 ``inbox_read``
  列表（本模块自有键）。
* Telegram / WhatsApp 入站：``src/ai/channels.py`` 的 ``InboundMessage``
  （channel 字段确为 ``"telegram"`` / ``"whatsapp"``）经
  ``deliver_inbound`` 持久化进 ``inbox_store``（``<data>/
  inbox_external.json``，见 ``src/gateway/inbox_store.py``），按外部
  消息 id 去重；本模块在 ``_collect_messages`` 里按同一归一化形状
  合并，channel 为 ``"telegram"`` / ``"whatsapp"``，source 为
  ``"inbound"``。标已读只翻该存储的 ``read`` 位。
* Email 入站：``src/gateway/gmail_inbox_sync.py`` 的 ``sync_gmail_inbox``
  只在连接中心 gmail 已接通时拉取未读邮件（Step-1 ``GmailClient``），
  以 ``channel="email"`` / ``source="gmail"`` / ``id="gmail:<id>"`` 存进
  同一份外部存储；未接通时静默 no-op，不编条目。触发：
  ``POST /v1/inbox/sync/gmail``。

找不到消息一律 404；某来源无消息时返回空列表，绝不编造来源。
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from src.common.query_value import query_offset

logger = logging.getLogger(__name__)

# a2a 通知本身没有 channel 字段：channel 标 "a2a" 是存储来源的诚实标注，
# 不是外部渠道；绝不能标成 telegram/whatsapp/email。
CHANNEL_A2A = "a2a"
SOURCE_NOTIFICATION = "notification"
SOURCE_CONFIRMATION = "pending_confirmation"
# 外部入站（inbox_store）的 source：渠道消息为 "inbound"，Gmail 为 "gmail"。
SOURCE_INBOUND = "inbound"
SOURCE_GMAIL = "gmail"
# _find_raw 给外部消息的来源标记（与上面两个 source 值不同层：这是“哪类
# 存储”，不是 feed 里的 source 字段）。
SOURCE_EXTERNAL = "external"
# feed 实际产生的 channel/source 词表（vocabulary-check）：未知过滤
# 此前静默空列表，与"真没有消息"不可分。判定走 filter_value.enum_filter。
INBOX_CHANNELS = (CHANNEL_A2A, "telegram", "whatsapp", "email")
INBOX_SOURCES = (SOURCE_NOTIFICATION, SOURCE_CONFIRMATION,
                 SOURCE_INBOUND, SOURCE_GMAIL)

# 待确认条目的已读键（与 a2a 状态文件同一份；只记 id，不改 status）。
_INBOX_READ_KEY = "inbox_read"
_SNIPPET_MAX_LEN = 200
_DEFAULT_LIMIT = 50
_MAX_LIMIT = 200


def _snippet(text: Any, limit: int = _SNIPPET_MAX_LEN) -> str:
    from src.common.inbox_value import inbox_text_or_empty

    clean = " ".join(inbox_text_or_empty(text).split())
    if len(clean) > limit:
        return clean[:limit] + "…"
    return clean


def _load_state() -> Dict[str, Any]:
    from . import a2a

    return a2a.load_state()


def _save_state(state: Dict[str, Any]) -> None:
    from . import a2a

    a2a.save_state(state)


def _read_confirmation_ids(state: Dict[str, Any]) -> set:
    from src.common.inbox_value import inbox_id_or_none

    if type(state) is not dict:
        return set()
    raw = state.get(_INBOX_READ_KEY)
    if type(raw) is not list:
        return set()
    return {i for i in (inbox_id_or_none(v) for v in raw[:10000]) if i}


def _real_viewer(viewer: Any):
    """真实请求视角（GoalViewer）；内部/无鉴权调用为 None 不收敛，
    与 tasks/goals 旧口径一致。HTTP 生产面永远注入真实 viewer。"""
    try:
        from .ai_management import _as_viewer
        return _as_viewer(viewer)
    except Exception:  # noqa: BLE001 - 取不到视角按内部调用
        return None


def _member_space_ids(real: Any) -> set:
    if real is None or getattr(real, "is_root", False) is True:
        return set()
    try:
        from src.common.inbox_value import inbox_label_or_empty
        from ..company_space import get_company_space_store

        principal = inbox_label_or_empty(getattr(real, "principal", None))
        if not principal:
            return set()
        return {s for s in (inbox_label_or_empty(m.get("space_id"))
                            for m in get_company_space_store()
                            .list_memberships(principal)
                            if type(m) is dict) if s}
    except Exception:  # noqa: BLE001 - 判定故障 fail-closed
        return set()


def _visible(real: Any, member_spaces: set, *, owner: str = "",
             space_id: str = "",
             ownerless_root_only: bool = False) -> bool:
    """收件箱条目可见性（backend-five10）：显式 owner 按 viewer 子树
    口径（sees），条目 Space 非空时非 root 须本人 membership——
    owner 命中不绕 Space 门（审批五六同口径）。无 owner/无 Space
    的老条目按 global_legacy 全局可见，不伪造归属；通知例外：
    无主通知只归 root/standalone（与 a2a.list_notices 同口径，
    不再全员共享）。"""
    if real is None:
        return True
    if not owner and ownerless_root_only and not (
            getattr(real, "is_root", False) is True
            or getattr(real, "standalone", False) is True):
        return False
    if owner:
        try:
            seen = real.sees({"owner_account_id": owner})
        except Exception:  # noqa: BLE001 - 判定故障 fail-closed
            return False
        if seen is not True:
            return False
    if space_id and getattr(real, "is_root", False) is not True \
            and space_id not in member_spaces:
        return False
    return True


def _bot_space(bot_id: str) -> str:
    if not bot_id:
        return ""
    try:
        from ..company_space import get_company_space_store
        from src.common.inbox_value import inbox_label_or_empty

        binding = get_company_space_store().bot_binding(bot_id)
        return inbox_label_or_empty(
            binding.get("space_id")) if type(binding) is dict else ""
    except Exception:  # noqa: BLE001
        return ""


def _collect_messages(viewer: Any = None,
                      space_filter: Optional[str] = None
                      ) -> List[Dict[str, Any]]:
    """聚合持久化入站来源，归一化后按 created_at 倒序。

    viewer 给定时按归属/Space 收敛（见 _visible）；space_filter
    非 None 时只留该 Space 与 global 条目（"" 只留 global）。
    """
    state = _load_state()
    read_confirmations = _read_confirmation_ids(state)
    real = _real_viewer(viewer)
    member_spaces = _member_space_ids(real)
    items: List[Dict[str, Any]] = []

    def _keep(owner: str = "", space_id: str = "",
              ownerless_root_only: bool = False) -> bool:
        if not _visible(real, member_spaces, owner=owner,
                        space_id=space_id,
                        ownerless_root_only=ownerless_root_only):
            return False
        if space_filter is None:
            return True
        if space_filter == "":
            return not space_id
        return not space_id or space_id == space_filter

    from src.common.inbox_value import (
        inbox_created_or_none, inbox_id_or_none, inbox_label_or_empty,
        inbox_text_or_empty)
    from src.common.notify_value import notice_acked

    if type(state) is not dict:
        state = {}
    notices = state.get("notifications")
    for notice in notices[:10000] if type(notices) is list else []:
        if type(notice) is not dict:
            continue
        notice_id = inbox_id_or_none(notice.get("id"))
        if notice_id is None:
            continue
        owner = inbox_label_or_empty(notice.get("owner"))
        if not _keep(owner=owner,
                     space_id=_bot_space(
                         inbox_label_or_empty(notice.get("bot_id"))),
                     ownerless_root_only=True):
            continue
        body = inbox_text_or_empty(notice.get("body"))
        title = inbox_label_or_empty(notice.get("title"), 998)
        items.append({
            "id": notice_id,
            "channel": CHANNEL_A2A,
            "source": SOURCE_NOTIFICATION,
            "kind": inbox_label_or_empty(notice.get("kind"), 128),
            "title": title,
            "sender": owner,
            "snippet": _snippet(body or title),
            "created_at": inbox_created_or_none(notice.get("created_at")),
            "read": notice_acked(notice.get("acked")),
        })

    pending = state.get("pending_confirmations")
    for entry in pending[:10000] if type(pending) is list else []:
        if type(entry) is not dict:
            continue
        entry_id = inbox_id_or_none(entry.get("id"))
        if entry_id is None:
            continue
        owner = inbox_label_or_empty(entry.get("source_account_id"))
        if not _keep(owner=owner):
            continue
        detail = inbox_text_or_empty(entry.get("detail"))
        title = inbox_label_or_empty(entry.get("title"), 998)
        sender = owner
        bot_name = inbox_label_or_empty(entry.get("bot_name"))
        if bot_name and bot_name != sender:
            sender = f"{sender} ({bot_name})" if sender else bot_name
        items.append({
            "id": entry_id,
            "channel": CHANNEL_A2A,
            "source": SOURCE_CONFIRMATION,
            "kind": inbox_label_or_empty(entry.get("kind"), 128),
            "title": title,
            "sender": sender,
            "snippet": _snippet(detail or title),
            "created_at": inbox_created_or_none(entry.get("created_at")),
            "read": entry_id in read_confirmations,
        })

    # 外部入站（B14）：Telegram / WhatsApp / Email，持久化在 inbox_store。
    # 无消息时不补任何条目；channel / source 一律取存储里的实值。
    from . import inbox_store

    from src.common.inbox_value import clean_external_row

    for raw_entry in inbox_store.load_external_messages():
        entry = clean_external_row(raw_entry)
        if entry is None:
            continue
        if not _keep(owner=entry.get("owner_account_id", ""),
                     space_id=entry.get("space_id", "")):
            continue
        sender = entry["sender"] or entry.get("source_account", "")
        items.append({
            "id": entry["id"],
            "channel": entry["channel"],
            "source": entry["source"],
            "kind": entry["kind"],
            "title": entry["title"],
            "sender": sender,
            "snippet": _snippet(entry["text"] or entry["title"]),
            "created_at": entry["created_at"],
            "read": entry["read"],
        })

    items.sort(key=lambda item: str(item.get("created_at") or ""),
               reverse=True)
    return items


def _find_raw(message_id: str) -> Optional[str]:
    """在持久化来源里找一条消息，返回其 source；找不到返回 None。"""
    from src.common.inbox_value import inbox_id_or_none

    target = inbox_id_or_none(message_id)
    if target is None:
        return None
    state = _load_state()
    if type(state) is not dict:
        state = {}
    for key, source in (("notifications", SOURCE_NOTIFICATION),
                        ("pending_confirmations", SOURCE_CONFIRMATION)):
        rows = state.get(key)
        for entry in rows[:10000] if type(rows) is list else []:
            if type(entry) is dict \
                    and inbox_id_or_none(entry.get("id")) == target:
                return source
    from . import inbox_store

    for entry in inbox_store.load_external_messages():
        if type(entry) is dict and entry.get("id") == target:
            return SOURCE_EXTERNAL
    return None


def _not_found(message_id: str) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={"code": "inbox_message_not_found",
                "message": f"消息不存在：{message_id[:512]}"},
    )


def _validate_space_filter(viewer: Any, space_id: Optional[str]) -> None:
    """自报 Space 上下文服务端验 membership；非成员中性 404。"""
    real = _real_viewer(viewer)
    if real is None or not space_id:
        return
    from .space_guard import effective_space_scope
    effective_space_scope(real, space_id)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/inbox", tags=["inbox"])

    @router.get("/messages")
    def list_messages(
        viewer: Any = Depends(dependency),
        channel: Optional[str] = Query(default=None),
        source: Optional[str] = Query(default=None),
        space_id: Optional[str] = Query(default=None, max_length=200),
        limit: int = Query(default=_DEFAULT_LIMIT, ge=1, le=_MAX_LIMIT),
        offset: int = Query(default=0, ge=0),
    ) -> Dict[str, Any]:
        """统一入站消息列表：按 channel / source 过滤，limit/offset 分页。

        无消息时返回空列表，不编造。total 是过滤后、分页前的总数。
        """
        offset = query_offset(offset)
        _validate_space_filter(viewer, space_id)
        from src.common.filter_value import enum_filter

        try:
            channel = enum_filter(channel, INBOX_CHANNELS)
            source = enum_filter(source, INBOX_SOURCES)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_filter", "message": str(exc)}) from exc
        items = _collect_messages(viewer, space_filter=space_id)
        if channel is not None:
            items = [item for item in items
                     if str(item["channel"]).casefold() == channel]
        if source is not None:
            items = [item for item in items
                     if str(item["source"]).casefold() == source]
        total = len(items)
        page = items[offset:offset + limit]
        return {"messages": page, "total": total, "limit": limit, "offset": offset}

    @router.post("/messages/{message_id}/read")
    def mark_read(
        message_id: str, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """标已读：通知走 a2a.ack_notice（acked 写回）；待确认只记 inbox_read，
        绝不改其 status；外部消息只翻 inbox_store 的 read 位。找不到的
        消息一律 404。"""
        visible = next(
            (item for item in _collect_messages(viewer)
             if item["id"] == message_id), None)
        if visible is None:
            # 不可见与不存在同形 404，绝不先改已读再拒绝。
            raise _not_found(message_id)
        found = _find_raw(message_id)
        if found is None:
            raise _not_found(message_id)
        if found == SOURCE_NOTIFICATION:
            from . import a2a

            if not a2a.ack_notice(message_id):
                raise _not_found(message_id)
        elif found == SOURCE_EXTERNAL:
            from . import inbox_store

            if not inbox_store.mark_external_read(message_id):
                raise _not_found(message_id)
        else:
            state = _load_state()
            read_ids = _read_confirmation_ids(state)
            if message_id not in read_ids:
                stored = state.setdefault(_INBOX_READ_KEY, [])
                if isinstance(stored, list):
                    stored.append(message_id)
                else:  # 损坏的旧值：不猜，直接重建为列表
                    state[_INBOX_READ_KEY] = [message_id]
                _save_state(state)
        message = next(
            (item for item in _collect_messages(viewer)
             if item["id"] == message_id),
            None,
        )
        if message is None:  # pragma: no cover - 写回成功后不应找不到
            raise _not_found(message_id)
        return {"message": message}

    @router.post("/sync/gmail")
    def sync_gmail(
        viewer: Any = Depends(dependency),
        space_id: Optional[str] = Query(default=None, max_length=200),
    ) -> Dict[str, Any]:
        """手动触发一次 Gmail 同步（B14）。

        未接通 Gmail 时返回 ``{"status": "not_connected", "synced": 0}``
       （静默 no-op，不编条目）；已接通时拉取未读邮件进外部存储并
        返回同步数。同步本身不抛错，拉取失败返回 ``status="error"``。
        """
        from .gmail_inbox_sync import sync_gmail_inbox

        real = _real_viewer(viewer)
        if real is None:
            return sync_gmail_inbox()
        # Space 门与 connections gmail 同口径：带 space_id 验
        # membership（非成员中性 404 零调用），成员省略只见
        # global 条目，绑 Space 条目不得经收件箱同步旁路借用。
        from .space_guard import effective_space_scope
        eff = effective_space_scope(real, space_id)
        return sync_gmail_inbox(space_id=eff,
                                owner_account_id=real.principal)

    @router.get("/summary")
    def inbox_summary(
        viewer: Any = Depends(dependency),
        space_id: Optional[str] = Query(default=None, max_length=200),
    ) -> Dict[str, Any]:
        """按渠道计数 + 未读总数（只计调用者可见条目）。"""
        _validate_space_filter(viewer, space_id)
        items = _collect_messages(viewer, space_filter=space_id)
        by_channel: Dict[str, Dict[str, int]] = {}
        by_source: Dict[str, Dict[str, int]] = {}
        for item in items:
            for bucket, key in ((by_channel, item["channel"]), (by_source, item["source"])):
                entry = bucket.setdefault(key, {"total": 0, "unread": 0})
                entry["total"] += 1
                if not item["read"]:
                    entry["unread"] += 1
        unread = sum(1 for item in items if not item["read"])
        return {
            "by_channel": by_channel,
            "by_source": by_source,
            "total": len(items),
            "unread": unread,
        }

    return router
