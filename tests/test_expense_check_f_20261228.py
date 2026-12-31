"""Expense check F: percent-encoded identity, split-secret
OCR/note, foreign-currency and truncated parse shapes."""
from src.calendar_ledger.ledger import parse_invoice_text
from src.common.ledger_value import (
    expense_account_or_none,
    expense_note_or_none,
    expense_ocr_or_none,
    ledger_id_or_none,
)

TOK = "a" * 24


def test_percent_encoded_expense_identity_refuses():
    for value in ("alice%3aads", "alice%2fbob", "%61lice",
                  "alice%3Aads"):
        assert ledger_id_or_none(value) is None
        assert expense_account_or_none(value) is None
    assert ledger_id_or_none("alice") == "alice"
    assert ledger_id_or_none("100%") == "100%"


def test_split_secret_ocr_and_note_refuse():
    assert expense_ocr_or_none(f"s@k-{TOK}") is None
    assert expense_ocr_or_none(f"s#k-{TOK}") is None
    assert expense_note_or_none(f"s.k-{TOK}") is None
    assert expense_note_or_none(f"sk-{TOK}") is None
    assert expense_note_or_none("备注\ue000") is None
    assert expense_note_or_none("\u0301备注") is None
    assert expense_note_or_none("午餐备注") == "午餐备注"
    assert expense_ocr_or_none("星巴克\n合计 35.50") is not None


def test_parse_foreign_currency_shapes_refuse():
    for text in ("合计 ＄123.45", "金额 123.45 usd",
                 "合计 123.45円", "合计 123.45 KRW",
                 "合计 123.45 韩元", "合计 123.45 泰铢",
                 "合计 ฿123.45", "合计 123.45 VND",
                 "合计 ₫123.45", "合计 123.45₫",
                 "合计 123.45 卢布", "合计 123.45 CHF",
                 "合计 123.45 瑞士法郎"):
        assert parse_invoice_text(text).amount_cents is None, text
    assert parse_invoice_text("合计 123.45").amount_cents == 12345
    assert parse_invoice_text("合计 ¥123.45").amount_cents == 12345


def test_parse_sign_and_thousands_truncation_refuse():
    for text in ("合计 －123.45", "合计 1\u00a0234.56",
                 "合计 1'234.56", "合计 1\u202f234.56"):
        assert parse_invoice_text(text).amount_cents is None, text
    assert parse_invoice_text("合计 1,234.56").amount_cents == 123456
