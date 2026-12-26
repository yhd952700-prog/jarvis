"""财务最小复式账本一期（九能力审计 2026-12-21，组1裁定）。

审计证据：Beancount GPL-2.0 / Firefly III AGPL / GnuCash GPL /
hledger GPL 均不可嵌入，Actual Budget MIT 为个人信封预算非企业账
——无合适成熟可嵌入实现，故自研最小复式账本，借 Beancount 文本
格式作导出互操作。报税只做底稿整理（期间收支汇总），不冒充
专业税务意见、不自动申报。

不变量：每笔分录借贷必平（Decimal 精确，差额非零拒入账）；
Space 物理隔离（每条记录带 space_id，跨 Space 不可见）；
金额以字符串存 Decimal，绝不用 float 记账。
"""
from __future__ import annotations

import json
import threading
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

ACCOUNT_TYPES = ("asset", "liability", "equity", "income", "expense")
_lock = threading.Lock()


class FinanceError(ValueError):
    """账本非法操作（fail-closed，不入账）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise FinanceError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _money(value: Any) -> Decimal:
    if isinstance(value, bool):
        raise FinanceError(f"金额非法: {value!r}")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise FinanceError(f"金额非法: {value!r}")
    if not amount.is_finite() or abs(amount) > Decimal("1e15"):
        raise FinanceError(f"金额非法: {value!r}")
    if amount == 0:
        raise FinanceError("金额不能为零")
    return amount


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "finance-ledger.json", env_var="JARVIS_FINANCE_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    FinanceError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"accounts": [], "entries": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise FinanceError(
            f"财务账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise FinanceError(
            "财务账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise FinanceError("财务账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("accounts", []), list):
        raise FinanceError("财务账本已损坏（accounts 形状非法），原文件保留。")
    if not isinstance(raw.setdefault("entries", []), list):
        raise FinanceError("财务账本已损坏（entries 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="财务账本")


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def add_account(*, space_id: str, name: str, account_type: str,
                currency: str = "USD",
                path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    if account_type not in ACCOUNT_TYPES:
        raise FinanceError(f"科目类型非法: {account_type}")
    label = str(name or "").strip()
    if not label:
        raise FinanceError("科目名不能为空")
    # 币种走 locale_value 唯一判定：旧 upper()[:3] 把 USDD 截成 USD、
    # True 截成 TRU 静默入账；空值仍回落 USD（既有口径）。
    from src.common.locale_value import currency_code_or_none

    code = currency_code_or_none(currency) if currency else "USD"
    if code is None:
        raise FinanceError(f"币种非法（须三字母代码）: {currency!r}")
    with _txn(path):
        state = _load(path)
        if any(a["space_id"] == space and a["name"] == label
               for a in state["accounts"]):
            raise FinanceError(f"科目已存在: {label}")
        account = {"id": uuid4().hex[:12], "space_id": space,
                   "name": label, "type": account_type,
                   "currency": code}
        state["accounts"].append(account)
        _save(state, path)
    return dict(account)


def list_accounts(*, space_id: str,
                  path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    return [dict(a) for a in _load(path)["accounts"]
            if a.get("space_id") == space]


def post_entry(*, space_id: str, entry_date: str, memo: str,
               lines: List[Dict[str, Any]],
               path: Optional[Path] = None) -> Dict[str, Any]:
    """入账一笔复式分录：lines=[{account, amount}]，正借负贷，和须为零。"""
    space = _require_space(space_id)
    # 备忘走 memo_value 唯一判定：旧 str(memo or "")[:200] 静默截断
    # 并把非字符串 str() 化入账，换行还能注入 Beancount 导出行。
    from src.common.memo_value import memo_or_none

    clean_memo = memo_or_none(memo)
    if clean_memo is None:
        raise FinanceError("备忘非法（须 200 字内单行文本）")
    try:
        day = date.fromisoformat(str(entry_date)).isoformat()
    except ValueError:
        raise FinanceError(f"日期非法: {entry_date}")
    if not lines or len(lines) < 2:
        raise FinanceError("复式分录至少两行")
    with _txn(path):
        state = _load(path)
        known = {a["name"] for a in state["accounts"]
                 if a["space_id"] == space}
        # Currency judgement (currency-sweep 2026-12-26):
        # lines carry no currency of their own, so an entry
        # spanning accounts of different currencies summed
        # USD and CNY as one money and "balanced" with no
        # FX conversion anywhere. One entry, one currency.
        from src.common.locale_value import currency_code_or_none

        currencies = {
            a["name"]: currency_code_or_none(a.get("currency"))
            for a in state["accounts"] if a["space_id"] == space}
        parsed = []
        total = Decimal("0")
        entry_currency = None
        for line in lines:
            account = str(line.get("account") or "").strip()
            if account not in known:
                raise FinanceError(f"科目不存在于本 Space: {account}")
            code = currencies.get(account)
            if code is None:
                raise FinanceError(
                    f"科目币种非法（须三字母代码）: {account}")
            if entry_currency is None:
                entry_currency = code
            elif code != entry_currency:
                raise FinanceError(
                    f"分录跨币种（{entry_currency} 与 {code}），"
                    "无汇率换算，拒入账")
            amount = _money(line.get("amount"))
            total += amount
            parsed.append({"account": account, "amount": str(amount)})
        if total != 0:
            raise FinanceError(f"借贷不平，差额 {total}，拒入账")
        entry = {"id": uuid4().hex[:12], "space_id": space,
                 "date": day, "memo": clean_memo,
                 "lines": parsed}
        state["entries"].append(entry)
        _save(state, path)
    return dict(entry)


def list_entries(*, space_id: str, since: Optional[str] = None,
                 until: Optional[str] = None,
                 path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    rows = [dict(e) for e in _load(path)["entries"]
            if e.get("space_id") == space]
    if since:
        rows = [e for e in rows if e["date"] >= since]
    if until:
        rows = [e for e in rows if e["date"] <= until]
    return sorted(rows, key=lambda e: e["date"])


def trial_balance(*, space_id: str,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    """试算平衡：各科目余额 + 总和（恒为零才健康）。"""
    space = _require_space(space_id)
    balances: Dict[str, Decimal] = {}
    for entry in list_entries(space_id=space, path=path):
        for line in entry["lines"]:
            balances[line["account"]] = (
                balances.get(line["account"], Decimal("0"))
                + Decimal(line["amount"]))
    total = sum(balances.values(), Decimal("0"))
    return {"space_id": space,
            "balances": {k: str(v) for k, v in sorted(balances.items())},
            "total": str(total), "balanced": total == 0}


def tax_worksheet(*, space_id: str, since: str, until: str,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    """报税底稿：期间收入/费用科目汇总。仅整理底稿，非税务意见。"""
    space = _require_space(space_id)
    types = {a["name"]: a["type"]
             for a in list_accounts(space_id=space, path=path)}
    income: Dict[str, Decimal] = {}
    expense: Dict[str, Decimal] = {}
    for entry in list_entries(space_id=space, since=since,
                              until=until, path=path):
        for line in entry["lines"]:
            kind = types.get(line["account"])
            amount = Decimal(line["amount"])
            if kind == "income":  # 收入贷方为负，汇总取正
                income[line["account"]] = (
                    income.get(line["account"], Decimal("0")) - amount)
            elif kind == "expense":
                expense[line["account"]] = (
                    expense.get(line["account"], Decimal("0")) + amount)
    total_income = sum(income.values(), Decimal("0"))
    total_expense = sum(expense.values(), Decimal("0"))
    return {"space_id": space, "since": since, "until": until,
            "income": {k: str(v) for k, v in sorted(income.items())},
            "expense": {k: str(v) for k, v in sorted(expense.items())},
            "total_income": str(total_income),
            "total_expense": str(total_expense),
            "net": str(total_income - total_expense),
            "disclaimer": "底稿整理，非专业税务意见，不自动申报"}


def export_beancount(*, space_id: str,
                     path: Optional[Path] = None) -> str:
    """导出 Beancount 文本格式（互操作，借格式不引 GPL 代码）。"""
    space = _require_space(space_id)
    out: List[str] = []
    for account in list_accounts(space_id=space, path=path):
        out.append(f"2000-01-01 open {account['name']} "
                   f"{account['currency']}")
    from src.common.memo_value import memo_for_export

    for entry in list_entries(space_id=space, path=path):
        memo = memo_for_export(entry.get("memo"))
        out.append(f'{entry["date"]} * "{memo}"')
        for line in entry["lines"]:
            out.append(f"  {line['account']}  {line['amount']}")
    return "\n".join(out) + "\n"
