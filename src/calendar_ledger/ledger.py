"""记账：自研薄封装。最小闭环：发票/收据拍照 -> OCR -> 记一笔 -> 按月汇总。

没有引任何记账框架：核心就是\"OCR 文字 -> 结构化（金额/日期/商家）->
本地 SQLite -> 按月汇总\"，这几步用 RapidOCR + 本模块就能做。

金额以**分**存（整数），避免浮点误差。OCR 识别可能错，解析出的金额
只是\"草稿\"：前端建账时必须能改，记账页标明\"识别结果请核对\"。

双引擎 118A：发票草稿判定（金额候选优先序/max 选取/round
half-even 转分、首个日期匹配有效性、商家行选取、分类首命中序）
与月汇总聚合唯一权威在 TS 核心
sidecar/src/ledger-judgement.ts（IPC ledger.judgement，
global_legacy 信封），本模块只提取 typed facts（分类命中布尔、
金额候选数值、日期年月日数值、商家行在位布尔、汇总分类不透明
码与金额数值）并按索引/码本地回填商家/分类文案——OCR 原文、
商家、分类名、关键词不进 IPC。关键词表在本模块仅作提取探针；
优先序/取整/聚合口径已删、只在 TS。核心不可用 fail-closed
抛错，不编造金额。正则提取、float 转换、SQLite 存储与账号
过滤留 Python。
"""

from __future__ import annotations

import re
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Collection, Dict, List, Optional

from src.common.data_paths import resolve_store_path
from src.common.money_amount import decimal_of_int
from src.common.ledger_value import (
    MAX_EXPENSE_CENTS,
    expense_account_or_none, expense_amount_or_none,
    expense_date_or_none,
    expense_category_or_none, expense_merchant_or_none,
    expense_note_or_none,
    expense_ocr_or_none, expense_source_or_none,
    ledger_account_ids_or_none,
    ledger_id_or_none, ledger_period_or_none,
    stored_text_or_empty)
from src.common.note_value import (
    MAX_EXPENSE_NOTE_CHARS)
from src.common.engines import data_dir
from src.common.sqlite_store import SqlitePathConnectMixin, ensure_column

#: 分类关键词提取探针表（顺序与 TS 核心首命中序一致；判定只在 TS）。
CATEGORY_KEYWORDS: Dict[str, tuple] = {
    "餐饮": ("餐", "饭", "面馆", "餐厅", "食堂", "奶茶", "咖啡", "外卖", "火锅", "烧烤"),
    "交通": ("打车", "出租", "地铁", "公交", "加油", "停车", "机票", "火车票", "高速"),
    "住宿": ("住宿", "酒店", "宾馆", "民宿"),
    "办公": ("办公", "文具", "打印", "复印", "耗材"),
    "购物": ("超市", "商场", "购物", "百货", "便利店", "服装", "商城"),
    "医疗": ("药", "医院", "诊所", "体检", "医疗"),
}


def _category_hits(haystack) -> list:
    """分类命中事实提取（首命中序判定归 TS 核心）。"""
    return [any(kw in haystack for kw in keywords)
            for keywords in CATEGORY_KEYWORDS.values()]


def _category_name(index) -> str:
    names = list(CATEGORY_KEYWORDS)
    if isinstance(index, int) and 0 <= index < len(names):
        return names[index]
    return "其他"


def guess_category(text: str) -> str:
    from src.dual_engine import ledger_judgement as contract

    haystack = text or ""
    verdict = contract.judge("guess_category", contract.GLOBAL_SPACE, {
        "category_hits": _category_hits(haystack),
    })
    return _category_name(verdict["category_index"])


_DATE_RE = re.compile(
    r"(20\d{2})[年/-](\d{1,2})[月/-](\d{1,2})"
)
#: 金额：¥/￥/元 前后带数字；也认 \"合计 123.45\" 这类写法。
_AMOUNT_RE = re.compile(
    r"(?:¥|￥|人民币|合计|总计|小计|金额|应付|实付)[^\d]{0,8}"
    r"([\d,，]+[.．]\d{1,2}|[\d,，]+)"
)
_BARE_AMOUNT_RE = re.compile(r"([\d,，]+[.．]\d{2})")
#: Foreign-currency markers: this ledger is CNY cents, a
#: dollar/euro amount must not draft as yuan (expense E).
_FOREIGN_CURRENCY = (
    "$", "€", "£", "₽", "฿", "₫", "₹", "₺", "₪", "₩", "ZŁ",
    "USD", "EUR",
    "GBP", "HKD", "JPY", "AUD", "CAD", "KRW", "VND", "CHF",
    "THB", "RUB", "INR", "AED", "SGD", "MYR", "IDR", "PHP",
    "NZD", "CZK", "PLN", "HUF", "ILS", "ZAR", "SEK", "NOK",
    "DKK",
    "美元", "欧元", "英镑", "港币", "港元", "日元", "円",
    "韩元", "泰铢", "卢布", "瑞士法郎", "越南盾", "卢比",
    "里拉", "迪拉姆", "新币", "马币", "印尼盾", "比索",
    "新西兰元", "台币", "新台币", "瑞典克朗", "挪威克朗",
    "丹麦克朗", "南非兰特", "捷克克朗", "波兰兹罗提",
    "匈牙利福林", "以色列谢克尔")


@dataclass(frozen=True)
class ParsedInvoice:
    """从 OCR 文字里解析出的发票字段（草稿，必须人工核对）。"""

    amount_cents: Optional[int]
    occurred_on: Optional[date]
    merchant: str
    category: str
    raw_text: str


def _candidate_facts(values) -> list:
    """金额候选数值事实（float 转换留 Python，选取判定归 TS）。"""
    facts = []
    for value in values:
        number = float(value.replace(",", ""))
        if number == float("inf"):
            facts.append({"kind": "inf"})
        else:
            facts.append({"kind": "finite", "value": number})
    return facts


def parse_invoice_text(text: str) -> ParsedInvoice:
    """OCR 文字 -> 发票草稿。解析不出金额时 ``amount_cents`` 为 None。

    判定归 TS 核心（ledger.judgement）；本函数只做 typed
    facts 提取与文案回填，核心不可用 fail-closed。"""
    from src.dual_engine import ledger_judgement as contract

    if type(text) is not str:
        text = ""
    raw = text[:20000].strip()

    def _candidates(pattern):
        out = []
        for m in pattern.finditer(raw):
            value = m.group(1)
            # Negative/accounting amounts are not positive
            # expenses (expense check B): a minus or opening
            # paren before the digits must not flip sign.
            before = raw[max(0, m.start(1) - 3):m.start(1)]
            if any(c in before for c in "-\u2212\uff0d("):
                continue
            # Fullwidth separators are the same amount
            # (expense check E): 1，234.56 / 123．45 read
            # true, not truncated to 1 / 123 yuan.
            normalized = unicodedata.normalize("NFKC", value)
            # Garbage comma grouping (1,2,3.45) is not an amount.
            int_part = normalized.split(".")[0]
            if "," in int_part and not re.fullmatch(
                    r"\d{1,3}(,\d{3})+", int_part):
                continue
            # Foreign currency is not a yuan expense draft:
            # marker in the label gap, right before a bare
            # amount, or right after the digits.
            # Fullwidth/lowercase markers are the same
            # currency (expense check F): ＄ / usd drafted
            # as yuan beside the judged $ / USD.
            gap = unicodedata.normalize(
                "NFKC", raw[m.start():m.start(1)]).upper()
            before_long = unicodedata.normalize(
                "NFKC", raw[max(0, m.start(1) - 8):m.start(1)]).upper()
            after_long = unicodedata.normalize(
                "NFKC", raw[m.end(1):m.end(1) + 8]).upper()
            if any(mark in gap for mark in _FOREIGN_CURRENCY) \
                    or any(mark in before_long[-4:]
                           for mark in _FOREIGN_CURRENCY) \
                    or any(after_long.lstrip().startswith(mark)
                           for mark in _FOREIGN_CURRENCY):
                continue
            # Amount shape (expense check D): ".50" must not
            # inflate to 50 yuan (the label gap ate the dot),
            # "10.999" must not truncate to 10.99, and a zero
            # or beyond-ceiling draft is not an expense amount
            # add() could ever accept.
            if before.endswith("."):
                continue
            after = raw[m.end(1):m.end(1) + 1]
            if after.isdigit():
                continue
            # Truncated / non-amount shapes (expense E):
            # percent, underscore/e-notation, a second dot,
            # space-thousands and a date year are not the
            # expense amount they prefix.
            after2 = raw[m.end(1):m.end(1) + 2]
            if after and after in "%％_年月日角分":
                continue
            # Continuation truncation (expense check G):
            # 100<yuan>5<jiao> / 123.45/2 / 123.45:00 /
            # 123.45,678 drafted the prefix as the amount,
            # and an entity digit before the candidate
            # (&#49;23.45) drafted 23.45 beside 123.45.
            if re.match(r"元\d", raw[m.end(1):m.end(1) + 2]):
                continue
            if after in "/:," and after2[1:2].isdigit():
                continue
            # Operator continuation (expense check H):
            # 123.45-2 / +2 / ×2 / *2 / ÷2 / ~2 drafted
            # the prefix beside the judged /2 / :00 shapes.
            if after in "-+×*÷~" and after2[1:2].isdigit():
                continue
            if re.search(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+"
                         r"|[A-Za-z][A-Za-z0-9]*);$",
                         raw[max(0, m.start(1) - 12):m.start(1)]):
                continue
            if after == ";" and "&" in before_long:
                continue
            if after in ".．eE" and after2[1:2].isdigit():
                continue
            if re.match(r" \d{3}([.．]\d{1,2})?(?!\d)",
                        raw[m.end(1):m.end(1) + 8]):
                continue
            # NBSP/narrow-space/apostrophe thousands are
            # the same truncation (expense check F):
            # 1<NBSP>234.56 drafted as 1 yuan.
            if re.match(r"[\u00a0\u202f']\d{3}([.．]\d{1,2})?(?!\d)",
                        raw[m.end(1):m.end(1) + 8]):
                continue
            if pattern is _BARE_AMOUNT_RE and re.search(
                    r"\d\s$", before_long) \
                    and len(int_part.replace(",", "")) == 3:
                continue
            if re.search(r"\d[\u00a0\u202f']$",
                         raw[max(0, m.start(1) - 8):m.start(1)]):
                continue
            yuan, _, frac = normalized.partition(".")
            cents = int(yuan.replace(",", "")) * 100 + int(
                (frac + "00")[:2])
            if not 0 < cents <= MAX_EXPENSE_CENTS:
                continue
            out.append(normalized)
        return out

    labeled = _candidates(_AMOUNT_RE)
    bare = _candidates(_BARE_AMOUNT_RE)
    match = _DATE_RE.search(raw)
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    verdict = contract.judge("parse_invoice", contract.GLOBAL_SPACE, {
        "labeled": _candidate_facts(labeled),
        "bare": _candidate_facts(bare),
        "date": ({"year": int(match.group(1)),
                  "month": int(match.group(2)),
                  "day": int(match.group(3))} if match else None),
        "merchant_lines": [
            {"has_date": bool(_DATE_RE.search(line)),
             "has_amount": bool(_AMOUNT_RE.search(line))}
            for line in lines[:3]
        ],
        "category_hits": _category_hits(raw),
    })
    if verdict["amount_overflow"]:
        raise OverflowError("cannot convert float infinity to integer")
    amount_cents = (int(verdict["amount_cents"])
                    if verdict["amount_cents"] is not None else None)
    occurred = None
    if verdict["occurred_on"] is not None:
        occurred = date(verdict["occurred_on"]["year"],
                        verdict["occurred_on"]["month"],
                        verdict["occurred_on"]["day"])
    merchant = ""
    if verdict["merchant_index"] >= 0:
        merchant = expense_merchant_or_none(
            lines[verdict["merchant_index"]][:verdict["merchant_max"]]
        ) or ""
    return ParsedInvoice(
        amount_cents=amount_cents,
        occurred_on=occurred,
        merchant=merchant,
        category=_category_name(verdict["category_index"]),
        raw_text=expense_ocr_or_none(raw) or "",
    )


@dataclass
class Expense:
    id: str
    occurred_on: date
    amount_cents: int
    category: str
    merchant: str = ""
    note: str = ""
    source: str = "manual"  # manual | ocr
    ocr_text: str = ""
    # 归属账号（2026-11-12 权限统一补）：空串 = 分账前的旧数据，默认归根账号。
    account_id: str = ""


def _store_path() -> Path:
    return Path(
        resolve_store_path(
            "ledger.db",
            data_dir() / "ledger.db",
            env_var="JARVIS_LEDGER_DB",
        )
    )


class LedgerStore(SqlitePathConnectMixin):
    """记账本机存储：一个 SQLite 文件，无云端。"""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path else _store_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS expenses (
                    id TEXT PRIMARY KEY, occurred_on TEXT NOT NULL,
                    amount_cents INTEGER NOT NULL, category TEXT NOT NULL,
                    merchant TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
                    source TEXT NOT NULL DEFAULT 'manual',
                    ocr_text TEXT NOT NULL DEFAULT '',
                    account_id TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL)"""
            )
            ensure_column(conn, "expenses", "account_id",
                          "TEXT NOT NULL DEFAULT ''")

    def add(self, expense: Expense) -> Expense:
        # Ledger check B: shape judgement in ledger_value.
        # Bool/float/str/huge amounts, a datetime occurred_on
        # (stored whole, then every read crashed), list
        # merchants and unbounded text are refused here, not
        # landed or crashed on at SQLite binding.
        amount = expense_amount_or_none(expense.amount_cents)
        if amount is None:
            raise ValueError("金额必须是大于 0 的整数分。")
        if type(expense.occurred_on) is not date or expense_date_or_none(expense.occurred_on) is None:
            raise ValueError("记账日期无效。")
        clean_id = ledger_id_or_none(expense.id)
        category = expense_category_or_none(expense.category)
        merchant = expense_merchant_or_none(expense.merchant)
        source = expense_source_or_none(expense.source)
        ocr_text = expense_ocr_or_none(expense.ocr_text)
        account_id = expense_account_or_none(expense.account_id)
        if None in (clean_id, category, merchant, source,
                    ocr_text, account_id):
            raise ValueError("记账字段无效。")
        clean_note = expense_note_or_none(expense.note)
        if clean_note is None:
            raise ValueError(
                f"记账备注无效（上限 {MAX_EXPENSE_NOTE_CHARS} 字符）。")
        expense.id = clean_id
        expense.amount_cents = amount
        expense.category = category
        expense.merchant = merchant
        expense.source = source
        expense.ocr_text = ocr_text
        expense.account_id = account_id
        expense.note = clean_note
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO expenses VALUES (?,?,?,?,?,?,?,?,?,?)",
                (expense.id, expense.occurred_on.isoformat(), expense.amount_cents,
                 expense.category, expense.merchant, expense.note, expense.source,
                 expense.ocr_text, expense.account_id,
                 datetime.now(timezone.utc).isoformat()),
            )
        return expense

    def add_from_invoice(self, parsed: ParsedInvoice, *,
                         amount_cents: Optional[int] = None,
                         occurred_on: Optional[date] = None,
                         category: Optional[str] = None,
                         merchant: Optional[str] = None,
                         note: str = "", account_id: str = "") -> Expense:
        """OCR 草稿记一笔：调用方可覆盖解析出的任何字段（人工核对后）。"""
        amount = amount_cents if amount_cents is not None else parsed.amount_cents
        if amount is None:
            raise ValueError("这张票没认出金额，请手动填金额再记。")
        # No int() truncation: 1.9 / True / "100" are refused
        # by add()'s amount judgement, not silently rewritten.
        return self.add(Expense(
            id=uuid.uuid4().hex[:16],
            occurred_on=occurred_on or parsed.occurred_on or date.today(),
            amount_cents=amount,
            category=category or parsed.category,
            merchant=merchant if merchant is not None else parsed.merchant,
            note=note, source="ocr", ocr_text=parsed.raw_text,
            account_id=account_id,
        ))

    def list(self, year: Optional[int] = None, month: Optional[int] = None,
             account_ids: Optional[Collection[str]] = None) -> List[Expense]:
        period = ledger_period_or_none(year, month)
        if period is None:
            raise ValueError("记账期间无效。")
        year, month = period
        account_ids = ledger_account_ids_or_none(account_ids)
        sql = "SELECT * FROM expenses"
        args: List[object] = []
        where: List[str] = []
        if year is not None and month is not None:
            where.append("substr(occurred_on, 1, 7) = ?")
            args.append(f"{year:04d}-{month:02d}")
        elif year is not None:
            where.append("substr(occurred_on, 1, 4) = ?")
            args.append(f"{year:04d}")
        elif month is not None:
            where.append("substr(occurred_on, 6, 2) = ?")
            args.append(f"{month:02d}")
        if account_ids is not None:
            ids = account_ids
            if not ids:
                return []
            where.append("account_id IN (%s)" % ",".join("?" * len(ids)))
            args.extend(ids)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY occurred_on DESC, created_at DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, args).fetchall()
        # Stored bad rows (garbage date/amount written before
        # this judgement) are skipped, not allowed to crash
        # the whole list; text fields read cleaned.
        result = []
        for r in rows:
            expense = _row_to_expense(r)
            if expense is not None:
                result.append(expense)
        return result

    def get(self, expense_id: str) -> Optional[Expense]:
        clean_id = ledger_id_or_none(expense_id)
        if clean_id is None:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM expenses WHERE id = ?", (clean_id,)
            ).fetchone()
        if not row:
            return None
        return _row_to_expense(row)

    def delete(self, expense_id: str,
               account_ids: Optional[Collection[str]] = None) -> bool:
        expense_id = ledger_id_or_none(expense_id)
        if expense_id is None:
            return False
        account_ids = ledger_account_ids_or_none(account_ids)
        with self._connect() as conn:
            if account_ids is None:
                cur = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            else:
                ids = account_ids
                if not ids:
                    return False
                cur = conn.execute(
                    "DELETE FROM expenses WHERE id = ? AND account_id IN (%s)"
                    % ",".join("?" * len(ids)),
                    (expense_id, *ids),
                )
        return cur.rowcount > 0

    def monthly_summary(self, year: int, month: int,
                        account_ids: Optional[Collection[str]] = None) -> Dict[str, object]:
        """按月汇总：总支出、笔数、按分类小计（单位：分）。

        聚合判定归 TS 核心（ledger.judgement）；本方法只做
        账号过滤取行、typed facts 提取与分类名回填，核心
        不可用 fail-closed。"""
        from src.dual_engine import ledger_judgement as contract

        if ledger_period_or_none(year, month) is None or year is None or month is None:
            raise ValueError("记账期间无效。")
        expenses = self.list(year=year, month=month, account_ids=account_ids)
        codes: Dict[object, int] = {}
        names: list = []
        float_codes: set = set()
        huge_codes: set = set()
        rows = []
        for expense in expenses:
            if expense.category not in codes:
                codes[expense.category] = len(names)
                names.append(expense.category)
            code = codes[expense.category]
            fact = _amount_fact(expense.amount_cents,
                                left_float=code in float_codes)
            if fact["kind"] != "int":
                if code in huge_codes:
                    raise OverflowError(
                        "int too large to convert to float")
                float_codes.add(code)
            elif code in float_codes and not _fits_float(fact):
                raise OverflowError(
                    "int too large to convert to float")
            elif not _fits_float(fact):
                huge_codes.add(code)
            rows.append({"category_code": code, "amount": fact})
        verdict = contract.judge("monthly_summary", contract.GLOBAL_SPACE, {
            "rows": rows,
        })
        if verdict["amount_overflow"]:
            raise OverflowError("int too large to convert to float")
        return {
            "year": year, "month": month,
            "total_cents": _amount_value(verdict["total"]),
            "count": verdict["count"],
            "by_category_cents": {
                names[row["category_code"]]: _amount_value(row["amount"])
                for row in verdict["by_category"]
            },
        }


def _row_to_expense(row) -> Optional[Expense]:
    """Stored row -> Expense, or None for a poisoned row.

    Identity/date/amount garbage skips the row (it cannot be
    read as money); text fields clean to defaults so one
    blob category does not hide the amount from summaries.
    """
    expense_id = ledger_id_or_none(row["id"])
    occurred = expense_date_or_none(row["occurred_on"])
    amount = expense_amount_or_none(row["amount_cents"])
    if expense_id is None or occurred is None or amount is None:
        return None
    category = expense_category_or_none(row["category"]) or "其他"
    source = expense_source_or_none(row["source"]) or "manual"
    account_id = ""
    if "account_id" in row.keys():
        account_id = expense_account_or_none(row["account_id"]) or ""
    return Expense(
        id=expense_id, occurred_on=date.fromisoformat(occurred),
        amount_cents=amount, category=category,
        merchant=expense_merchant_or_none(row["merchant"]) or "",
        note=stored_text_or_empty(row["note"]),
        source=source,
        ocr_text=stored_text_or_empty(row["ocr_text"]),
        account_id=account_id,
    )


def _amount_fact(value, *, left_float: bool = False) -> dict:
    """汇总金额数值事实（分类名/原文不进 IPC）。"""
    if type(value) is bool:
        return {"kind": "int", "value": "1" if value else "0"}
    if type(value) is int and value.bit_length() <= 4096:
        return {"kind": "int", "value": decimal_of_int(value)}
    if type(value) is not float:
        # 与旧聚合 0 + amount 同形报错，不静默转换异类金额。
        raise TypeError(
            "unsupported operand type(s) for +: "
            f"'{'float' if left_float else 'int'}' and "
            f"'{type(value).__name__}'")
    number = float(value)
    if number != number:
        return {"kind": "nan"}
    if number == float("inf"):
        return {"kind": "inf"}
    if number == float("-inf"):
        return {"kind": "neg_inf"}
    return {"kind": "float", "value": number}


def _amount_value(fact):
    if fact["kind"] == "int":
        return int(fact["value"])
    if fact["kind"] == "nan":
        return float("nan")
    if fact["kind"] == "inf":
        return float("inf")
    if fact["kind"] == "neg_inf":
        return float("-inf")
    return float(fact["value"])


def _fits_float(fact) -> bool:
    try:
        float(int(fact["value"]))
    except OverflowError:
        return False
    return True
