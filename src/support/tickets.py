"""工单存储与状态机（E20）。

状态：open → in_progress → closed；open 可直接 closed。
closed 是终态：任何再转移（重开/改状态）都是非法状态，抛
``InvalidTicketTransition``，端点层转 409。未知状态值同样非法。

判定唯一权威是双引擎 TS 核心
``sidecar/src/support-ticket.ts``（IPC ``support.ticket``，
global_legacy 桶，第四十九批 A）；本模块只是适配层，不再
保留 Python 判定副本——create 校验/截断上限/默认 category/
初始状态、list 状态校验/过滤/排序、transition 转移表全归
TS。subject/body/category/reporter 文本、票 id 与路径不进
IPC，只有空布尔、状态枚举值与 created_at 字符串排序 rank
进。核心不可用时调用抛错 fail-closed，绝不回落本地判定
编造工单结论。

存储：数据目录单个 JSON 文件（临时文件 + os.replace 原子写，
与 brand workspace_settings 同一套小 JSON 机制），环境变量
``JARVIS_SUPPORT_TICKETS_FILE`` 可覆盖路径供测试隔离。
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4
from src._time import utc_now_iso_aware as _now_iso

TICKETS_ENV = "JARVIS_SUPPORT_TICKETS_FILE"
STATUSES = ("open", "in_progress", "closed")

_lock = threading.Lock()


class InvalidTicketTransition(ValueError):
    """非法工单状态转移（含未知状态值、关闭后重开）。"""


class TicketNotFound(KeyError):
    """工单不存在。"""


def _call(method: str, params: Dict[str, Any]) -> Any:
    from src.dual_engine import support_ticket as contract

    return contract.default_client().call(
        method, contract.GLOBAL_SPACE, params)


def _store_path() -> Path:
    override = os.environ.get(TICKETS_ENV, "").strip()
    if override:
        return Path(override)
    from src.common.data_paths import data_store_path

    return Path(
        data_store_path("support_tickets.json", env_var=TICKETS_ENV)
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
    verdict = _call("create", {
        "subject_empty": not subject,
        "category_empty": not category,
    })
    if not verdict.get("valid"):
        raise ValueError("工单标题不能为空")
    category_text = (
        str(verdict["default_category"])
        if verdict.get("use_default_category") else str(category))
    ticket = {
        "id": str(uuid4()),
        "subject": subject[:int(verdict["subject_cap"])],
        "body": str(body or "")[:int(verdict["body_cap"])],
        "category": category_text[:int(verdict["category_cap"])],
        "reporter": reporter,
        "status": str(verdict["initial_status"]),
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "closed_at": None,
        "history": [{"status": str(verdict["initial_status"]),
                     "at": _now_iso()}],
    }
    with _lock:
        tickets = _load()
        tickets.append(ticket)
        _save(tickets)
    return ticket


def list_tickets(status: Optional[str] = None) -> List[Dict[str, Any]]:
    tickets = _load()
    texts = [str(t.get("created_at") or "") for t in tickets]
    ranks = {text: rank for rank, text in enumerate(sorted(set(texts)))}
    verdict = _call("list", {
        "has_filter": status is not None,
        "status": status if isinstance(status, str) else None,
        "items": [
            {
                "status": (t.get("status")
                           if isinstance(t.get("status"), str) else None),
                "created_rank": ranks[texts[index]],
            }
            for index, t in enumerate(tickets)
        ],
    })
    if not verdict.get("valid"):
        raise InvalidTicketTransition(f"未知工单状态：{status}")
    return [tickets[index] for index in verdict["order"]]


def get_ticket(ticket_id: str) -> Dict[str, Any]:
    for ticket in _load():
        if ticket.get("id") == ticket_id:
            return ticket
    raise TicketNotFound(ticket_id)


def transition_ticket(ticket_id: str, new_status: str) -> Dict[str, Any]:
    # Unknown new status is refused before the ticket lookup
    # (deleted Python order, preserved by the TS verdict).
    verdict = _call("check_status", {
        "status": new_status if isinstance(new_status, str) else None,
    })
    if not verdict.get("valid"):
        raise InvalidTicketTransition(f"未知工单状态：{new_status}")
    with _lock:
        tickets = _load()
        for ticket in tickets:
            if ticket.get("id") != ticket_id:
                continue
            current = str(ticket.get("status") or "open")
            verdict = _call("transition", {
                "current": current,
                "new_status": new_status,
            })
            if not verdict.get("valid"):
                raise InvalidTicketTransition(
                    f"工单状态不能从 {current} 转到 {new_status}"
                )
            ticket["status"] = str(verdict["status"])
            ticket["updated_at"] = _now_iso()
            if verdict.get("set_closed"):
                ticket["closed_at"] = _now_iso()
            ticket.setdefault("history", []).append(
                {"status": str(verdict["status"]), "at": _now_iso()}
            )
            _save(tickets)
            return ticket
    raise TicketNotFound(ticket_id)
