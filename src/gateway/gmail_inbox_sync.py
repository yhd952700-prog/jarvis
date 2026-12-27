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
from typing import Any, Dict, Optional

from src.common.mail_value import mail_gmail_fields, mail_max_results

logger = logging.getLogger(__name__)

CHANNEL_EMAIL = "email"
SOURCE_GMAIL = "gmail"


def _gmail_record(message: Dict[str, Any], *, space_id: Any = None,
                  owner_account_id: str = "") -> Optional[Dict[str, Any]]:
    # email-check: judged fields only; container/evil/huge shapes
    # never stringify into the stored record, garbage stamps
    # refuse instead of reading global.
    fields = mail_gmail_fields(message, space_id, owner_account_id)
    if fields is None:
        return None
    return {
        **fields,
        "channel": CHANNEL_EMAIL,
        "source": SOURCE_GMAIL,
        "kind": "email",
        "read": False,
        "attachments": __import__(
            "src.gateway.be_suggest_c", fromlist=["email_attachment_meta"]
        ).email_attachment_meta(message),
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
        recent = gmail.list_recent_unread(
            max_results=mail_max_results(max_results))
    except GoogleWorkspaceNotConfiguredError:
        return {"status": "not_connected", "synced": 0, "total": 0}
    except Exception as exc:  # noqa: BLE001 - 同步失败不拖垮调用方
        logger.warning("gmail inbox sync failed: %s",
                       type(exc).__name__)
        return {"status": "error", "synced": 0, "total": 0,
                "error": "gmail sync failed"}
    synced = 0
    total = 0
    for message in recent if isinstance(recent, (list, tuple)) else []:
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
