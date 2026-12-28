"""购物比价薄切片（生活组 B30）。

判定唯一权威 TS 核心 sidecar/src/life-shopping-judgement.ts
（双引擎 310A，IPC life.shopping）：add_offer 门序、compare
选取/异币种排除/stale/按件均价排名/最便宜。Python 旧判定已删，
本模块只探针适配：typed facts 进 IPC，商品/商家/来源/金额原文
不进 IPC 本地回填，Decimal/日期/JSON 存储留 Python。核心不可用
fail-closed。只比价不下单，order_placed/auto_scraped 恒 False。
生产调用方 gateway/life_api。
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import uuid4

from src.life._common import LifeError, _lock, load, save

_NAME, _ENV = "life-shopping.json", "JARVIS_LIFE_SHOPPING_STORE"
STALE_DAYS = 30


def _judge(method, envelope, facts, errors):
    from src.dual_engine.life_shopping_judgement import judge

    verdict = judge(method, envelope, facts)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(f"life shopping probe {source} failed")
    return verdict


def _gate(method, envelope, phase, facts, errors):
    if errors:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return _judge(method, envelope, {"phase": phase, **facts}, errors)


def _space_gate(method, space_id):
    from src.dual_engine.life_shopping_judgement import GLOBAL_SPACE

    errors, space, empty = {}, "", True
    try:
        space = str(space_id or "").strip()
        empty = not space
    except BaseException as exc:
        errors["space_probe"] = exc
    envelope = space if not empty and isinstance(space, str) \
        else GLOBAL_SPACE
    verdict = _gate(method, envelope, "space", {"empty": empty}, errors)
    if verdict.get("action") == "refuse_space":
        raise LifeError("必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _text_gate(method, envelope, value, field):
    errors, text, empty = {}, "", True
    try:
        text = str(value or "").strip()
        empty = not text
    except BaseException as exc:
        errors["text_probe"] = exc
    verdict = _gate(method, envelope, "text", {"empty": empty}, errors)
    if verdict.get("action") == "refuse_text":
        raise LifeError(f"{field} 不能为空")
    return text[:int(verdict.get("limit") or 200)]


def _money_gate(method, envelope, value, field, allow_zero=True):
    errors, amount = {}, None
    outcome, negative, zero = "ok", False, False
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        outcome = "invalid"
    except BaseException as exc:
        errors["money_probe"] = exc
    if outcome == "ok" and not errors and (
            isinstance(value, bool) or not amount.is_finite()
            or abs(amount) > Decimal("1e15")):
        outcome = "invalid"
    if outcome == "ok" and not errors:
        try:
            negative = bool(amount < 0)
            zero = bool(amount == 0)
        except BaseException as exc:
            errors["money_compare"] = exc
    verdict = _gate(method, envelope, "money",
                    {"outcome": outcome, "negative": negative,
                     "zero": zero, "allow_zero": allow_zero}, errors)
    if verdict.get("action") == "refuse_money_invalid":
        raise LifeError(f"{field} 非法: {value!r}")
    if verdict.get("action") == "refuse_money_positive":
        raise LifeError(f"{field} 须为正数: {value!r}")
    return amount


def _currency_gate(method, envelope, value):
    # Currency identity is the locale authority
    # (currency-check 2026-12-28): isalpha() stored
    # "ÄBC" and fullwidth "ＵＳＤ" as other currencies.
    from src.common.locale_value import currency_code_or_none

    errors = {}
    code = currency_code_or_none(value) or ""
    length_ok, alpha = len(code) == 3, bool(code)
    verdict = _gate(method, envelope, "currency",
                    {"length_ok": length_ok, "alpha": alpha}, errors)
    if verdict.get("action") == "refuse_currency":
        raise LifeError(f"币种非法（须三字母代码）: {value!r}")
    return code


def _day_gate(method, envelope, value, field="日期"):
    errors, parsed, outcome = {}, None, "ok"
    try:
        parsed = date.fromisoformat(str(value).strip()[:10])
    except (ValueError, AttributeError):
        outcome = "invalid"
    except BaseException as exc:
        errors["day_probe"] = exc
    verdict = _gate(method, envelope, "day",
                    {"outcome": outcome}, errors)
    if verdict.get("action") == "refuse_day":
        raise LifeError(f"{field} 非法（须 ISO 日期）: {value!r}")
    return parsed


def add_offer(*, space_id: str, item: str, merchant: str, price: Any,
              shipping: Any = "0", qty: int = 1, currency: str = "CNY",
              source: str, recorded_at: str,
              path: Optional[Path] = None) -> Dict[str, Any]:
    envelope, space = _space_gate("add_offer", space_id)
    errors, count, outcome, below = {}, 0, "ok", False
    try:
        count = int(qty)
    except (TypeError, ValueError):
        outcome = "invalid"
    except BaseException as exc:
        errors["qty_probe"] = exc
    if outcome == "ok" and not errors:
        try:
            below = bool(count < 1)
        except BaseException as exc:
            errors["qty_compare"] = exc
    verdict = _gate("add_offer", envelope, "qty",
                    {"outcome": outcome, "below_one": below}, errors)
    if verdict.get("action") == "refuse_qty_invalid":
        raise LifeError(f"数量非法: {qty!r}")
    if verdict.get("action") == "refuse_qty_min":
        raise LifeError("数量须 >= 1")
    offer = {"id": uuid4().hex[:12], "space_id": space,
             "item": _text_gate("add_offer", envelope, item, "商品"),
             "merchant": _text_gate(
                 "add_offer", envelope, merchant, "商家"),
             "price": str(_money_gate(
                 "add_offer", envelope, price, "单价",
                 allow_zero=False)),
             "shipping": str(_money_gate(
                 "add_offer", envelope, shipping, "运费")),
             "qty": count,
             "currency": _currency_gate(
                 "add_offer", envelope, currency),
             "source": _text_gate(
                 "add_offer", envelope, source, "来源"),
             "recorded_at": _day_gate(
                 "add_offer", envelope, recorded_at,
                 "记录日期").isoformat(),
             "entry": "manual"}
    with _lock:
        state = load(_NAME, _ENV, "offers", path)
        state["offers"].append(offer)
        save(_NAME, _ENV, state, path)
    return dict(offer)


def compare(*, space_id: str, item: str, currency: str = "CNY",
            today: str, path: Optional[Path] = None) -> Dict[str, Any]:
    envelope, space = _space_gate("compare", space_id)
    code = _currency_gate("compare", envelope, currency)
    now = _day_gate("compare", envelope, today, "今天")
    offers = load(_NAME, _ENV, "offers", path)["offers"]
    same_space, same_item, same_currency = [], [], []
    ages, totals, units = [], [], []
    errors = {}
    from src.common.locale_value import currency_code_or_none

    for offer in offers:
        ss = offer.get("space_id") == space
        si = offer.get("item") == item
        # Stored shadow spelling matches its currency;
        # junk stored code matches nothing.
        sc = currency_code_or_none(
            offer.get("currency")) == code
        same_space.append(bool(ss))
        same_item.append(bool(si))
        same_currency.append(bool(sc))
        age = total = unit = None
        if ss and si and sc and not errors:
            try:
                total = Decimal(offer["price"]) * offer["qty"] \
                    + Decimal(offer["shipping"])
                unit = total / offer["qty"]
                recorded = date.fromisoformat(
                    str(offer["recorded_at"]).strip()[:10])
                age = (now - recorded).days
            except BaseException as exc:
                errors["compare_probe"] = exc
        ages.append(age)
        totals.append(total)
        units.append(unit)
    less = []
    for i in range(len(offers)):
        row = []
        for j in range(len(offers)):
            row.append(bool(
                units[i] is not None and units[j] is not None
                and units[i] < units[j]))
        less.append(row)
    verdict = _gate("compare", envelope, "compare",
                    {"same_space": same_space,
                     "same_item": same_item,
                     "same_currency": same_currency,
                     "age_days": ages, "unit_less": less}, errors)
    order = verdict.get("order") or []
    stale = verdict.get("stale") or []
    rows = []
    for pos, idx in enumerate(order):
        offer = offers[idx]
        rows.append({**offer, "currency": code,
                     "landed_total": str(totals[idx]),
                     "unit_landed": str(units[idx]),
                     "age_days": ages[idx],
                     "stale": bool(stale[pos])})
    cheapest_idx = verdict.get("cheapest_index")
    return {"item": item, "currency": code, "offers": rows,
            "cheapest": (offers[cheapest_idx]["merchant"]
                         if cheapest_idx is not None else None),
            "excluded_other_currency":
                verdict.get("excluded_other_currency"),
            "auto_scraped": verdict.get("auto_scraped"),
            "order_placed": verdict.get("order_placed"),
            "note": "人工录入价，标来源与日期；不自动抓电商、不下单"}
