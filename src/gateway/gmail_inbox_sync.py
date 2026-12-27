"""Gmail → 统一收件箱同步 worker（B14）。

轻量拉取：只读 Gmail 未读邮件（``GmailClient.list_recent_unread``，
Step-1 既有客户端），逐封以 ``channel="email"`` / ``source="gmail"``
持久化进 ``inbox_store``（按 ``gmail:<id>`` 去重，已同步过的不重复写）。

接通判定只认连接中心（``is_google_configured``：连接中心 gmail 已连接，
或后备环境变量 ``JARVIS_GOOGLE_ACCESS_TOKEN``）：**未接通时静默 no-op**，
返回 ``{"status": "not_connected", "synced": 0}``，不抛错、不写假条目、
不记假同步。本模块不新增任何 Gmail OAuth 流程、不存任何 token。

触发：``POST /v1/inbox/sync/gmail``（见 ``src/gateway/inbox.py``）
手动触发；不挂常驻轮询、不在读列表时联网。
"""

from __future__ import annotations

import logging
from datetime import timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

CHANNEL_EMAIL = "email"
SOURCE_GMAIL = "gmail"


def _to_iso(value: Any) -> Any:
    """Gmail 的 Date 头（RFC 2822）转 ISO 8601；转不了原样返回。"""
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return raw
    if parsed is None:
        return raw
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.isoformat()


def _gmail_record(message: Dict[str, Any], *, space_id: Any = None,
                  owner_account_id: str = "") -> Optional[Dict[str, Any]]:
    gmail_id = str(message.get("id") or "").strip()
    if not gmail_id:
        return None
    sender = str(message.get("from") or "")
    subject = str(message.get("subject") or "")
    return {
        "id": f"gmail:{gmail_id}",
        "channel": CHANNEL_EMAIL,
        "source": SOURCE_GMAIL,
        "kind": "email",
        "title": subject,
        "sender": sender,
        "text": str(message.get("snippet") or ""),
        "created_at": _to_iso(message.get("date")),
        "read": False,
        "source_account": sender,
        "attachments": __import__(
            "src.gateway.be_suggest_c", fromlist=["email_attachment_meta"]
        ).email_attachment_meta(message),
        # 归属戳（backend-five10）：同步者 + 生效 Space，收件箱按此
        # 过滤；无戳老条目按 global_legacy 口径，不伪造归属。
        **({"space_id": str(space_id)} if space_id else {}),
        **({"owner_account_id": owner_account_id}
           if owner_account_id else {}),
    }


def sync_gmail_inbox(
    *,
    client: Any = None,
    center: Any = None,
    max_results: int = 10,
    space_id: Any = None,
    owner_account_id: str = "",
) -> Dict[str, Any]:
    """同步一次 Gmail 未读邮件进收件箱外部存储。

    ``client`` / ``center`` 供测试注入；不传时走默认连接中心 +
    ``GmailClient`` 生产路径。未接通返回 ``not_connected``（静默 no-op）；
    已接通但拉取失败返回 ``error``（不抛、不写假条目）。
    """
    from src.integrations.google_workspace import (
        GmailClient,
        GoogleWorkspaceNotConfiguredError,
        is_google_configured,
    )
    from . import inbox_store

    if not is_google_configured(center, space_id=space_id):
        return {"status": "not_connected", "synced": 0, "total": 0}
    try:
        gmail = client if client is not None else GmailClient(
            center=center, space_id=space_id)
        recent = gmail.list_recent_unread(max_results=max_results)
    except GoogleWorkspaceNotConfiguredError:
        return {"status": "not_connected", "synced": 0, "total": 0}
    except Exception as exc:  # noqa: BLE001 - 同步失败不拖垮调用方
        logger.warning("gmail inbox sync failed: %s", exc)
        return {"status": "error", "synced": 0, "total": 0, "error": str(exc)[:200]}
    synced = 0
    total = 0
    for message in recent or []:
        if not isinstance(message, dict):
            continue
        record = _gmail_record(message, space_id=space_id,
                               owner_account_id=owner_account_id)
        if record is None:
            continue
        total += 1
        if inbox_store.persist_external_message(record):
            synced += 1
    return {"status": "ok", "synced": synced, "total": total}
