"""Expense check E: enclosing/PUA shadow labels and parse
amount truncation / foreign-currency / percent / date shapes."""
from src.calendar_ledger.ledger import parse_invoice_text
from src.common.ledger_value import (
    expense_account_or_none,
    expense_category_or_none,
    expense_merchant_or_none,
    expense_ocr_or_none,
    expense_source_or_none,
    ledger_id_or_none,
)

SHADOWS = ("alice\u20d0", "alice\ue000", "alice\u0378")


def test_enclosing_pua_unassigned_expense_faces_refuse():
    for value in SHADOWS:
        assert ledger_id_or_none(value) is None
        assert expense_account_or_none(value) is None
        assert expense_category_or_none(value) is None
        assert expense_merchant_or_none(value) is None
    assert expense_ocr_or_none("合计 100 \ue000") is None
    assert expense_ocr_or_none("a\u20d0b") is None
    assert expense_source_or_none("manual\u20d0") is None
    # Real labels keep: combining accent, Chinese, plain OCR.
    assert expense_merchant_or_none("café") == "café"
    assert expense_category_or_none("餐饮") == "餐饮"
    assert expense_ocr_or_none("星巴克\n合计 35.50") is not None
    assert expense_source_or_none("manual") == "manual"


def test_parse_fullwidth_separators_read_true_amount():
    assert parse_invoice_text("合计 1，234.56").amount_cents == 123456
    assert parse_invoice_text("合计 123．45").amount_cents == 12345
    assert parse_invoice_text("合计 1,234.56").amount_cents == 123456


def test_parse_truncated_amount_shapes_refuse():
    for text in ("合计 1 234.56", "合计 10_000", "合计 1e3",
                 "合计 10.5.5", "合计 100%"):
        assert parse_invoice_text(text).amount_cents is None, text


def test_parse_foreign_currency_not_yuan_expense():
    for text in ("合计 $100.00", "合计 €100.00", "合计 HK$100.00",
                 "合计 100 USD", "合计 100美元", "$100.00"):
        assert parse_invoice_text(text).amount_cents is None, text
    assert parse_invoice_text("合计 ¥100.00").amount_cents == 10000
    assert parse_invoice_text("合计 100元").amount_cents == 10000
    assert parse_invoice_text("合计 人民币100.00").amount_cents == 10000


def test_parse_date_not_amount():
    p = parse_invoice_text("合计日期 2026年12月28日")
    assert p.amount_cents is None
    assert str(p.occurred_on) == "2026-12-28"
