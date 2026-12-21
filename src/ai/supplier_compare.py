"""供应商比价薄切片（经营组候选入列 2026-12-21）。

审计结论：成熟采购/比价在 ERPNext（GPL-3.0）/Odoo（LGPL-3.0，
Enterprise 专有层永不引入）/InvenTree（MIT，仅库存）整包内，
整包嵌入与小 ERP 审计裁定冲突；Jarvis 目录（external_requests
profile）每 SKU 只挂单个 supplier，无多供应商报价比较。故补
最小比价账本：登记多家报价（单价/起订量/单件运费/交期），
按到岸单价（单价+单件运费）排名，起订量不满足标 ineligible
不参与最优。只算不下单：下单/对外询价恒走审批门，本模块无
任何发送/下单路径（order_placed 恒 False 明示）。

不变量：记录带 space_id，跨 Space 不可见（负测）；金额 Decimal
字符串，绝不用 float；单一 JSON 原子落盘，同既有小账本机制。
"""
from __future__ import annotations

import json
import threading
import time
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

_lock = threading.Lock()


class SupplierCompareError(ValueError):
    """供应商比价非法操作（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise SupplierCompareError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return space


def _decimal(value: Any, what: str, *, positive: bool = False) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise SupplierCompareError(f"{what} 不是合法数字: {value!r}") \
            from exc
    if amount < 0 or (positive and amount == 0):
        raise SupplierCompareError(f"{what} 须为正数: {value!r}")
    return amount


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "supplier-offers.json",
        env_var="JARVIS_SUPPLIER_OFFERS_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    try:
        raw = json.loads(_store_path(path).read_text(encoding="utf-8"))
    except Exception:
        return {"offers": []}
    if not isinstance(raw, dict):
        return {"offers": []}
    raw.setdefault("offers", [])
    return raw


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def record_offer(*, space_id: str, sku: str, supplier: str,
                 unit_cost: str, moq: int = 1,
                 freight_per_unit: str = "0", lead_days: int = 0,
                 currency: str = "USD",
                 path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    sku_label = str(sku or "").strip()
    supplier_label = str(supplier or "").strip()
    if not sku_label or not supplier_label:
        raise SupplierCompareError("sku 与 supplier 不能为空")
    cost = _decimal(unit_cost, "unit_cost", positive=True)
    freight = _decimal(freight_per_unit, "freight_per_unit")
    offer = {
        "id": f"off_{uuid4().hex[:12]}",
        "space_id": space, "sku": sku_label,
        "supplier": supplier_label[:200],
        "unit_cost": str(cost), "freight_per_unit": str(freight),
        "moq": max(1, int(moq or 1)),
        "lead_days": max(0, int(lead_days or 0)),
        "currency": str(currency or "USD").upper()[:3],
        "created_at": time.time(),
    }
    with _lock:
        state = _load(path)
        # 同 Space+SKU+供应商新报价覆盖旧报价（一家一现行价，不双写）
        state["offers"] = [
            o for o in state["offers"]
            if not (o["space_id"] == space and o["sku"] == sku_label
                    and o["supplier"] == supplier_label)]
        state["offers"].append(offer)
        _save(state, path)
    return dict(offer)


def list_offers(*, space_id: str, sku: Optional[str] = None,
                path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    rows = [dict(o) for o in _load(path)["offers"]
            if o.get("space_id") == space
            and (sku is None or o.get("sku") == sku)]
    return sorted(rows, key=lambda o: (o["sku"], o["supplier"]))


def compare(*, space_id: str, sku: str, qty: int,
            path: Optional[Path] = None) -> Dict[str, Any]:
    """按到岸单价排名；eligible 中最低者为 best。只算不下单。"""
    space = _require_space(space_id)
    count = int(qty)
    if count <= 0:
        raise SupplierCompareError("qty 须 > 0")
    rows = []
    for offer in list_offers(space_id=space, sku=sku, path=path):
        landed = (Decimal(offer["unit_cost"])
                  + Decimal(offer["freight_per_unit"]))
        eligible = count >= int(offer["moq"])
        rows.append({
            **offer,
            "eligible": eligible,
            "landed_unit_cost": str(landed.quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP)),
            "total_cost": str((landed * count).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "ineligible_reason": (
                None if eligible
                else f"数量 {count} 低于起订量 {offer['moq']}"),
        })
    rows.sort(key=lambda r: (not r["eligible"],
                             Decimal(r["landed_unit_cost"]),
                             r["lead_days"]))
    best = next((r for r in rows if r["eligible"]), None)
    return {"space_id": space, "sku": sku, "qty": count,
            "rows": rows, "best": best, "order_placed": False,
            "note": "比价结果仅供决策；下单/对外询价须经审批门，"
                    "本模块不自动下单或发送。"}
