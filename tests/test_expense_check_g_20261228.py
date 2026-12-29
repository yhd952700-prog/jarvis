"""Expense check G: entity/injection identity, garbage-prefix
account set, foreign-currency and truncated parse shapes."""
from src.calendar_ledger.ledger import parse_invoice_text
from src.common.ledger_value import (
    expense_account_or_none, expense_category_or_none,
    expense_merchant_or_none, ledger_account_ids_or_none,
    ledger_id_or_none)


def test_entity_injection_expense_identity_refuses():
    for value in ("alice&ampbob", "alice&copybob",
                  "alice;bob", "alice|bob", "alice,bob",
                  "[alice]", ".alice", "alice..bob"):
        assert ledger_id_or_none(value) is None, value
        assert expense_account_or_none(value) is None, value
    assert expense_category_or_none("餐饮&ampx") is None
    assert expense_merchant_or_none("星巴克&amp分店") is None
    assert ledger_id_or_none("alice") == "alice"
    assert expense_merchant_or_none("AT&T") == "AT&T"
    assert expense_category_or_none("餐饮") == "餐饮"


def test_account_ids_garbage_prefix_keeps_true():
    assert ledger_account_ids_or_none(
        ["bad/id"] * 10001 + ["alice"]) == ["alice"]
    assert ledger_account_ids_or_none(
        ["bob"] * 10001 + ["alice"]) == ["bob", "alice"]


def test_parse_foreign_currency_shapes_refuse():
    for text in ("合计 ₹123.45", "合计 123.45 INR",
                 "合计 123.45 卢比", "合计 ₺123.45",
                 "合计 123.45 AED", "合计 123.45 SGD",
                 "合计 123.45 新币", "合计 123.45 MYR",
                 "合计 123.45 马币", "合计 123.45 IDR",
                 "合计 123.45 印尼盾", "合计 123.45 PHP"):
        assert parse_invoice_text(text).amount_cents is None, text
    assert parse_invoice_text("合计 123.45").amount_cents == 12345
    assert parse_invoice_text("合计 ¥123.45").amount_cents == 12345


def test_parse_truncation_shapes_refuse():
    for text in ("合计 100元5角", "合计 5角", "金额 123.45/2",
                 "合计 123.45:00", "合计 &#49;23.45",
                 "合计 123.45,678"):
        assert parse_invoice_text(text).amount_cents is None, text
    assert parse_invoice_text("合计 123.45元整").amount_cents == 12345
    assert parse_invoice_text("合计 123.45元").amount_cents == 12345
