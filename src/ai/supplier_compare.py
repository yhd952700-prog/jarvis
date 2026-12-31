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

判定唯一权威（双引擎 294A）：Space/labels 门、Decimal 金额
校验与正数门、moq/lead 下限、currency 回落/三字母门、supplier
截断、同 Space+SKU+供应商覆盖选取、list 过滤与排序、
compare qty 门/到岸价与总价量化/eligible/排名/best 全部在
TS 核 sidecar/src/supplier-compare-judgement.ts（IPC
supplier.compare，真 Space 信封、空 Space 走 global_legacy
由 TS 裁定旧拒绝）；本模块只留薄适配——旧序探针（str/strip、
int 转换、等值 token、排序 rank、dict 取值）提取 typed
facts，space/sku/supplier 原文不进 IPC、本地回填，金额十进制
文本为数值事实。Python 旧判定已删除，核心不可用 fail-closed：
不登记、不落盘、无 Python 回落判定。落盘 IO/锁/时钟/uuid
留 Python。收窄登记：生产输入为 gateway 有界 plain str/int，
store 行为 record_offer 写的完整 dict（必填键、str 金额、
int moq/lead）。
"""
from __future__ import annotations

import json
import threading
import time
from decimal import InvalidOperation
from pathlib import Path
from typing import Any
from uuid import uuid4

_lock = threading.Lock()


class SupplierCompareError(ValueError):
    """供应商比价非法操作（fail-closed）。"""


def _judge(method: str, envelope: str,
           params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.supplier_compare_judgement import judge

    return judge(method, envelope, params)


def _envelope(space_label: str) -> str:
    from src.dual_engine.supplier_compare_judgement import (
        GLOBAL_SPACE,
    )

    return space_label or GLOBAL_SPACE


def _require_space(space_id: Any) -> str:
    label = str(space_id or "").strip()
    verdict = _judge("space_gate", _envelope(label),
                     {"space_blank": not label})
    if verdict.get("action") == "raise":
        raise SupplierCompareError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return label


def _amount(envelope: str, value: Any, what: str, *,
            positive: bool = False) -> str:
    verdict = _judge("record_amount", envelope, {
        "text": str(value), "positive": positive})
    if verdict.get("action") == "raise":
        code = verdict.get("code")
        if code == "invalid":
            raise SupplierCompareError(
                f"{what} 不是合法数字: {value!r}")
        if code == "decimal_invalid":
            raise InvalidOperation([InvalidOperation])
        raise SupplierCompareError(f"{what} 须为正数: {value!r}")
    return str(verdict["normalized"])


def _store_path(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "supplier-offers.json",
        env_var="JARVIS_SUPPLIER_OFFERS_STORE"))


def _load(path: Path | None = None) -> dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    SupplierCompareError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"offers": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise SupplierCompareError(
            f"供应商账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise SupplierCompareError(
            "供应商账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise SupplierCompareError("供应商账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("offers", []), list):
        raise SupplierCompareError("供应商账本已损坏（offers 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="供应商账本")


def _save(state: dict[str, Any], path: Path | None = None) -> None:
    from src.common.atomic_write import save_ledger_state

    save_ledger_state(_store_path, state, path)


def _tokens(values: list[Any]) -> list[int]:
    seen: dict[Any, int] = {}
    out = []
    for value in values:
        if value not in seen:
            seen[value] = len(seen)
        out.append(seen[value])
    return out


def _ranks(values: list[Any]) -> list[int]:
    order = {value: rank
             for rank, value in enumerate(sorted(set(values)))}
    return [order[value] for value in values]


def record_offer(*, space_id: str, sku: str, supplier: str,
                 unit_cost: str, moq: int = 1,
                 freight_per_unit: str = "0", lead_days: int = 0,
                 currency: str = "USD",
                 path: Path | None = None) -> dict[str, Any]:
    space = _require_space(space_id)
    envelope = _envelope(space)
    sku_label = str(sku or "").strip()
    supplier_label = str(supplier or "").strip()
    verdict = _judge("record_labels", envelope, {
        "sku_blank": not sku_label,
        "supplier_blank": not supplier_label})
    if verdict.get("action") == "raise":
        raise SupplierCompareError("sku 与 supplier 不能为空")
    cost = _amount(envelope, unit_cost, "unit_cost", positive=True)
    freight = _amount(envelope, freight_per_unit,
                      "freight_per_unit")
    moq_probe = int(moq or 1)
    lead_probe = int(lead_days or 0)
    # Currency identity is the locale authority
    # (currency-check 2026-12-28): fullwidth spelling
    # is the same code, junk refuses via TS facts.
    from src.common.locale_value import currency_code_or_none

    blank = currency is None or (
        type(currency) is str and not currency.strip())
    currency_upper = "" if blank else (
        currency_code_or_none(currency) or "!")
    verdict = _judge("record_normalize", envelope, {
        "moq_text": str(moq_probe),
        "lead_text": str(lead_probe),
        "currency_blank": not currency_upper,
        "currency_upper": currency_upper,
        "supplier_len": len(supplier_label)})
    if verdict.get("action") == "raise":
        raise SupplierCompareError(
            f"币种非法（须三字母代码）: {currency!r}")
    offer = {
        "id": f"off_{uuid4().hex[:12]}",
        "space_id": space, "sku": sku_label,
        "supplier": supplier_label[:int(verdict["supplier_keep"])],
        "unit_cost": cost, "freight_per_unit": freight,
        "moq": int(verdict["moq"]),
        "lead_days": int(verdict["lead_days"]),
        "currency": str(verdict["currency"]),
        "created_at": time.time(),
    }
    with _txn(path):
        state = _load(path)
        rows = state["offers"]
        space_tokens = _tokens(
            [o["space_id"] for o in rows] + [space])
        sku_tokens = _tokens([o["sku"] for o in rows] + [sku_label])
        supplier_tokens = _tokens(
            [o["supplier"] for o in rows] + [supplier_label])
        verdict = _judge("record_merge", envelope, {
            "rows": [{
                "space_token": space_tokens[i],
                "sku_token": sku_tokens[i],
                "supplier_token": supplier_tokens[i],
            } for i in range(len(rows))],
            "space_token": space_tokens[-1],
            "sku_token": sku_tokens[-1],
            "supplier_token": supplier_tokens[-1]})
        keep = [int(i) for i in verdict["keep"]]
        state["offers"] = [rows[i] for i in keep] + [offer]
        _save(state, path)
    return dict(offer)


def _row_facts(rows: list[dict[str, Any]], space: str,
               sku: Any) -> tuple[list[dict[str, Any]], int, int]:
    space_tokens = _tokens(
        [o.get("space_id") for o in rows] + [space])
    sku_tokens = _tokens([o.get("sku") for o in rows] + [sku])
    sku_ranks = _ranks([o["sku"] for o in rows]) if rows else []
    supplier_ranks = (
        _ranks([o["supplier"] for o in rows]) if rows else [])
    facts = [{
        "space_token": space_tokens[i],
        "sku_token": sku_tokens[i],
        "sku_rank": sku_ranks[i],
        "supplier_rank": supplier_ranks[i],
    } for i in range(len(rows))]
    return facts, space_tokens[-1], sku_tokens[-1]


def list_offers(*, space_id: str, sku: str | None = None,
                path: Path | None = None) -> list[dict[str, Any]]:
    space = _require_space(space_id)
    rows = _load(path)["offers"]
    facts, space_token, sku_token = _row_facts(rows, space, sku)
    verdict = _judge("list", _envelope(space), {
        "rows": facts,
        "space_token": space_token,
        "sku_none": sku is None,
        "sku_token": sku_token})
    return [dict(rows[int(i)]) for i in verdict["indices"]]


def compare(*, space_id: str, sku: str, qty: int,
            path: Path | None = None) -> dict[str, Any]:
    """按到岸单价排名；eligible 中最低者为 best。只算不下单。"""
    space = _require_space(space_id)
    envelope = _envelope(space)
    count_probe = int(qty)
    verdict = _judge("compare_gate", envelope,
                     {"qty_text": str(count_probe)})
    if verdict.get("action") == "raise":
        raise SupplierCompareError("qty 须 > 0")
    count = int(verdict["qty"])
    rows = _load(path)["offers"]
    facts, space_token, sku_token = _row_facts(rows, space, sku)
    for i, row in enumerate(rows):
        facts[i]["unit_text"] = str(row["unit_cost"])
        facts[i]["freight_text"] = str(row["freight_per_unit"])
        facts[i]["moq_text"] = str(int(row["moq"]))
        facts[i]["lead_text"] = str(int(row["lead_days"]))
    verdict = _judge("compare_rows", envelope, {
        "qty_text": str(count),
        "rows": facts,
        "space_token": space_token,
        "sku_token": sku_token})
    if verdict.get("action") == "raise":
        raise InvalidOperation([InvalidOperation])
    out_rows = []
    for item in verdict["rows"]:
        offer = rows[int(item["index"])]
        eligible = bool(item["eligible"])
        out_rows.append({
            **offer,
            "eligible": eligible,
            "landed_unit_cost": str(item["landed_unit_cost"]),
            "total_cost": str(item["total_cost"]),
            "ineligible_reason": (
                None if eligible
                else f"数量 {count} 低于起订量 {offer['moq']}"),
        })
    best_position = verdict.get("best_position")
    best = (out_rows[int(best_position)]
            if best_position is not None else None)
    return {"space_id": space, "sku": sku, "qty": count,
            "rows": out_rows, "best": best, "order_placed": False,
            "note": "比价结果仅供决策；下单/对外询价须经审批门，"
                    "本模块不自动下单或发送。"}
