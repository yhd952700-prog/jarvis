"""Expense check H: variant/namespace/leet identity, labelled
PII, bare-email keep, detail synonym keys, foreign currency
and operator-truncation parse shapes."""
from src.calendar_ledger.ledger import parse_invoice_text
from src.common.ledger_value import (
    expense_account_or_none, expense_category_or_none,
    expense_merchant_or_none, expense_note_or_none,
    expense_ocr_or_none, ledger_detail_or_none,
    ledger_id_or_none)


def test_variant_namespace_leet_identity_refuses():
    for value in ("alice•bob", "alice⁄bob", "human密alice",
                  "role\U0001f600alice", "nu11", "n0ne",
                  "undef1ned", "gl0bal_legacy", "[alice]",
                  "alice•", "alice。"):
        assert ledger_id_or_none(value) is None, value
        assert expense_account_or_none(value) is None, value
        assert expense_category_or_none(value) is None, value
        assert expense_merchant_or_none(value) is None, value
    assert ledger_id_or_none("alice") == "alice"
    assert ledger_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert expense_account_or_none("alice@example.com") == \
        "alice@example.com"
    assert expense_merchant_or_none("AT&T") == "AT&T"
    assert expense_merchant_or_none("星巴克（分店）") == "星巴克(分店)"
    assert expense_category_or_none("餐饮") == "餐饮"
    assert expense_category_or_none("CON") == "CON"


def test_labelled_pii_synonym_secret_refuses():
    for value in ("身份证号-110101199001011234",
                  "magic_link-abc123", "invite_code-abc123",
                  "credit-score-750", "取件码-123456",
                  "passw0rd", "s3cret", "t0ken"):
        assert ledger_id_or_none(value) is None, value
        assert expense_category_or_none(value) is None, value
        assert expense_merchant_or_none(value) is None, value
        assert expense_note_or_none(value) is None, value
        assert expense_ocr_or_none(value) is None, value
    assert expense_note_or_none("信用分 750") is None
    assert expense_note_or_none("普通备注") == "普通备注"
    assert expense_note_or_none("alice@example.com") == \
        "alice@example.com"
    assert expense_merchant_or_none("password-manager") == \
        "password-manager"
    assert expense_category_or_none("magic_link") == "magic_link"
    assert expense_ocr_or_none("合计 123.45") == "合计 123.45"


def test_detail_synonym_pii_shadow_keys_refuse():
    for detail in ({"magic_link": "x"}, {"invite_code": "x"},
                   {"passw0rd": "x"}, {"voter_id": "x"},
                   {"credit_score": 750}, {"身份证号": "x"},
                   {"4uthor": "a", "author": "b"},
                   {"nested": {"magic_link": "x"}}):
        assert ledger_detail_or_none(detail) is None, detail
    assert ledger_detail_or_none(
        {"author": "a", "token_count": 3, "name": "n"}) == \
        {"author": "a", "token_count": 3, "name": "n"}


def test_parse_foreign_currency_shapes_refuse():
    for text in ("合计 123.45 NZD", "合计 123.45 CZK",
                 "合计 123.45 PLN", "合计 123.45 HUF",
                 "合计 123.45 ILS", "合计 123.45 ZAR",
                 "合计 123.45 SEK", "合计 123.45 NOK",
                 "合计 123.45 DKK", "合计 ₪123.45",
                 "合计 zł123.45", "合计 ₩123.45",
                 "合计 123.45 新西兰元", "合计 123.45 台币",
                 "合计 123.45 新台币", "合计 123.45 瑞典克朗",
                 "合计 123.45 南非兰特"):
        assert parse_invoice_text(text).amount_cents is None, text
    assert parse_invoice_text("合计 123.45").amount_cents == 12345
    assert parse_invoice_text("合计 ¥123.45").amount_cents == 12345


def test_parse_operator_truncation_refuses():
    for text in ("合计 123.45-2", "合计 123.45+2",
                 "合计 123.45×2", "合计 123.45*2",
                 "合计 123.45÷2", "合计 123.45~2"):
        assert parse_invoice_text(text).amount_cents is None, text
    assert parse_invoice_text("合计 123.45元").amount_cents == 12345
