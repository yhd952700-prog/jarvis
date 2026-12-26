"""Account check 2026-12-26: chart-of-accounts faces judged.

登记: docs/ACCOUNT-CHECK-20261226.md
"""
from __future__ import annotations

import json
import unicodedata

import pytest

from src.ai import finance_ledger as fin
from src.common import ledger_value


def _seed(path, accounts, entries=()):
    path.write_text(json.dumps(
        {"accounts": accounts, "entries": list(entries)}),
        encoding="utf-8")


def test_account_type_canonicalized_and_judged(tmp_path):
    path = tmp_path / "fin.json"
    row = fin.add_account(space_id="s1", name="Cash",
                          account_type=" Asset ", path=path)
    assert row["type"] == "asset"
    for bad in ("assets", "", None, True, ["asset"], 1):
        with pytest.raises(fin.FinanceError):
            fin.add_account(space_id="s1", name="X",
                            account_type=bad, path=path)
    assert ledger_value.account_type_or_none("INCOME") == "income"
    assert ledger_value.account_type_or_none("income-tax") is None


def test_account_identity_nfc_and_format_chars(tmp_path):
    path = tmp_path / "fin.json"
    nfc = unicodedata.normalize("NFC", "Café")
    nfd = unicodedata.normalize("NFD", "Café")
    assert nfc != nfd
    fin.add_account(space_id="s1", name=nfd,
                    account_type="asset", path=path)
    # Same visual account in the other normalization is a
    # duplicate, not a second account.
    with pytest.raises(fin.FinanceError):
        fin.add_account(space_id="s1", name=nfc,
                        account_type="asset", path=path)
    assert [a["name"] for a in
            fin.list_accounts(space_id="s1", path=path)] == [nfc]
    # Bidi/zero-width format chars spoof identity: refused.
    for bad in ("Cash\u202e", "Ca\u200bsh", "\ufeffCash"):
        assert ledger_value.account_name_or_none(bad) is None
    # Posting with the other normalization finds the account.
    fin.add_account(space_id="s1", name="Sales",
                    account_type="income", path=path)
    fin.post_entry(
        space_id="s1", entry_date="2026-12-01", memo="",
        lines=[{"account": nfd, "amount": "10"},
               {"account": "Sales", "amount": "-10"}], path=path)


def test_currency_falsy_garbage_not_silent_usd(tmp_path):
    path = tmp_path / "fin.json"
    for bad in (False, 0, [], {}):
        with pytest.raises(fin.FinanceError):
            fin.add_account(space_id="s1", name="Cash",
                            account_type="asset", currency=bad,
                            path=path)
    # Existing empty口径 kept: ""/None/blank fall back to USD.
    for i, empty in enumerate(("", None, "   ")):
        row = fin.add_account(space_id="s1", name=f"C{i}",
                              account_type="asset",
                              currency=empty, path=path)
        assert row["currency"] == "USD"


def test_legacy_type_variant_not_dropped_from_tax(tmp_path):
    path = tmp_path / "fin.json"
    _seed(path, [
        {"id": "a", "space_id": "s1", "name": "Cash",
         "type": "Asset", "currency": "USD"},
        {"id": "b", "space_id": "s1", "name": "Sales",
         "type": " Income ", "currency": "USD"},
    ], entries=[{
        "id": "e", "space_id": "s1", "date": "2026-12-01",
        "memo": "", "lines": [
            {"account": "Cash", "amount": "10"},
            {"account": "Sales", "amount": "-10"}]}])
    sheet = fin.tax_worksheet(space_id="s1", since="2026-12-01",
                              until="2026-12-31", path=path)
    assert sheet["total_income"] == "10"


def test_legacy_bad_type_with_entries_refuses_tax(tmp_path):
    path = tmp_path / "fin.json"
    _seed(path, [
        {"id": "a", "space_id": "s1", "name": "Cash",
         "type": "asset", "currency": "USD"},
        {"id": "b", "space_id": "s1", "name": "Sales",
         "type": "revenue", "currency": "USD"},
    ], entries=[{
        "id": "e", "space_id": "s1", "date": "2026-12-01",
        "memo": "", "lines": [
            {"account": "Cash", "amount": "10"},
            {"account": "Sales", "amount": "-10"}]}])
    with pytest.raises(fin.FinanceError):
        fin.tax_worksheet(space_id="s1", since="2026-12-01",
                          until="2026-12-31", path=path)


def test_export_duplicate_account_refused_not_overwritten(tmp_path):
    path = tmp_path / "fin.json"
    _seed(path, [
        {"id": "a", "space_id": "s1", "name": "Cash",
         "type": "asset", "currency": "USD"},
        {"id": "b", "space_id": "s1", "name": "Cash",
         "type": "asset", "currency": "CNY"},
    ])
    with pytest.raises(fin.FinanceError):
        fin.export_beancount(space_id="s1", path=path)


def test_accounts_per_space_bounded(tmp_path, monkeypatch):
    path = tmp_path / "fin.json"
    monkeypatch.setattr(ledger_value, "MAX_ACCOUNTS_PER_SPACE", 2)
    fin.add_account(space_id="s1", name="A",
                    account_type="asset", path=path)
    fin.add_account(space_id="s1", name="B",
                    account_type="asset", path=path)
    with pytest.raises(fin.FinanceError):
        fin.add_account(space_id="s1", name="C",
                        account_type="asset", path=path)
    # Another Space is not bound by s1's chart size.
    fin.add_account(space_id="s2", name="C",
                    account_type="asset", path=path)


def test_household_expense_accounts_legacy_rows(tmp_path):
    from src.life.household import _expense_accounts

    path = tmp_path / "fin.json"
    _seed(path, [
        {"id": "a", "space_id": "s1", "name": "Food",
         "type": " Expense ", "currency": "USD"},
        # Legacy row without type must not crash the reader.
        {"id": "b", "space_id": "s1", "name": "Old",
         "currency": "USD"},
    ])
    assert _expense_accounts("s1", path) == {"Food"}
