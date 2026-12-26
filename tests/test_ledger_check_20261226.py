"""Ledger check 2026-12-26: finance ledger faces bounded.

登记: docs/LEDGER-CHECK-20261226.md
"""
from __future__ import annotations

import json

import pytest

from src.ai import finance_ledger as fin
from src.common.ledger_value import (
    account_name_or_none,
    ledger_date_or_none,
    space_id_or_none,
)


def test_ledger_authority():
    assert account_name_or_none("  Assets:Cash  ") == "Assets:Cash"
    assert account_name_or_none("现金") == "现金"
    for bad in ("", "   ", "x" * 101, ["Cash"], True, None,
                "Cash\n2026-01-01 * \"fake\"", "Cash\tX"):
        assert account_name_or_none(bad) is None
    assert space_id_or_none(" s1 ") == "s1"
    for bad in ("", "  ", ["s"], True, None, "s\n1", "x" * 129):
        assert space_id_or_none(bad) is None
    assert ledger_date_or_none("2026-12-01") == "2026-12-01"
    for bad in ("garbage", "2026-13-01", "", None, 20261201,
                "2026-12-01T00:00:00"):
        assert ledger_date_or_none(bad) is None


def _ledger(tmp_path):
    path = tmp_path / "fin.json"
    fin.add_account(space_id="s1", name="Cash", account_type="asset",
                    path=path)
    fin.add_account(space_id="s1", name="Sales", account_type="income",
                    path=path)
    return path


def test_account_and_space_not_str_ified_or_injectable(tmp_path):
    path = tmp_path / "fin.json"
    for kwargs in (
            {"space_id": "s1", "name": "Cash\n2026-01-01 * \"fake\""},
            {"space_id": "s1", "name": ["Cash"]},
            {"space_id": "s1", "name": "x" * 100000},
            {"space_id": ["s1"], "name": "Cash"}):
        with pytest.raises(fin.FinanceError):
            fin.add_account(account_type="asset", path=path, **kwargs)
    assert fin.list_accounts(space_id="s1", path=path) == []


def test_post_entry_lines_shape_and_date(tmp_path):
    path = _ledger(tmp_path)
    good = [{"account": "Cash", "amount": "10"},
            {"account": "Sales", "amount": "-10"}]
    for lines in ({"a": 1, "b": 2}, ["Cash", "Sales"], "Cash",
                  [{"account": ["Cash"], "amount": "10"}, good[1]],
                  good * 501):
        with pytest.raises(fin.FinanceError):
            fin.post_entry(space_id="s1", entry_date="2026-12-01",
                           memo="x", lines=lines, path=path)
    with pytest.raises(fin.FinanceError):
        fin.post_entry(space_id="s1", entry_date=20261201, memo="x",
                       lines=good, path=path)
    assert fin.list_entries(space_id="s1", path=path) == []
    entry = fin.post_entry(space_id="s1", entry_date="2026-12-01",
                           memo="x", lines=good, path=path)
    assert entry["date"] == "2026-12-01"


def test_period_bounds_validated_not_silent_empty(tmp_path):
    path = _ledger(tmp_path)
    fin.post_entry(space_id="s1", entry_date="2026-12-01", memo="x",
                   lines=[{"account": "Cash", "amount": "10"},
                          {"account": "Sales", "amount": "-10"}],
                   path=path)
    for kwargs in ({"since": "garbage"}, {"since": 2026},
                   {"until": "2026-13-01"},
                   {"since": "2026-12-31", "until": "2026-12-01"}):
        with pytest.raises(fin.FinanceError):
            fin.list_entries(space_id="s1", path=path, **kwargs)
    with pytest.raises(fin.FinanceError):
        fin.tax_worksheet(space_id="s1", since="2026-12-31",
                          until="2026-12-01", path=path)


def test_corrupt_stored_rows_fail_closed_finance_error(tmp_path):
    path = tmp_path / "fin.json"
    path.write_text(json.dumps(
        {"accounts": ["junk"], "entries": [{"space_id": "s1"}]}))
    for call in (lambda: fin.list_accounts(space_id="s1", path=path),
                 lambda: fin.list_entries(space_id="s1", path=path),
                 lambda: fin.trial_balance(space_id="s1", path=path)):
        with pytest.raises(fin.FinanceError):
            call()
    path.write_text(json.dumps({"accounts": [], "entries": [
        {"id": "1", "space_id": "s1", "date": "2026-01-01",
         "memo": "x", "lines": [{"account": "Cash", "amount": "junk"},
                                {"account": "Sales",
                                 "amount": "-1"}]}]}))
    with pytest.raises(fin.FinanceError):
        fin.trial_balance(space_id="s1", path=path)


def test_tax_and_trial_never_sum_across_currencies(tmp_path):
    path = tmp_path / "fin.json"
    for name, kind, code in (("CashUSD", "asset", "USD"),
                             ("SalesUSD", "income", "USD"),
                             ("CashCNY", "asset", "CNY"),
                             ("SalesCNY", "income", "CNY")):
        fin.add_account(space_id="s1", name=name, account_type=kind,
                        currency=code, path=path)
    fin.post_entry(space_id="s1", entry_date="2026-12-01", memo="usd",
                   lines=[{"account": "CashUSD", "amount": "100"},
                          {"account": "SalesUSD", "amount": "-100"}],
                   path=path)
    fin.post_entry(space_id="s1", entry_date="2026-12-01", memo="cny",
                   lines=[{"account": "CashCNY", "amount": "700"},
                          {"account": "SalesCNY", "amount": "-700"}],
                   path=path)
    ws = fin.tax_worksheet(space_id="s1", since="2026-12-01",
                           until="2026-12-31", path=path)
    assert ws["by_currency"]["USD"]["total_income"] == "100"
    assert ws["by_currency"]["CNY"]["total_income"] == "700"
    assert ws["total_income"] is None and ws["net"] is None
    tb = fin.trial_balance(space_id="s1", path=path)
    assert tb["balanced"] is True
    assert tb["totals_by_currency"] == {"CNY": "0", "USD": "0"}
    assert tb["total"] is None
    out = fin.export_beancount(space_id="s1", path=path)
    assert "CashUSD  100 USD" in out
    assert "CashCNY  700 CNY" in out


def test_export_legacy_account_name_cannot_inject(tmp_path):
    path = _ledger(tmp_path)
    state = json.loads(path.read_text())
    state["accounts"][0]["name"] = 'Cash\n2026-01-01 * "fake"'
    state["accounts"][0]["currency"] = "USD\n2026-01-01 * \"fake\""
    path.write_text(json.dumps(state))
    out = fin.export_beancount(space_id="s1", path=path)
    assert '\n2026-01-01 * "fake"' not in out
