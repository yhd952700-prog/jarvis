"""trade-sourcing entrypoint: quote.

Chain: screen supplier page prices -> tiered EXW starting price ->
full-cost order math -> quote table (fixture-driven, never a real RFQ).

Contract (same as the Windows skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

Pricing facts (MEMORY.md:27, Hughes 2026-11-17, do not change without
a mainline ruling):
- Full-cost model: ~$98 fixed per order + 3.5% of revenue
  (FX 1.5% + damage/returns 2%) + HK profits tax 8.25% on net profit
  (offshore claim could make it 0%; 1688 prices are VAT-inclusive;
  destination import taxes are the buyer's under EXW).
- Tiered EXW starting prices: supplier cost <$0.10 -> x3.5;
  $0.10-1.00 -> x2.5; >$1.00 -> x2.0.
- Negotiation floor: ~25% full-cost net margin. If the tier price
  yields less, the quote is raised to the floor price and flagged.
- 24-table rules (MEMORY.md:26): high-MOQ items (e.g. ceramide
  moisturizer / centella ampoule, MOQ 1000) are OEM inquiries only;
  sunscreen is unquotable until its special-use certificate is
  verified; lip oil is backup-only and never quoted from the main 24.

Pure stdlib. No network, no file writes, no real RFQ, no order, no money.
"""

from __future__ import annotations

import json
import os
import sys
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

SKILL = "trade-sourcing"
VERSION = "1.0.0"

FIXED_USD = Decimal("98")
VARIABLE_RATE = Decimal("0.035")
TAX_RATE = Decimal("0.0825")
FLOOR_MARGIN = Decimal("0.25")
# 0.9175 * 0.965 - 0.25, the denominator of the floor-price solve.
_FLOOR_DENOM = (Decimal("1") - TAX_RATE) * (Decimal("1") - VARIABLE_RATE) - FLOOR_MARGIN


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _ceil_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_CEILING)


def tier_multiplier(cost: Decimal) -> Decimal:
    if cost < Decimal("0.10"):
        return Decimal("3.5")
    if cost <= Decimal("1.00"):
        return Decimal("2.5")
    return Decimal("2.0")


def order_margin(price: Decimal, cost: Decimal, qty: int) -> Decimal:
    """Net margin after full cost at unit price ``price`` (tax at 8.25%)."""
    revenue = price * qty
    if revenue <= 0:
        return Decimal("-1")
    goods = cost * qty
    profit_before_tax = revenue - goods - FIXED_USD - VARIABLE_RATE * revenue
    tax = TAX_RATE * profit_before_tax if profit_before_tax > 0 else Decimal("0")
    net = profit_before_tax - tax
    return net / revenue


def floor_price(cost: Decimal, qty: int) -> Decimal:
    """Lowest unit price whose full-cost net margin is exactly 25%.

    net = 0.9175 * (0.965 * p * q - goods - 98); set net = 0.25 * p * q
    and solve for p. Rounded UP to the cent so the margin never
    lands below the floor on rounding.
    """
    goods = cost * qty
    numerator = (Decimal("1") - TAX_RATE) * (goods + FIXED_USD)
    price = numerator / (Decimal(qty) * _FLOOR_DENOM)
    return _ceil_money(price)


def quote_offers(keyword: str, offers, order_qty: int) -> dict:
    quotes = []
    excluded = []
    for offer in offers:
        supplier = str(offer.get("supplier") or "").strip()
        product = str(offer.get("product") or "").strip()
        raw_cost = offer.get("cost_usd")
        flags = [str(f).strip() for f in (offer.get("flags") or []) if str(f).strip()]
        if not supplier or not product:
            excluded.append(
                {"supplier": supplier, "product": product,
                 "reason": "供应商或产品名缺失，无法报价。"}
            )
            continue
        try:
            cost = Decimal(str(raw_cost))
        except Exception:
            excluded.append(
                {"supplier": supplier, "product": product,
                 "reason": f"成本价 {raw_cost!r} 不是数字，无法报价。"}
            )
            continue
        if cost <= 0:
            excluded.append(
                {"supplier": supplier, "product": product,
                 "reason": f"成本价 {cost} 无效（须 > 0），无法报价。"}
            )
            continue
        if "unquotable" in flags:
            excluded.append(
                {"supplier": supplier, "product": product,
                 "reason": "不可报价：特证未验（防晒类口径），接单前须先核验证书。"}
            )
            continue
        if "backup_only" in flags:
            excluded.append(
                {"supplier": supplier, "product": product,
                 "reason": "备用款，不入主表 24 款报价。"}
            )
            continue
        try:
            moq = int(offer.get("moq") or 1)
        except Exception:
            moq = 1
        if moq < 1:
            moq = 1
        tier = tier_multiplier(cost)
        exw_price = _money(cost * tier)
        margin = order_margin(exw_price, cost, order_qty)
        quoted = exw_price
        raised = False
        if margin < FLOOR_MARGIN:
            quoted = floor_price(cost, order_qty)
            raised = True
            margin = order_margin(quoted, cost, order_qty)
        notes = []
        if raised:
            notes.append(
                f"阶梯价 ${exw_price} 全成本净利率低于 25% 底线，"
                f"已抬至底线价 ${quoted}。"
            )
        if "high_moq" in flags:
            notes.append("MOQ 1000，只接 OEM 询盘。")
        moq_ok = moq <= order_qty
        if not moq_ok:
            notes.append(f"起订量 {moq} 高于本次订单量 {order_qty}，需加量或换供应商。")
        quotes.append(
            {
                "supplier": supplier,
                "product": product,
                "cost_usd": str(_money(cost)),
                "tier_multiplier": str(tier),
                "exw_price_usd": str(exw_price),
                "floor_price_usd": str(floor_price(cost, order_qty)),
                "quoted_price_usd": str(quoted),
                "margin_at_quote": str(margin.quantize(Decimal("0.0001"))),
                "moq": moq,
                "moq_ok": moq_ok,
                "flags": flags,
                "notes": notes,
            }
        )
    quotes.sort(key=lambda q: Decimal(q["quoted_price_usd"]))
    cheapest = quotes[0]["quoted_price_usd"] if quotes else None
    return {
        "skill": SKILL,
        "version": VERSION,
        "keyword": keyword,
        "order_qty": order_qty,
        "currency": "USD",
        "pricing_model": {
            "fixed_usd": str(FIXED_USD),
            "variable_rate": str(VARIABLE_RATE),
            "tax_rate": str(TAX_RATE),
            "tax_note": "按 8.25% 保守计；离岸申报获批可为 0，届时净利率只升不降。",
            "floor_margin": str(FLOOR_MARGIN),
            "tiers": [
                {"cost_below": "0.10", "multiplier": "3.5"},
                {"cost_range": "0.10-1.00", "multiplier": "2.5"},
                {"cost_above": "1.00", "multiplier": "2.0"},
            ],
        },
        "quotes": quotes,
        "excluded": excluded,
        "summary": (
            f"关键词 {keyword}：{len(offers)} 家报价，"
            f"{len(quotes)} 家可报，{len(excluded)} 家排除；"
            f"订单量 {order_qty} 件，最低报价 ${cheapest}。"
            if cheapest else
            f"关键词 {keyword}：{len(offers)} 家报价，全部排除，无可报价。"
        ),
    }


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        print(json.dumps({"status": "failed", "error": f"参数不是合法 JSON：{exc}"},
                         ensure_ascii=False))
        return 1
    keyword = str(params.get("keyword") or "").strip()
    offers = params.get("offers")
    try:
        order_qty = int(params.get("order_qty") or 0)
    except Exception:
        order_qty = 0
    if not keyword:
        print(json.dumps({"status": "failed", "error": "keyword 为空。"},
                         ensure_ascii=False))
        return 1
    if not isinstance(offers, list) or not offers:
        print(json.dumps({"status": "failed", "error": "offers 须为非空列表。"},
                         ensure_ascii=False))
        return 1
    if order_qty <= 0:
        print(json.dumps({"status": "failed", "error": "order_qty 须为正整数。"},
                         ensure_ascii=False))
        return 1
    result = quote_offers(keyword, offers, order_qty)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
