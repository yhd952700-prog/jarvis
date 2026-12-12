"""工单存储与状态机（E20）。

状态：open → in_progress → closed；open 可直接 closed。
closed 是终态：任何再转移（重开/改状态）都是非法状态，抛
``InvalidTicketTransition``，端点层转 409。未知状态值同样非法。

存储：数据目录单个 JSON 文件（临时文件 + os.replace 原子写，
与 brand workspace_settings 同一套小 JSON 机制），环境变量
``JARVIS_SUPPORT_TICKETS_FILE`` 可覆盖路径供测试隔离。
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

TICKETS_ENV = "JARVIS_SUPPORT_TICKETS_FILE"
STATUSES = ("open", "in_progress", "closed")
_TRANSITIONS: Dict[str, tuple] = {
    "open": ("in_progress", "closed"),
    "in_progress": ("closed",),
    "closed": (),
}

_lock = threading.Lock()


class InvalidTicketTransition(ValueError):
    """非法工单状态转移（含未知状态值、关闭后重开）。"""


class TicketNotFound(KeyError):
    """工单不存在。"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _store_path() -> Path:
    override = os.environ.get(TICKETS_ENV, "").strip()
    if override:
        return Path(override)
    from src.common.data_paths import resolve_store_path

    return Path(
        resolve_store_path(
            "support_tickets.json",
            os.path.join("data", "support_tickets.json"),
            env_var=TICKETS_ENV,
        )
    )


def _load() -> List[Dict[str, Any]]:
    try:
        data = json.loads(_store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


def _save(tickets: List[Dict[str, Any]]) -> None:
    from src.common.atomic_write import atomic_write_text

    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        str(path), json.dumps(tickets, ensure_ascii=False, indent=2, sort_keys=True)
    )


def create_ticket(
    *,
    subject: str,
    body: str = "",
    category: str = "feedback",
    reporter: Optional[str] = None,
) -> Dict[str, Any]:
    subject = " ".join(str(subject).split()).strip()
    if not subject:
        raise ValueError("工单标题不能为空")
    ticket = {
        "id": str(uuid4()),
        "subject": subject[:200],
        "body": str(body or "")[:8000],
        "category": str(category or "feedback")[:64],
        "reporter": reporter,
        "status": "open",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "closed_at": None,
        "history": [{"status": "open", "at": _now_iso()}],
    }
    with _lock:
        tickets = _load()
        tickets.append(ticket)
        _save(tickets)
    return ticket


def list_tickets(status: Optional[str] = None) -> List[Dict[str, Any]]:
    if status is not None and status not in STATUSES:
        raise InvalidTicketTransition(f"未知工单状态：{status}")
    tickets = _load()
    if status:
        tickets = [t for t in tickets if t.get("status") == status]
    return sorted(tickets, key=lambda t: str(t.get("created_at") or ""), reverse=True)


def get_ticket(ticket_id: str) -> Dict[str, Any]:
    for ticket in _load():
        if ticket.get("id") == ticket_id:
            return ticket
    raise TicketNotFound(ticket_id)


def transition_ticket(ticket_id: str, new_status: str) -> Dict[str, Any]:
    if new_status not in STATUSES:
        raise InvalidTicketTransition(f"未知工单状态：{new_status}")
    with _lock:
        tickets = _load()
        for ticket in tickets:
            if ticket.get("id") != ticket_id:
                continue
            current = str(ticket.get("status") or "open")
            if new_status not in _TRANSITIONS.get(current, ()):
                raise InvalidTicketTransition(
                    f"工单状态不能从 {current} 转到 {new_status}"
                )
            ticket["status"] = new_status
            ticket["updated_at"] = _now_iso()
            if new_status == "closed":
                ticket["closed_at"] = _now_iso()
            ticket.setdefault("history", []).append(
                {"status": new_status, "at": _now_iso()}
            )
            _save(tickets)
            return ticket
    raise TicketNotFound(ticket_id)
