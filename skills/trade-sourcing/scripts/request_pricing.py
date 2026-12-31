"""trade-sourcing 定价适配器：外部请求处理面的贸易 profile 接入点。

贸易只是 JARVIS 通用「外部请求处理」能力的一个配置 profile：目录与
定价口径住在技能层/配置层，不进核心代码。本适配器是唯一桥梁——
价格真相仍只有同目录 ``quote.py``（全成本 $98 + 3.5% + 税 8.25%、
分层 EXW、25% 毛利底线、24 款规则），本文件不复制任何定价公式，
只把目录条目映射成 quote_offers 的 offer 形状并回传结果。

契约（核心 src/ai/external_requests.py 按 profile 配置动态加载）：
``price_line(item, qty, target_price) -> dict``，字段：
unit_price / floor_price / margin / raised_to_floor /
target_margin / target_below_floor / notes / excluded_reason。
不可报价（特证未验/备用款）时 unit_price=None + excluded_reason，
绝不编价。纯 stdlib、无网络、无外发。
"""
from __future__ import annotations

import importlib.util
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional


def _quote():
    # Fixed same-directory module only: the loaded path is never
    # caller-controlled, and a symlinked escape is refused.
    here = Path(__file__).resolve().parent
    path = (here / "quote.py").resolve()
    if path.parent != here or not path.is_file():
        raise ImportError("quote.py must be the same-directory module")
    spec = importlib.util.spec_from_file_location(
        "trade_sourcing_quote", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def price_line(item: Dict[str, Any], qty: int,
               target_price: Optional[str] = None) -> Dict[str, Any]:
    quote = _quote()
    offer = {
        "supplier": str(item.get("supplier") or "catalog"),
        "product": str(item.get("name") or item.get("sku") or ""),
        "cost_usd": item.get("unit_cost"),
        "moq": item.get("moq") or 1,
        "flags": list(item.get("flags") or []),
    }
    result = quote.quote_offers(offer["product"], [offer], int(qty))
    if not result["quotes"]:
        reason = (result["excluded"][0]["reason"]
                  if result["excluded"] else "无法报价。")
        return {
            "unit_price": None, "floor_price": None, "margin": None,
            "raised_to_floor": False, "target_margin": None,
            "target_below_floor": False, "notes": [reason],
            "excluded_reason": reason,
        }
    row = result["quotes"][0]
    raised = Decimal(row["quoted_price_usd"]) > Decimal(
        row["exw_price_usd"])
    out: Dict[str, Any] = {
        "unit_price": row["quoted_price_usd"],
        "floor_price": row["floor_price_usd"],
        "margin": row["margin_at_quote"],
        "raised_to_floor": raised,
        "target_margin": None,
        "target_below_floor": False,
        "notes": list(row["notes"]),
        "excluded_reason": None,
        "tier_multiplier": row["tier_multiplier"],
        "pricing_model": result["pricing_model"],
    }
    if target_price:
        cost = Decimal(str(item.get("unit_cost")))
        margin = quote.order_margin(
            Decimal(str(target_price)), cost, int(qty))
        out["target_margin"] = str(margin.quantize(Decimal("0.0001")))
        out["target_below_floor"] = margin < quote.FLOOR_MARGIN
    return out


def margin_at(item: Dict[str, Any], qty: int, unit_price: str) -> str:
    """任意单价下的全成本净利率（改价破底线判定，口径同 quote.py）。"""
    quote = _quote()
    margin = quote.order_margin(
        Decimal(str(unit_price)),
        Decimal(str(item.get("unit_cost"))), int(qty))
    return str(margin.quantize(Decimal("0.0001")))
