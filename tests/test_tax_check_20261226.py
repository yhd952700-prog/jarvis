"""Tax check 2026-12-26: tax worksheet refuses ambiguity.

登记: docs/TAX-CHECK-20261226.md
"""
from __future__ import annotations

import json

import pytest

from src.ai import finance_ledger as fin


def _path(tmp_path, entries, accounts=None):
    path = tmp_path / "fin.json"
    state = {"accounts": accounts if accounts is not None else [
        {"id": "1", "space_id": "s1", "name": "Cash",
         "type": "asset", "currency": "USD"},
        {"id": "2", "space_id": "s1", "name": "Sales",
         "type": "income", "currency": "USD"}],
        "entries": entries}
    path.write_text(json.dumps(state))
    return path


def _entry(lines, day="2026-12-01"):
    return {"id": "e1", "space_id": "s1", "date": day,
            "memo": "x", "lines": lines}


def _sheet(path, **kw):
    kw.setdefault("since", "2026-12-01")
    kw.setdefault("until", "2026-12-31")
    return fin.tax_worksheet(space_id="s1", path=path, **kw)


def test_orphan_account_line_refused_not_dropped(tmp_path):
    # Income account renamed/deleted in a legacy ledger:
    # the -100 line used to vanish and the worksheet
    # reported a clean total_income of 0.
    path = _path(tmp_path, [_entry([
        {"account": "Cash", "amount": "100"},
        {"account": "GhostSales", "amount": "-100"}])])
    with pytest.raises(fin.FinanceError):
        _sheet(path)


def test_unbalanced_legacy_entry_refused(tmp_path):
    for lines in (
            [{"account": "Sales", "amount": "-1000"}],
            [{"account": "Cash", "amount": "100"},
             {"account": "Sales", "amount": "-90"}],
            [{"account": "Cash", "amount": "0"},
             {"account": "Sales", "amount": "0"}],
            [{"account": "Cash", "amount": "1e100000"},
             {"account": "Sales", "amount": "-1e100000"}],
            [{"account": "Cash", "amount": "1"},
             {"account": "Sales", "amount": "-1"}] * 501):
        path = _path(tmp_path, [_entry(lines)])
        with pytest.raises(fin.FinanceError):
            _sheet(path)


def test_period_required_and_canonical(tmp_path):
    path = _path(tmp_path, [])
    for kw in ({"since": None}, {"until": None},
               {"since": None, "until": None}):
        with pytest.raises(fin.FinanceError):
            _sheet(path, **kw)
    ws = _sheet(path, since=" 2026-12-01 ")
    assert ws["since"] == "2026-12-01"
    assert ws["until"] == "2026-12-31"


def test_multi_currency_accounts_carry_currency(tmp_path):
    accounts = [
        {"id": "1", "space_id": "s1", "name": "CashUSD",
         "type": "asset", "currency": "USD"},
        {"id": "2", "space_id": "s1", "name": "SalesUSD",
         "type": "income", "currency": "USD"},
        {"id": "3", "space_id": "s1", "name": "CashCNY",
         "type": "asset", "currency": "CNY"},
        {"id": "4", "space_id": "s1", "name": "SalesCNY",
         "type": "income", "currency": "CNY"}]
    path = _path(tmp_path, [
        _entry([{"account": "CashUSD", "amount": "100"},
                {"account": "SalesUSD", "amount": "-100"}]),
        _entry([{"account": "CashCNY", "amount": "700"},
                {"account": "SalesCNY", "amount": "-700"}])],
        accounts=accounts)
    ws = _sheet(path)
    assert ws["total_income"] is None
    assert ws["by_currency"]["USD"]["income"] == {"SalesUSD": "100"}
    assert ws["by_currency"]["CNY"]["income"] == {"SalesCNY": "700"}
    assert ws["by_currency"]["USD"]["expense"] == {}


def test_balanced_period_worksheet_unchanged(tmp_path):
    path = tmp_path / "fin.json"
    fin.add_account(space_id="s1", name="Cash",
                    account_type="asset", path=path)
    fin.add_account(space_id="s1", name="Sales",
                    account_type="income", path=path)
    fin.add_account(space_id="s1", name="Rent",
                    account_type="expense", path=path)
    fin.post_entry(space_id="s1", entry_date="2026-12-01",
                   memo="sale",
                   lines=[{"account": "Cash", "amount": "100"},
                          {"account": "Sales", "amount": "-100"}],
                   path=path)
    fin.post_entry(space_id="s1", entry_date="2026-12-02",
                   memo="rent",
                   lines=[{"account": "Rent", "amount": "30"},
                          {"account": "Cash", "amount": "-30"}],
                   path=path)
    # Out-of-period corrupt entry does not poison the sheet.
    state = json.loads(path.read_text())
    state["entries"].append(_entry(
        [{"account": "Sales", "amount": "-5"}], day="2025-01-01"))
    path.write_text(json.dumps(state))
    ws = _sheet(path)
    assert ws["income"] == {"Sales": "100"}
    assert ws["expense"] == {"Rent": "30"}
    assert ws["total_income"] == "100"
    assert ws["net"] == "70"
    assert ws["by_currency"]["USD"]["income"] == {"Sales": "100"}
