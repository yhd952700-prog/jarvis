from datetime import date
import pytest
from src.calendar_ledger.ledger import Expense, LedgerStore, parse_invoice_text
from src.common.ledger_value import expense_date_or_none, expense_source_or_none

def test_source_vocab_shadow():
    assert expense_source_or_none('ｍanual') == 'manual'
    assert expense_source_or_none(' OCR ') == 'ocr'
    assert expense_source_or_none('banana') is None

def test_expense_date_range():
    assert expense_date_or_none('2026-01-01') == '2026-01-01'
    assert expense_date_or_none('9999-01-01') is None
    assert expense_date_or_none('1899-12-31') is None
    assert expense_date_or_none(date(2201,1,1)) is None

def test_store_shadow_id_and_invisible_date(tmp_path):
    s = LedgerStore(tmp_path/'l.db')
    s.add(Expense(id='ａlice-1', occurred_on=date(2026,1,1), amount_cents=100, category='餐饮', account_id='ａlice'))
    assert s.get('ａlice-1') is not None
    assert s.delete('ａlice-1') is True
    with pytest.raises(ValueError):
        s.add(Expense(id='future', occurred_on=date(9999,1,1), amount_cents=100, category='餐饮'))
    with pytest.raises(ValueError):
        s.add(Expense(id='bad-src', occurred_on=date(2026,1,1), amount_cents=100, category='餐饮', source='banana'))

def test_summary_requires_year(tmp_path):
    s = LedgerStore(tmp_path/'l.db')
    with pytest.raises(ValueError):
        s.monthly_summary(None, 1)

def test_parse_negative_and_garbage_not_positive():
    assert parse_invoice_text('合计 -100.00').amount_cents is None
    assert parse_invoice_text('合计 (100.00)').amount_cents is None
    assert parse_invoice_text('合计 1,2,3.45').amount_cents is None
    assert parse_invoice_text('合计 1,234.45').amount_cents == 123445

def test_parse_merchant_cleaned():
    p = parse_invoice_text('\u3164商店\n合计 10.00')
    assert p.merchant == ''
    assert p.amount_cents == 1000
