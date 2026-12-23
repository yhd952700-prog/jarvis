"""购物比价薄切片（生活组 B30，140cov 裁定 G）。

无成熟合规覆盖：自动抓电商比价涉及 ToS/反爬/数据真实性，拒绝
实现——本模块无任何网络/抓取代码。只许人工录入（或批准渠道）
报价后本地比价：每条报价必须标来源与记录日期，到岸总价=单价
*数量+运费，按件均价排名；超 30 天标 stale 不冒充实时价；
异币种不混排（不编造汇率）。只比价不下单，order_placed 恒
False，下单/花费恒 Hughes 确认。
"""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import uuid4

from src.life._common import (
    LifeError,
    _lock,
    load,
    money,
    parse_day,
    require_space,
    require_text,
    save,
)
from src.life._common import currency as _currency_code

_NAME, _ENV = "life-shopping.json", "JARVIS_LIFE_SHOPPING_STORE"
STALE_DAYS = 30


def add_offer(*, space_id: str, item: str, merchant: str, price: Any,
              shipping: Any = "0", qty: int = 1, currency: str = "CNY",
              source: str, recorded_at: str,
              path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    try:
        count = int(qty)
    except (TypeError, ValueError):
        raise LifeError(f"数量非法: {qty!r}")
    if count < 1:
        raise LifeError("数量须 >= 1")
    offer = {"id": uuid4().hex[:12], "space_id": space,
             "item": require_text(item, "商品"),
             "merchant": require_text(merchant, "商家"),
             "price": str(money(price, "单价", allow_zero=False)),
             "shipping": str(money(shipping, "运费")),
             "qty": count, "currency": _currency_code(currency),
             "source": require_text(source, "来源"),
             "recorded_at": parse_day(recorded_at, "记录日期").isoformat(),
             "entry": "manual"}
    with _lock:
        state = load(_NAME, _ENV, "offers", path)
        state["offers"].append(offer)
        save(_NAME, _ENV, state, path)
    return dict(offer)


def compare(*, space_id: str, item: str, currency: str = "CNY",
            today: str, path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    code = _currency_code(currency)
    now = parse_day(today, "今天")
    rows, excluded = [], 0
    for offer in load(_NAME, _ENV, "offers", path)["offers"]:
        if offer.get("space_id") != space or offer.get("item") != item:
            continue
        if offer.get("currency") != code:
            excluded += 1
            continue
        total = Decimal(offer["price"]) * offer["qty"] \
            + Decimal(offer["shipping"])
        age = (now - parse_day(offer["recorded_at"])).days
        rows.append({**offer, "landed_total": str(total),
                     "unit_landed": str(total / offer["qty"]),
                     "age_days": age, "stale": age > STALE_DAYS})
    rows.sort(key=lambda r: Decimal(r["unit_landed"]))
    return {"item": item, "currency": code, "offers": rows,
            "cheapest": rows[0]["merchant"] if rows else None,
            "excluded_other_currency": excluded,
            "auto_scraped": False, "order_placed": False,
            "note": "人工录入价，标来源与日期；不自动抓电商、不下单"}
