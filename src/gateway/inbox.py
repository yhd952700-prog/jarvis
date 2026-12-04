"""统一收件箱 HTTP 接口（``/v1/inbox*``）。

只做**入站消息的统一只读聚合 + 标已读**，不改任何已有模块、不接管
审批（审批仍走 ``/v1/approvals``，待确认仍走 a3m ``/v1/a3m/inbox``），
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

# 待确认条目的已读键（与 a2a 状态文件同一份；只记 id，不改 status）。
_INBOX_READ_KEY = "inbox_read"
_SNIPPET_MAX_LEN = 200
_DEFAULT_LIMIT = 50
_MAX_LIMIT = 200


def _snippet(text: Any, limit: int = _SNIPPET_MAX_LEN) -> str:
    clean = " ".join(str(text or "").split())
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
    raw = state.get(_INBOX_READ_KEY) or []
    if not isinstance(raw, list):
        return set()
    return {str(item) for item in raw if str(item or "").strip()}


def _collect_messages() -> List[Dict[str, Any]]:
    """聚合全部持久化入站来源，归一化后按 created_at 倒序。"""
    state = _load_state()
    read_confirmations = _read_confirmation_ids(state)
    items: List[Dict[str, Any]] = []

    for notice in state.get("notifications", []) or []:
        if not isinstance(notice, dict):
            continue
        notice_id = str(notice.get("id") or "")
        if not notice_id:
            continue
        body = str(notice.get("body") or "")
        title = str(notice.get("title") or "")
        items.append({
            "id": notice_id,
            "channel": CHANNEL_A2A,
            "source": SOURCE_NOTIFICATION,
            "kind": str(notice.get("kind") or ""),
            "title": title,
            "sender": str(notice.get("owner") or ""),
            "snippet": _snippet(body or title),
            "created_at": notice.get("created_at"),
            "read": bool(notice.get("acked")),
        })

    for entry in state.get("pending_confirmations", []) or []:
        if not isinstance(entry, dict):
            continue
        entry_id = str(entry.get("id") or "")
        if not entry_id:
            continue
        detail = str(entry.get("detail") or "")
        title = str(entry.get("title") or "")
        sender = str(entry.get("source_account_id") or "")
        bot_name = str(entry.get("bot_name") or "")
        if bot_name and bot_name != sender:
            sender = f"{sender} ({bot_name})" if sender else bot_name
        items.append({
            "id": entry_id,
            "channel": CHANNEL_A2A,
            "source": SOURCE_CONFIRMATION,
            "kind": str(entry.get("kind") or ""),
            "title": title,
            "sender": sender,
            "snippet": _snippet(detail or title),
            "created_at": entry.get("created_at"),
            "read": entry_id in read_confirmations,
        })

    # 外部入站（B14）：Telegram / WhatsApp / Email，持久化在 inbox_store。
    # 无消息时不补任何条目；channel / source 一律取存储里的实值。
    from . import inbox_store

    for entry in inbox_store.load_external_messages():
        entry_id = str(entry.get("id") or "")
        if not entry_id:
            continue
        channel = str(entry.get("channel") or "")
        if not channel:
            continue
        text = str(entry.get("text") or "")
        title = str(entry.get("title") or "")
        sender = str(entry.get("sender") or "") or str(entry.get("source_account") or "")
        items.append({
            "id": entry_id,
            "channel": channel,
            "source": str(entry.get("source") or SOURCE_INBOUND),
            "kind": str(entry.get("kind") or "message"),
            "title": title,
            "sender": sender,
            "snippet": _snippet(text or title),
            "created_at": entry.get("created_at"),
            "read": bool(entry.get("read")),
        })

    items.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
    return items


def _find_raw(message_id: str) -> Optional[str]:
    """在持久化来源里找一条消息，返回其 source；找不到返回 None。"""
    state = _load_state()
    for notice in state.get("notifications", []) or []:
        if isinstance(notice, dict) and str(notice.get("id") or "") == message_id:
            return SOURCE_NOTIFICATION
    for entry in state.get("pending_confirmations", []) or []:
        if isinstance(entry, dict) and str(entry.get("id") or "") == message_id:
            return SOURCE_CONFIRMATION
    from . import inbox_store

    for entry in inbox_store.load_external_messages():
        if isinstance(entry, dict) and str(entry.get("id") or "") == message_id:
            return SOURCE_EXTERNAL
    return None


def _not_found(message_id: str) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={"code": "inbox_message_not_found", "message": f"消息不存在：{message_id}"},
    )


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/inbox", tags=["inbox"])

    @router.get("/messages")
    def list_messages(
        viewer: Any = Depends(dependency),
        channel: Optional[str] = Query(default=None),
        source: Optional[str] = Query(default=None),
        limit: int = Query(default=_DEFAULT_LIMIT, ge=1, le=_MAX_LIMIT),
        offset: int = Query(default=0, ge=0),
    ) -> Dict[str, Any]:
        """统一入站消息列表：按 channel / source 过滤，limit/offset 分页。

        无消息时返回空列表，不编造。total 是过滤后、分页前的总数。
        """
        items = _collect_messages()
        if channel is not None:
            items = [item for item in items if item["channel"] == channel]
        if source is not None:
            items = [item for item in items if item["source"] == source]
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
            (item for item in _collect_messages() if item["id"] == message_id),
            None,
        )
        if message is None:  # pragma: no cover - 写回成功后不应找不到
            raise _not_found(message_id)
        return {"message": message}

    @router.post("/sync/gmail")
    def sync_gmail(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """手动触发一次 Gmail 同步（B14）。

        未接通 Gmail 时返回 ``{"status": "not_connected", "synced": 0}``
       （静默 no-op，不编条目）；已接通时拉取未读邮件进外部存储并
        返回同步数。同步本身不抛错，拉取失败返回 ``status="error"``。
        """
        from .gmail_inbox_sync import sync_gmail_inbox

        return sync_gmail_inbox()

    @router.get("/summary")
    def inbox_summary(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """按渠道计数 + 未读总数。"""
        items = _collect_messages()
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
