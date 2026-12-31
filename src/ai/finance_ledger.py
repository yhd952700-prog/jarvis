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
import re
import threading
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

# Sole type judgement lives in ledger_value
# (account-check 2026-12-26); re-exported name kept.
from src.common.ledger_value import ACCOUNT_TYPES  # noqa: E402
__all__ = ["ACCOUNT_TYPES"]
_lock = threading.Lock()
_MONEY_SHAPE = re.compile(r"^-?\d+(\.\d+)?$")


class FinanceError(ValueError):
    """账本非法操作（fail-closed，不入账）。"""


def _require_space(space_id: Any) -> str:
    # Space id 走 ledger_value 唯一判定：旧 str() 化把
    # list 变成一个自有 Space，隔离面被垃圾值绕开。
    from src.common.ledger_value import space_id_or_none

    space = space_id_or_none(space_id)
    if space is None:
        raise FinanceError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _space_key(value: Any) -> Optional[str]:
    """Canonical identity of a stored space_id.

    Legacy rows may hold the fullwidth/NBSP spelling;
    raw comparison made them a second Space and the
    tax worksheet silently reported zero (tax-check C).
    Garbage reads None and never matches a judged query.
    """
    from src.common.ledger_value import space_id_or_none

    return space_id_or_none(value)


def _account_key(name: Any) -> str:
    """Canonical identity of a stored account name.

    Legacy rows may hold the NFD form or surrounding
    whitespace; identity is the canonical name, with
    the raw string as fallback for legacy names the
    current judgement would refuse (they stay readable
    and matchable, never silently merged).
    """
    from src.common.ledger_value import account_name_or_none

    return account_name_or_none(name) or str(name)


def _money(value: Any) -> Decimal:
    # Exact types and canonical decimal text only
    # (tax-check E): an evil str subclass forged the
    # amount through __str__, and underscore/fullwidth/
    # scientific/float spellings rode a ledger that
    # promises Decimal-exact string amounts.  Stored
    # amounts are str(Decimal) canonical, so the tax
    # face reading them back is unaffected.
    if type(value) is Decimal:
        amount = value
    elif type(value) is int:
        amount = Decimal(value)
    elif type(value) is str and _MONEY_SHAPE.match(value):
        amount = Decimal(value)
    else:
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
    _validate_rows(raw)
    return raw


def _validate_rows(raw: Dict[str, Any]) -> None:
    """存量行结构校验（ledger-check 2026-12-26）。

    旧 _load 只查根形状，行是垃圾时各读面以
    AttributeError/KeyError/InvalidOperation 崩，不是
    本模块承诺的 FinanceError fail-closed。只查不崩所需
    的结构面：memo/type/currency 存量坏值已有各自宽容
    面（导出清洗/汇总忽略/入账拒绝），不在此砖账。
    """
    from src.common.ledger_value import ledger_date_or_none

    def corrupt(what: str) -> FinanceError:
        return FinanceError(
            f"财务账本已损坏（{what} 形状非法），原文件保留。")

    for account in raw["accounts"]:
        if not isinstance(account, dict):
            raise corrupt("accounts 行")
        if not isinstance(account.get("space_id"), str) \
                or not isinstance(account.get("name"), str):
            raise corrupt("accounts 行")
    for entry in raw["entries"]:
        if not isinstance(entry, dict):
            raise corrupt("entries 行")
        if not isinstance(entry.get("space_id"), str) \
                or ledger_date_or_none(entry.get("date")) is None \
                or not isinstance(entry.get("lines"), list):
            raise corrupt("entries 行")
        for line in entry["lines"]:
            if not isinstance(line, dict) \
                    or not isinstance(line.get("account"), str):
                raise corrupt("entries 分录行")
            amount = line.get("amount")
            if isinstance(amount, bool) \
                    or not isinstance(amount, (str, int)):
                raise corrupt("entries 分录行")
            try:
                parsed = Decimal(str(amount))
            except InvalidOperation:
                raise corrupt("entries 分录行")
            if not parsed.is_finite():
                raise corrupt("entries 分录行")


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="财务账本")


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import save_ledger_state

    save_ledger_state(_store_path, state, path)


def add_account(*, space_id: str, name: str, account_type: str,
                currency: str = "USD",
                path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    from src.common.ledger_value import account_type_or_none

    kind = account_type_or_none(account_type)
    if kind is None:
        raise FinanceError(f"科目类型非法: {account_type!r}")
    # 科目名走 ledger_value 唯一判定：旧 str() 化把 list
    # 落成 repr、十万字全落盘，换行还能注入 Beancount
    # 导出假分录（memo 面已界，科目名面此前未界）。
    from src.common.ledger_value import account_name_or_none

    label = account_name_or_none(name)
    if label is None:
        raise FinanceError("科目名非法（须 100 字内单行文本）")
    # 币种走 locale_value 唯一判定：旧 upper()[:3] 把 USDD 截成 USD、
    # True 截成 TRU 静默入账；空值仍回落 USD（既有口径）。
    from src.common.locale_value import currency_code_or_none

    # Only the empty口径 falls back: falsy garbage
    # (False/0/[]) used to land as USD silently while
    # truthy garbage was refused (account-check).
    if currency is None or (isinstance(currency, str)
                            and not currency.strip()):
        code = "USD"
    else:
        code = currency_code_or_none(currency)
    if code is None:
        raise FinanceError("币种非法（须三字母代码）")
    from src.common.ledger_value import MAX_ACCOUNTS_PER_SPACE

    with _txn(path):
        state = _load(path)
        mine = [a for a in state["accounts"]
                if _space_key(a["space_id"]) == space]
        if any(_account_key(a["name"]) == label for a in mine):
            raise FinanceError(f"科目已存在: {label}")
        if len(mine) >= MAX_ACCOUNTS_PER_SPACE:
            raise FinanceError(
                f"本 Space 科目已达上限 {MAX_ACCOUNTS_PER_SPACE}")
        account = {"id": uuid4().hex[:12], "space_id": space,
                   "name": label, "type": kind,
                   "currency": code}
        state["accounts"].append(account)
        _save(state, path)
    return dict(account)


def list_accounts(*, space_id: str,
                  path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    rows = []
    for account in _load(path)["accounts"]:
        if _space_key(account.get("space_id")) == space:
            # Project known fields only (tax-check E):
            # stored extra keys (secret-shaped values,
            # giant notes) echoed verbatim on read.
            # Stored currency judged like every other
            # face (currency-check-c 2026-12-28): junk /
            # secret-shaped stored code echoed verbatim
            # here while post/trial/tax refused it;
            # shadow spelling is the same currency.
            from src.common.locale_value import (
                currency_code_or_none)
            rows.append({
                "id": account.get("id"),
                "space_id": space,
                "name": account.get("name"),
                "type": account.get("type"),
                "currency": currency_code_or_none(
                    account.get("currency")) or ""})
    return rows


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
    from src.common.ledger_value import (
        MAX_ENTRY_LINES, account_name_or_none, ledger_date_or_none)

    day = ledger_date_or_none(entry_date)
    if day is None:
        raise FinanceError(f"日期非法: {entry_date}")
    # lines 形状先判：dict/str 分录旧面以 AttributeError
    # 崩，不是 FinanceError 拒入账。
    if not isinstance(lines, list) or len(lines) < 2:
        raise FinanceError("复式分录至少两行")
    if len(lines) > MAX_ENTRY_LINES:
        raise FinanceError(f"复式分录至多 {MAX_ENTRY_LINES} 行")
    for line in lines:
        if not isinstance(line, dict) \
                or account_name_or_none(line.get("account")) is None:
            raise FinanceError("分录行非法（须含合法科目名）")
    with _txn(path):
        state = _load(path)
        known = {_account_key(a["name"])
                 for a in state["accounts"]
                 if _space_key(a["space_id"]) == space}
        # Currency judgement (currency-sweep 2026-12-26):
        # lines carry no currency of their own, so an entry
        # spanning accounts of different currencies summed
        # USD and CNY as one money and "balanced" with no
        # FX conversion anywhere. One entry, one currency.
        from src.common.locale_value import currency_code_or_none

        currencies = {}
        for a in state["accounts"]:
            if _space_key(a["space_id"]) != space:
                continue
            key = _account_key(a["name"])
            if key in currencies:
                # 存量重名科目：币种/类型归属歧义，旧面
                # dict 后写覆盖静默选一，拒入账待人工清理。
                raise FinanceError(
                    f"科目重名（存量歧义）: {a['name']}")
            currencies[key] = currency_code_or_none(
                a.get("currency"))
        parsed = []
        total = Decimal("0")
        entry_currency = None
        for line in lines:
            account = account_name_or_none(line.get("account"))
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
    # 期间界走 ledger_value 唯一判定：旧面 raw 字符串
    # 比较，since="garbage" 静默读空账、反转期间静默
    # 零汇总、非字符串 TypeError 崩。
    from src.common.ledger_value import ledger_date_or_none

    start = ledger_date_or_none(since) if since is not None else None
    if since is not None and start is None:
        raise FinanceError(f"起始日期非法: {since}")
    end = ledger_date_or_none(until) if until is not None else None
    if until is not None and end is None:
        raise FinanceError(f"结束日期非法: {until}")
    if start is not None and end is not None and start > end:
        raise FinanceError("期间反转（since 晚于 until），拒读")
    rows = []
    for entry in _load(path)["entries"]:
        if _space_key(entry.get("space_id")) != space:
            continue
        # Project known fields only (tax-check E):
        # stored extra keys echoed verbatim, and a
        # secret-shaped stored memo rode the read face
        # while the export face already cleaned it.
        from src.common.ledger_value import _secret_shaped
        from src.common.memo_value import memo_or_none

        memo = memo_or_none(entry.get("memo"))
        row = {
            "id": entry.get("id"),
            "space_id": space,
            # Stored shadow date (fullwidth/padded) is
            # the same day; raw string comparison
            # silently dropped it from the period
            # (tax-check C).
            "date": ledger_date_or_none(entry["date"]),
            "memo": (memo if memo and not _secret_shaped(memo)
                     else ""),
            "lines": [{"account": line.get("account"),
                       "amount": line.get("amount")}
                      for line in entry["lines"]]}
        rows.append(row)
    if start:
        rows = [e for e in rows if e["date"] >= start]
    if end:
        rows = [e for e in rows if e["date"] <= end]
    return sorted(rows, key=lambda e: e["date"])


def _account_meta(space: str,
                  path: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    """科目名 -> {type, currency}；存量重名歧义拒汇总。"""
    from src.common.locale_value import currency_code_or_none

    from src.common.ledger_value import account_type_or_none

    meta: Dict[str, Dict[str, Any]] = {}
    for account in list_accounts(space_id=space, path=path):
        name = _account_key(account["name"])
        if name in meta:
            raise FinanceError(f"科目重名（存量歧义）: {name}")
        meta[name] = {
            # Legacy " Income " canonicalizes; garbage
            # reads None and the tax face refuses it
            # instead of silently dropping the account.
            "type": account_type_or_none(account.get("type")),
            "currency": currency_code_or_none(
                account.get("currency"))}
    return meta


def trial_balance(*, space_id: str,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    """试算平衡：各科目余额 + 分币种总和（恒为零才健康）。

    跨币种不相加（ledger-check 2026-12-26，currency
    扫查登记残留）：多币种时 total 为 None，只给
    totals_by_currency，不冒充一个总和。
    """
    space = _require_space(space_id)
    meta = _account_meta(space, path)
    balances: Dict[str, Decimal] = {}
    totals: Dict[str, Decimal] = {}
    for entry in list_entries(space_id=space, path=path):
        for line in entry["lines"]:
            amount = Decimal(str(line["amount"]))
            key = _account_key(line["account"])
            balances[key] = (
                balances.get(key, Decimal("0")) + amount)
            info = meta.get(key)
            if info is not None and info["currency"] is None:
                raise FinanceError(
                    f"科目币种非法（须三字母代码）: "
                    f"{line['account']}")
            code = info["currency"] if info else "unknown"
            totals[code] = totals.get(code, Decimal("0")) + amount
    balanced = all(v == 0 for v in totals.values())
    total = (str(next(iter(totals.values())))
             if len(totals) == 1 else
             "0" if not totals else None)
    return {"space_id": space,
            "balances": {k: str(v) for k, v in sorted(balances.items())},
            "totals_by_currency": {
                k: str(v) for k, v in sorted(totals.items())},
            "total": total, "balanced": balanced}


def tax_worksheet(*, space_id: str, since: str, until: str,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    """报税底稿：期间收入/费用科目汇总。仅整理底稿，非税务意见。

    税表是给人看的干净底稿，歧义一律拒汇总（tax-check
    2026-12-26，与坏类型/坏币种同口径）：期间内分录引用
    本 Space 不存在的科目（存量改名/删除）旧面静默漏掉
    那笔钱、报 total_income 0；不平/单行/零额/超界存量
    分录旧面照样汇总成干净数字。期间必填且回显规范日期，
    旧面 since=None 读全史、带空白原样回显。多币种逐
    科目数带币种归属（by_currency 内 income/expense），
    顶层 income/expense 混币种无标注、相加即跨币种。
    """
    space = _require_space(space_id)
    from src.common.ledger_value import (
        MAX_ENTRY_LINES, account_name_or_none,
        ledger_date_or_none)

    start = ledger_date_or_none(since)
    if start is None:
        raise FinanceError(f"起始日期非法: {since}")
    end = ledger_date_or_none(until)
    if end is None:
        raise FinanceError(f"结束日期非法: {until}")
    meta = _account_meta(space, path)
    income: Dict[str, Decimal] = {}
    expense: Dict[str, Decimal] = {}
    # 分币种汇总：旧面把 700 CNY 与 100 USD 收入相加成
    # 800 total_income/net，无汇率换算冒充一个数。
    by_currency: Dict[str, Dict[str, Any]] = {}
    for entry in list_entries(space_id=space, since=start,
                              until=end, path=path):
        lines = entry["lines"]
        if len(lines) < 2 or len(lines) > MAX_ENTRY_LINES:
            raise FinanceError(
                "期间内分录行数非法，拒汇总（存量损坏）")
        amounts = [_money(line["amount"]) for line in lines]
        if sum(amounts, Decimal("0")) != 0:
            raise FinanceError(
                "期间内分录借贷不平，拒汇总（存量损坏）")
        entry_currency = None
        for line, amount in zip(lines, amounts):
            # Bad stored name (secret/filler/pure
            # punctuation) rode the worksheet output
            # under the raw fallback key (tax-check C).
            key = account_name_or_none(line["account"])
            if key is None:
                raise FinanceError(
                    "分录科目名非法，拒汇总（存量损坏）")
            info = meta.get(key)
            if info is None:
                # Orphan line: its type is unknowable, so
                # skipping it may drop real income/expense
                # from the worksheet (tax-check).
                raise FinanceError(
                    f"分录科目不存在于本 Space，拒汇总: "
                    f"{line['account']}")
            kind = info["type"]
            if kind is None:
                # Account exists but its type is garbage:
                # silently skipping drops real money from
                # the worksheet (account-check).
                raise FinanceError(
                    f"科目类型非法，拒汇总: {line['account']}")
            # One entry, one currency (posting face):
            # a legacy cross-currency entry balanced
            # numerically and summed clean (tax-check C).
            if info["currency"] is None:
                raise FinanceError(
                    f"科目币种非法（须三字母代码）: "
                    f"{line['account']}")
            if entry_currency is None:
                entry_currency = info["currency"]
            elif info["currency"] != entry_currency:
                raise FinanceError(
                    "期间内分录跨币种，拒汇总（存量损坏）")
            if kind not in ("income", "expense"):
                continue
            bucket = by_currency.setdefault(
                info["currency"],
                {"income": Decimal("0"), "expense": Decimal("0"),
                 "income_accounts": {}, "expense_accounts": {}})
            if kind == "income":  # 收入贷方为负，汇总取正
                income[key] = (
                    income.get(key, Decimal("0")) - amount)
                bucket["income"] -= amount
                accounts = bucket["income_accounts"]
                accounts[key] = (
                    accounts.get(key, Decimal("0")) - amount)
            else:
                expense[key] = (
                    expense.get(key, Decimal("0")) + amount)
                bucket["expense"] += amount
                accounts = bucket["expense_accounts"]
                accounts[key] = (
                    accounts.get(key, Decimal("0")) + amount)
    single = len(by_currency) <= 1
    only = next(iter(by_currency.values()),
                {"income": Decimal("0"), "expense": Decimal("0")})
    return {"space_id": space, "since": start, "until": end,
            "income": {k: str(v) for k, v in sorted(income.items())},
            "expense": {k: str(v) for k, v in sorted(expense.items())},
            "by_currency": {
                code: {"total_income": str(b["income"]),
                       "total_expense": str(b["expense"]),
                       "net": str(b["income"] - b["expense"]),
                       "income": {
                           k: str(v) for k, v in
                           sorted(b["income_accounts"].items())},
                       "expense": {
                           k: str(v) for k, v in
                           sorted(b["expense_accounts"].items())}}
                for code, b in sorted(by_currency.items())},
            "total_income": str(only["income"]) if single else None,
            "total_expense": str(only["expense"]) if single else None,
            "net": (str(only["income"] - only["expense"])
                    if single else None),
            "disclaimer": "底稿整理，非专业税务意见，不自动申报"}


def export_beancount(*, space_id: str,
                     path: Optional[Path] = None) -> str:
    """导出 Beancount 文本格式（互操作，借格式不引 GPL 代码）。"""
    space = _require_space(space_id)
    from src.common.ledger_value import name_for_export
    from src.common.locale_value import currency_code_or_none
    from src.common.memo_value import memo_for_export

    out: List[str] = []
    currencies: Dict[str, Optional[str]] = {}
    for account in list_accounts(space_id=space, path=path):
        # 存量科目名/币种清洗：换行不得注入假分录行，
        # 非法币种省略不原样外递。重名旧面 dict 覆盖
        # 静默选一币种并导出两条 open，现与入账/汇总
        # 同口径拒导出待人工清理。
        key = _account_key(account["name"])
        if key in currencies:
            raise FinanceError(f"科目重名（存量歧义）: {key}")
        code = currency_code_or_none(account.get("currency"))
        currencies[key] = code
        line = f"2000-01-01 open {name_for_export(account['name'])}"
        out.append(f"{line} {code}" if code else line)
    for entry in list_entries(space_id=space, path=path):
        memo = memo_for_export(entry.get("memo"))
        out.append(f'{entry["date"]} * "{memo}"')
        for line in entry["lines"]:
            # 分录行带币种：多币种账本导出不再靠猜。
            code = currencies.get(_account_key(line["account"]))
            posting = (f"  {name_for_export(line['account'])}  "
                       f"{line['amount']}")
            out.append(f"{posting} {code}" if code else posting)
    return "\n".join(out) + "\n"
