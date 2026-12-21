"""合同到期提醒薄切片（经营组候选入列 2026-12-21）。

审计结论：成熟合同系统（ERPNext GPL-3.0 合同台账、Documenso/
OpenSign AGPL-3.0 签署平台）整包均不可嵌入，且签署平台无到期
台账；Jarvis 已有合同审查（contract_review）但无到期登记/提醒。
故在既有巡检/通知权威上补最小台账：登记合同到期日与提前期，
巡检每轮 poll_expiries 经既有 alert_push 呈现，同到期日只提醒
一次。只提醒、不自动续约、不外发（续约/对外沟通恒走审批门，
本模块无任何发送路径）。

不变量：每条记录带 space_id，跨 Space 读/改按不存在（负测）；
日期 ISO 校验 fail-closed；账本单一 JSON 原子落盘，与
external_requests / finance_ledger 同一套小账本机制。
"""
from __future__ import annotations

import json
import logging
import threading
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

logger = logging.getLogger("jarvis.contract_expiry")
_lock = threading.Lock()


class ContractExpiryError(ValueError):
    """合同台账非法操作（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise ContractExpiryError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return space


def _parse_date(value: Any, what: str = "expires_on") -> date:
    try:
        return date.fromisoformat(str(value).strip())
    except (ValueError, AttributeError) as exc:
        raise ContractExpiryError(f"{what} 日期非法: {value!r}") from exc


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "contract-expiry.json",
        env_var="JARVIS_CONTRACT_EXPIRY_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    try:
        raw = json.loads(_store_path(path).read_text(encoding="utf-8"))
    except Exception:
        return {"contracts": []}
    if not isinstance(raw, dict):
        return {"contracts": []}
    raw.setdefault("contracts", [])
    return raw


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def register_contract(*, space_id: str, title: str, counterparty: str,
                      expires_on: str, lead_days: int = 30,
                      path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    label = str(title or "").strip()
    if not label:
        raise ContractExpiryError("合同标题不能为空")
    expiry = _parse_date(expires_on)
    lead = int(lead_days)
    if lead < 0:
        raise ContractExpiryError("lead_days 不能为负")
    now = time.time()
    contract = {
        "id": f"ctr_{uuid4().hex[:12]}",
        "space_id": space, "title": label[:200],
        "counterparty": str(counterparty or "").strip()[:200],
        "expires_on": expiry.isoformat(), "lead_days": lead,
        "status": "active", "notified_for": None,
        "created_at": now, "updated_at": now,
    }
    with _lock:
        state = _load(path)
        state["contracts"].append(contract)
        _save(state, path)
    return dict(contract)


def _find(state: Dict[str, Any], contract_id: str,
          space_id: str) -> Optional[Dict[str, Any]]:
    for row in state["contracts"]:
        if row["id"] == contract_id and row["space_id"] == space_id:
            return row
    return None


def get_contract(contract_id: str, *, space_id: str,
                 path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    space = _require_space(space_id)
    row = _find(_load(path), contract_id, space)
    return dict(row) if row else None


def list_contracts(*, space_id: str,
                   path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    rows = [dict(r) for r in _load(path)["contracts"]
            if r.get("space_id") == space]
    return sorted(rows, key=lambda r: r["expires_on"])


def _with_days_left(row: Dict[str, Any], today: date) -> Dict[str, Any]:
    out = dict(row)
    out["days_left"] = (_parse_date(row["expires_on"]) - today).days
    return out


def due_contracts(*, space_id: str, today: Optional[str] = None,
                  path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """本 Space 已进提前期窗口（含已过期）的 active 合同。"""
    space = _require_space(space_id)
    day = _parse_date(today, "today") if today else date.today()
    rows = []
    for row in _load(path)["contracts"]:
        if row.get("space_id") != space or row.get("status") != "active":
            continue
        enriched = _with_days_left(row, day)
        if enriched["days_left"] <= int(row.get("lead_days") or 0):
            rows.append(enriched)
    return sorted(rows, key=lambda r: r["days_left"])


def renew_contract(contract_id: str, *, space_id: str,
                   expires_on: str,
                   path: Optional[Path] = None) -> Dict[str, Any]:
    """续约只更新台账到期日并清提醒标记；不代签、不外发。"""
    space = _require_space(space_id)
    expiry = _parse_date(expires_on)
    with _lock:
        state = _load(path)
        row = _find(state, contract_id, space)
        if row is None:
            raise ContractExpiryError("合同不存在")
        row["expires_on"] = expiry.isoformat()
        row["status"] = "active"
        row["notified_for"] = None
        row["updated_at"] = time.time()
        _save(state, path)
        return dict(row)


def poll_expiries(*, today: Optional[str] = None,
                  notifier: Optional[Callable[..., Any]] = None,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    """巡检每轮调用（与 external_requests.poll_followups 同挂点模式）：
    到期窗口内合同经既有通知面呈现，同到期日只提醒一次。"""
    day = _parse_date(today, "today") if today else date.today()
    if notifier is None:
        from src.tasks.alert_push import emit_patrol_event

        notifier = emit_patrol_event
    due = notified = errors = 0
    with _lock:
        state = _load(path)
        for row in state["contracts"]:
            if row.get("status") != "active":
                continue
            enriched = _with_days_left(row, day)
            if enriched["days_left"] > int(row.get("lead_days") or 0):
                continue
            due += 1
            if row.get("notified_for") == row["expires_on"]:
                continue
            try:
                notifier(
                    f"contract-expiry-{row['id']}-{row['expires_on']}",
                    "合同到期提醒",
                    f"「{row['title']}」（{row['counterparty']}）"
                    f"{row['expires_on']} 到期，剩余 "
                    f"{enriched['days_left']} 天，请处理续约。")
                row["notified_for"] = row["expires_on"]
                notified += 1
            except Exception:  # noqa: BLE001 - 通知失败不拖垮巡检
                logger.warning("contract expiry notify failed",
                               exc_info=True)
                errors += 1
        _save(state, path)
    return {"due": due, "notified": notified, "errors": errors}
