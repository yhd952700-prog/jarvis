"""家庭记账薄切片（生活组 B31，140cov 裁定 F）。

Actual Budget MIT 只作外部连接/信封预算格式参考，Firefly III
AGPL-3.0 拒绝嵌入；家庭账与企业账分 Space。账本唯一权威仍是
src/ai/finance_ledger（复式分录），本模块不记第二本账——只加
家庭预算层：按月给费用科目设上限，月报读 finance_ledger 分录
算实际/剩余/超支。设预算时校验科目存在于本 Space 且为费用
科目，跨 Space fail-closed。
"""
from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional

from src.life._common import LifeError, _lock, load, money, require_space, require_text, save

_NAME, _ENV = "life-household-budget.json", "JARVIS_LIFE_BUDGET_STORE"
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _month(value: Any) -> str:
    text = str(value or "").strip()
    if not _MONTH.match(text):
        raise LifeError(f"月份非法（须 YYYY-MM）: {value!r}")
    return text


def _expense_accounts(space: str, finance_path) -> set:
    from src.ai.finance_ledger import list_accounts

    return {a["name"] for a in list_accounts(space_id=space,
                                             path=finance_path)
            if a["type"] == "expense"}


def set_budget(*, space_id: str, account: str, month: str, cap: Any,
               finance_path: Optional[Path] = None,
               path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    label = require_text(account, "科目")
    if label not in _expense_accounts(space, finance_path):
        raise LifeError(f"费用科目不存在于本 Space: {label}")
    row = {"space_id": space, "account": label, "month": _month(month),
           "cap": str(money(cap, "预算上限", allow_zero=False))}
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

    space = require_space(space_id)
    period = _month(month)
    budgets = [b for b in load(_NAME, _ENV, "budgets", path)["budgets"]
               if b.get("space_id") == space and b.get("month") == period]
    actual: Dict[str, Decimal] = {}
    for entry in list_entries(space_id=space, since=f"{period}-01",
                              until=f"{period}-31", path=finance_path):
        for line in entry["lines"]:
            actual[line["account"]] = actual.get(
                line["account"], Decimal("0")) + Decimal(line["amount"])
    rows = []
    for budget in sorted(budgets, key=lambda b: b["account"]):
        spent = actual.get(budget["account"], Decimal("0"))
        cap = Decimal(budget["cap"])
        rows.append({"account": budget["account"], "cap": str(cap),
                     "actual": str(spent),
                     "remaining": str(cap - spent),
                     "over": spent > cap})
    return {"space_id": space, "month": period, "rows": rows,
            "ledger": "src/ai/finance_ledger（唯一账本，本层只做预算）"}
