from datetime import date

import pytest

from src.calendar_ledger.ledger import Expense, LedgerStore, parse_invoice_text
from src.common.ledger_value import (
    expense_account_or_none,
    expense_category_or_none,
    expense_merchant_or_none,
    ledger_id_or_none,
)


def test_reserved_placeholder_expense_faces_refuse():
    for value in ("null", "none", "undefined", "n/a", "NULL", "ｎｕｌｌ"):
        assert ledger_id_or_none(value) is None
        assert expense_category_or_none(value) is None
        assert expense_merchant_or_none(value) is None
        assert expense_account_or_none(value) is None
    assert expense_category_or_none("餐饮") == "餐饮"
    assert expense_merchant_or_none("café") == "café"
    assert expense_merchant_or_none("null corp") == "null corp"


def test_windows_alias_expense_identity_refuses():
    for value in ("CON", "con.txt", "nul", "COM1", "a/b", "a\\b", "id.", "id:ads"):
        assert ledger_id_or_none(value) is None
        assert expense_account_or_none(value) is None
    assert ledger_id_or_none("alice-1") == "alice-1"
    assert expense_account_or_none("") == ""
    # Category/merchant are labels, not path identities.
    assert expense_category_or_none("CON") == "CON"


def test_store_reserved_and_alias_rows_refuse(tmp_path):
    store = LedgerStore(tmp_path / "l.db")
    base = dict(occurred_on=date(2026, 1, 1), amount_cents=100, category="餐饮")
    for kw in (dict(id="null"), dict(id="e2", category="null"),
               dict(id="e3", merchant="undefined"),
               dict(id="e4", account_id="none"), dict(id="CON")):
        with pytest.raises(ValueError):
            store.add(Expense(**{**base, **kw}))
    store.add(Expense(id="ok-1", **base))
    assert [e.id for e in store.list()] == ["ok-1"]


def test_parse_amount_shape_not_inflated_or_truncated():
    assert parse_invoice_text("合计 .50").amount_cents is None
    assert parse_invoice_text("合计 10.999").amount_cents is None
    assert parse_invoice_text("合计 0.00").amount_cents is None
    assert parse_invoice_text("合计 10000000000000.01").amount_cents is None
    assert parse_invoice_text("合计 10000000000000.00").amount_cents == 10 ** 15
    assert parse_invoice_text("合计 1,234.45").amount_cents == 123445
    assert parse_invoice_text("null\n合计 10.00").merchant == ""
