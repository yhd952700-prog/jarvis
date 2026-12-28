"""Tax check C 2026-12-28: shadow identity / cross-currency.

登记: docs/TAX-CHECK-C-20261228.md
"""
from __future__ import annotations

import json

import pytest

from src.ai import finance_ledger as fin


def _path(tmp_path, accounts, entries):
    path = tmp_path / "fin.json"
    path.write_text(json.dumps(
        {"accounts": accounts, "entries": entries}))
    return path


def _acct(name="Sales", typ="income", cur="USD", space="s1"):
    return {"id": name, "space_id": space, "name": name,
            "type": typ, "currency": cur}


def _entry(lines, day="2026-12-05", space="s1"):
    return {"id": "e", "space_id": space, "date": day,
            "memo": "x", "lines": lines}


def _sheet(path, space="s1"):
    return fin.tax_worksheet(
        space_id=space, since="2026-12-01",
        until="2026-12-31", path=path)


_LINES = [{"account": "Cash", "amount": "100"},
          {"account": "Sales", "amount": "-100"}]


def test_shadow_stored_space_is_one_identity(tmp_path):
    for shadow in ("ｓ１", " s1 ", "s1 "):
        path = _path(
            tmp_path,
            [_acct(space=shadow),
             _acct("Cash", "asset", space=shadow)],
            [_entry(_LINES, space=shadow)])
        assert _sheet(path)["total_income"] == "100"


def test_shadow_stored_date_in_period(tmp_path):
    for day in ("２０２６-１２-０５", " 2026-12-05 "):
        path = _path(
            tmp_path, [_acct(), _acct("Cash", "asset")],
            [_entry(_LINES, day=day)])
        assert _sheet(path)["total_income"] == "100"


def test_cross_currency_entry_refused(tmp_path):
    path = _path(
        tmp_path,
        [_acct(cur="USD"), _acct("CashCNY", "asset", "CNY")],
        [_entry([{"account": "CashCNY", "amount": "100"},
                 {"account": "Sales", "amount": "-100"}])])
    with pytest.raises(fin.FinanceError):
        _sheet(path)
    # Garbage currency on the asset leg: entry currency
    # unknowable, refuse instead of a clean sheet.
    path = _path(
        tmp_path,
        [_acct(), _acct("Cash", "asset", "banana")],
        [_entry(_LINES)])
    with pytest.raises(fin.FinanceError):
        _sheet(path)


def test_bad_account_name_refused_not_riding(tmp_path):
    for name in ("sk-" + "A" * 24, "!!!", "Sales​"):
        path = _path(
            tmp_path, [_acct(name), _acct("Cash", "asset")],
            [_entry([{"account": "Cash", "amount": "100"},
                     {"account": name, "amount": "-100"}])])
        with pytest.raises(fin.FinanceError):
            _sheet(path)


def test_fullwidth_currency_reads_true_value(tmp_path):
    path = _path(
        tmp_path,
        [_acct(cur="ＵＳＤ"),
         _acct("Cash", "asset", cur="ＵＳＤ")],
        [_entry(_LINES)])
    ws = _sheet(path)
    assert ws["total_income"] == "100"
    assert list(ws["by_currency"]) == ["USD"]


def test_normal_sheet_unchanged(tmp_path):
    path = _path(
        tmp_path, [_acct(), _acct("Cash", "asset")],
        [_entry(_LINES)])
    ws = _sheet(path)
    assert ws["income"] == {"Sales": "100"}
    assert ws["net"] == "100"
