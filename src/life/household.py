"""家庭记账薄切片（生活组 B31，140cov 裁定 F）。

判定唯一权威 TS 核心 sidecar/src/life-household-judgement.ts
（双引擎 311A，IPC life.household）：set_budget 门序、
monthly_report 筛选/排序/超支。Python 旧判定已删，本模块只
探针适配：typed facts 进 IPC，科目/月份/金额原文不进 IPC
本地回填，Decimal/账本读/JSON 存储留 Python。核心不可用
fail-closed。账本唯一权威仍是 src/ai/finance_ledger，本模块
不记第二本账。生产调用方 gateway/life_api。
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Optional

from src.life._common import LifeError, _lock, load, save

_NAME, _ENV = "life-household-budget.json", "JARVIS_LIFE_BUDGET_STORE"
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _judge(method, envelope, facts, errors):
    from src.dual_engine.life_household_judgement import judge

    verdict = judge(method, envelope, facts)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(f"life household probe {source} failed")
    return verdict


def _gate(method, envelope, phase, facts, errors):
    if errors:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return _judge(method, envelope, {"phase": phase, **facts}, errors)


def _space_gate(method, space_id):
    from src.dual_engine.life_household_judgement import GLOBAL_SPACE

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


def _month_gate(method, envelope, value):
    errors, text, outcome = {}, "", "ok"
    try:
        text = str(value or "").strip()
        if not _MONTH.match(text):
            outcome = "invalid"
    except BaseException as exc:
        errors["month_probe"] = exc
    verdict = _gate(method, envelope, "month",
                    {"outcome": outcome}, errors)
    if verdict.get("action") == "refuse_month":
        raise LifeError(f"月份非法（须 YYYY-MM）: {value!r}")
    return text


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


def _expense_accounts(space: str, finance_path) -> set:
    from src.ai.finance_ledger import list_accounts
    from src.common.ledger_value import (
        account_name_or_none, account_type_or_none)

    # Legacy rows may lack type or carry " Expense ":
    # raw a["type"] == "expense" crashed KeyError on the
    # former and missed the latter (account-check).
    return {(account_name_or_none(a.get("name"))
             or a.get("name"))
            for a in list_accounts(space_id=space,
                                   path=finance_path)
            if account_type_or_none(a.get("type")) == "expense"}


def set_budget(*, space_id: str, account: str, month: str, cap: Any,
               finance_path: Optional[Path] = None,
               path: Optional[Path] = None) -> Dict[str, Any]:
    envelope, space = _space_gate("set_budget", space_id)
    label = _text_gate("set_budget", envelope, account, "科目")
    from src.common.ledger_value import account_name_or_none

    # Budget identity is the canonical account name, so
    # an NFD-typed label finds the NFC account.
    label = account_name_or_none(label) or label
    errors, exists = {}, False
    try:
        exists = label in _expense_accounts(space, finance_path)
    except BaseException as exc:
        errors["expense_probe"] = exc
    verdict = _gate("set_budget", envelope, "expense",
                    {"exists": bool(exists)}, errors)
    if verdict.get("action") == "refuse_expense":
        raise LifeError(f"费用科目不存在于本 Space: {label}")
    row = {"space_id": space, "account": label,
           "month": _month_gate("set_budget", envelope, month),
           "cap": str(_money_gate("set_budget", envelope, cap,
                                  "预算上限", allow_zero=False))}
    with _lock:
        state = load(_NAME, _ENV, "budgets", path)
        state["budgets"] = [b for b in state["budgets"] if not (
            b.get("space_id") == space and b.get("account") == label
            and b.get("month") == row["month"])]
        state["budgets"].append(row)
        save(_NAME, _ENV, state, path)
    return dict(row)


def monthly_report(*, space_id: str, month: str,
                   finance_path: Optional[Path] = None,
                   path: Optional[Path] = None) -> Dict[str, Any]:
    from src.ai.finance_ledger import list_entries

    envelope, space = _space_gate("monthly_report", space_id)
    period = _month_gate("monthly_report", envelope, month)
    budgets = load(_NAME, _ENV, "budgets", path)["budgets"]
    actual: Dict[str, Decimal] = {}
    # 真月末（ledger-check 2026-12-26）：旧拼 "-31" 在
    # 2/4/6/9/11 月是非法日期，账本期间界严格判定后
    # 必须给真日期；闰年算术是事实非新判定面。
    year, month = int(period[:4]), int(period[5:7])
    last = (29 if month == 2 and year % 4 == 0
            and (year % 100 != 0 or year % 400 == 0)
            else 28 if month == 2
            else 30 if month in (4, 6, 9, 11) else 31)
    for entry in list_entries(space_id=space, since=f"{period}-01",
                              until=f"{period}-{last:02d}",
                              path=finance_path):
        for line in entry["lines"]:
            actual[line["account"]] = actual.get(
                line["account"], Decimal("0")) + Decimal(line["amount"])
    same_space, same_month, over, less = [], [], [], []
    errors = {}
    for budget in budgets:
        ss = budget.get("space_id") == space
        sm = budget.get("month") == period
        same_space.append(bool(ss))
        same_month.append(bool(sm))
        flag = False
        if ss and sm and not errors:
            try:
                flag = bool(actual.get(budget["account"],
                                       Decimal("0"))
                            > Decimal(budget["cap"]))
            except BaseException as exc:
                errors["report_probe"] = exc
        over.append(flag)
    for i in range(len(budgets)):
        row = []
        for j in range(len(budgets)):
            try:
                row.append(bool(
                    budgets[i].get("account", "")
                    < budgets[j].get("account", "")))
            except BaseException as exc:
                errors.setdefault("report_probe", exc)
                row.append(False)
        less.append(row)
    verdict = _gate("monthly_report", envelope, "report",
                    {"same_space": same_space,
                     "same_month": same_month,
                     "spent_gt_cap": over,
                     "account_less": less}, errors)
    order = verdict.get("order") or []
    flags = verdict.get("over") or []
    rows = []
    for pos, idx in enumerate(order):
        budget = budgets[idx]
        spent = actual.get(budget["account"], Decimal("0"))
        cap = Decimal(budget["cap"])
        rows.append({"account": budget["account"], "cap": str(cap),
                     "actual": str(spent),
                     "remaining": str(cap - spent),
                     "over": bool(flags[pos])})
    return {"space_id": space, "month": period, "rows": rows,
            "ledger": "src/ai/finance_ledger（唯一账本，本层只做预算）"}
