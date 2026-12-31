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
from src.common.atomic_write import load_json_file

import json
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4
from src._time import utc_now_iso_aware as _now_iso
from src.common.ticket_value import (
    STATUSES,
    ticket_cap_or_none,
    ticket_row_or_none,
    ticket_rows,
    ticket_text_or_none,
    ticket_verdict_or_none,
)

TICKETS_ENV = "JARVIS_SUPPORT_TICKETS_FILE"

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


_MAX_STORE_BYTES = 16 * 1024 * 1024


def _load_raw() -> Optional[List[Any]]:
    """Bounded raw stock rows; None when unreadable/oversized.

    ticket-check: the store file was read unbounded. Reads
    clean rows; writes preserve raw stock rows untouched
    (bad rows are never deleted by this batch)."""
    path = _store_path()
    try:
        if path.stat().st_size > _MAX_STORE_BYTES:
            return None
        data = load_json_file(path)
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


def _load() -> List[Dict[str, Any]]:
    return ticket_rows(_load_raw() or [])


def _save(tickets: List[Any]) -> None:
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
    # ticket-check: container subject/body/category stringified
    # (secret included) into the store and a container/huge
    # reporter rode. Garbage shapes refuse neutrally, no echo.
    if not isinstance(subject, str) or len(subject) > 10000:
        raise ValueError("工单标题不能为空")
    subject = " ".join(subject.split()).strip()
    if subject and ticket_text_or_none(subject, 10000) is None:
        raise ValueError("工单标题不能为空")
    if body is None:
        body = ""
    if not isinstance(body, str) or len(body) > 100000 or (
            body and ticket_text_or_none(
                body, 100000, multiline=True) is None):
        raise ValueError("工单内容不合法")
    if not isinstance(category, str) or len(category) > 1000 or (
            category and ticket_text_or_none(category, 1000) is None):
        raise ValueError("工单分类不合法")
    if reporter is not None and ticket_text_or_none(reporter, 256) is None:
        raise ValueError("工单提交人不合法")
    verdict = ticket_verdict_or_none(_call("create", {
        "subject_empty": not subject,
        "category_empty": not category,
    }))
    if verdict is None or verdict.get("valid") is not True:
        raise ValueError("工单标题不能为空")
    subject_cap = ticket_cap_or_none(verdict.get("subject_cap"))
    body_cap = ticket_cap_or_none(verdict.get("body_cap"))
    category_cap = ticket_cap_or_none(verdict.get("category_cap"))
    initial = verdict.get("initial_status")
    use_default = verdict.get("use_default_category")
    default_category = ticket_text_or_none(
        verdict.get("default_category"), 1000)
    if (subject_cap is None or body_cap is None
            or category_cap is None or initial not in STATUSES
            or not isinstance(use_default, bool)
            or (use_default and default_category is None)):
        raise ValueError("工单判定不可用")
    category_text = default_category if use_default else category
    ticket = {
        "id": str(uuid4()),
        "subject": subject[:subject_cap],
        "body": body[:body_cap],
        "category": category_text[:category_cap],
        "reporter": reporter,
        "status": initial,
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "closed_at": None,
        "history": [{"status": initial, "at": _now_iso()}],
    }
    with _lock:
        tickets = _load_raw()
        if tickets is None:
            raise ValueError("工单存储不可用")
        tickets.append(ticket)
        _save(tickets)
    return ticket


def list_tickets(status: Optional[str] = None) -> List[Dict[str, Any]]:
    if status is not None and ticket_text_or_none(status, 64) is None:
        raise InvalidTicketTransition("未知工单状态")
    tickets = _load()
    texts = [t["created_at"] for t in tickets]
    ranks = {text: rank for rank, text in enumerate(sorted(set(texts)))}
    verdict = ticket_verdict_or_none(_call("list", {
        "has_filter": status is not None,
        "status": status,
        "items": [
            {"status": t["status"],
             "created_rank": ranks[texts[index]]}
            for index, t in enumerate(tickets)
        ],
    }))
    if verdict is None or verdict.get("valid") is not True:
        raise InvalidTicketTransition(f"未知工单状态：{status}")
    order = verdict.get("order")
    if (not isinstance(order, list)
            or any(isinstance(i, bool) or not isinstance(i, int)
                   or i < 0 or i >= len(tickets) for i in order)
            or len(set(order)) != len(order)):
        raise InvalidTicketTransition("未知工单状态")
    return [tickets[index] for index in order]


def get_ticket(ticket_id: str) -> Dict[str, Any]:
    judged_id = ticket_text_or_none(ticket_id, 128)
    if judged_id is not None:
        for ticket in _load():
            if ticket["id"] == judged_id:
                return ticket
    raise TicketNotFound("工单不存在")


def transition_ticket(ticket_id: str, new_status: str) -> Dict[str, Any]:
    # Unknown new status is refused before the ticket lookup
    # (deleted Python order, preserved by the TS verdict).
    if ticket_text_or_none(new_status, 64) is None:
        raise InvalidTicketTransition("未知工单状态")
    verdict = ticket_verdict_or_none(_call("check_status", {
        "status": new_status,
    }))
    if verdict is None or verdict.get("valid") is not True:
        raise InvalidTicketTransition(f"未知工单状态：{new_status}")
    judged_id = ticket_text_or_none(ticket_id, 128)
    if judged_id is None:
        raise TicketNotFound("工单不存在")
    with _lock:
        raw = _load_raw()
        if raw is None:
            raise TicketNotFound("工单不存在")
        for index, item in enumerate(raw):
            ticket = ticket_row_or_none(item)
            if ticket is None or ticket["id"] != judged_id:
                continue
            current = ticket["status"]
            verdict = ticket_verdict_or_none(_call("transition", {
                "current": current,
                "new_status": new_status,
            }))
            if verdict is None or verdict.get("valid") is not True:
                raise InvalidTicketTransition(
                    f"工单状态不能从 {current} 转到 {new_status}"
                )
            status = verdict.get("status")
            set_closed = verdict.get("set_closed")
            if status not in STATUSES or not isinstance(set_closed, bool):
                raise InvalidTicketTransition("未知工单状态")
            ticket["status"] = status
            ticket["updated_at"] = _now_iso()
            if set_closed:
                ticket["closed_at"] = _now_iso()
            ticket["history"].append(
                {"status": status, "at": _now_iso()})
            raw[index] = ticket
            _save(raw)
            return ticket
    raise TicketNotFound("工单不存在")
