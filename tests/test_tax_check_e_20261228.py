"""Tax check E (2026-12-28): namespace/alias identities,
stored-row extra-key echo, shadow money spellings.

Probe-proven residual shapes beside tax-check C: agent:/space:
namespace and CON/alice. Windows-alias spellings rode as
account names and Space ids beside the bare identity; stored
account/entry rows echoed unknown extra keys (secret-shaped
values, giant notes) verbatim on the read faces; _money
accepted evil str subclasses (``__str__`` forgery), underscore/
fullwidth/scientific shadow spellings and floats into a ledger
that promises Decimal-exact string amounts.
"""
import json
from decimal import Decimal

import pytest

from src.ai import finance_ledger as fin


def _seed(path):
    fin.add_account(space_id="s1", name="Cash",
                    account_type="asset", path=path)
    fin.add_account(space_id="s1", name="Sales",
                    account_type="income", path=path)


def test_namespace_and_alias_account_names_refused(tmp_path):
    path = tmp_path / "l.json"
    for name in ("agent:alice", "space:ops", "human/alice",
                 "CON", "con.txt", "nul", "COM1"):
        with pytest.raises(fin.FinanceError):
            fin.add_account(space_id="s1", name=name,
                            account_type="asset", path=path)
    # Hierarchy colon, real labels and non-Latin names keep.
    for name in ("Assets:Cash", "null corp", "café", "现金"):
        row = fin.add_account(space_id="s1", name=name,
                              account_type="asset", path=path)
        assert row["name"] == name


def test_namespace_and_alias_space_ids_refused(tmp_path):
    path = tmp_path / "l.json"
    for space in ("agent:alice", "human/alice", "CON",
                  "alice.", "alice:ads", "a/b", "../x"):
        with pytest.raises(fin.FinanceError):
            fin.list_accounts(space_id=space, path=path)
    assert fin.list_accounts(space_id="café", path=path) == []
    assert fin.list_accounts(space_id="空间一", path=path) == []


def test_stored_extra_keys_never_echo(tmp_path):
    path = tmp_path / "l.json"
    _seed(path)
    fin.post_entry(space_id="s1", entry_date="2026-12-01",
                   memo="ok", path=path, lines=[
                       {"account": "Cash", "amount": "10"},
                       {"account": "Sales", "amount": "-10"}])
    state = json.loads(path.read_text())
    state["accounts"][0]["api_key"] = "sk-FAKEFAKEFAKEFAKE1234"
    state["accounts"][0]["note"] = "y" * 5000
    state["entries"][0]["api_key"] = "sk-FAKEFAKEFAKEFAKE1234"
    state["entries"][0]["memo"] = "sk-FAKEFAKEFAKEFAKE1234"
    state["entries"][0]["lines"][0]["note"] = "sk-FAKEFAKEFAKEFAKE1234"
    path.write_text(json.dumps(state))
    accounts = fin.list_accounts(space_id="s1", path=path)
    assert all(set(r) == {"id", "space_id", "name", "type",
                          "currency"} for r in accounts)
    entries = fin.list_entries(space_id="s1", path=path)
    assert set(entries[0]) == {"id", "space_id", "date",
                               "memo", "lines"}
    assert all(set(l) == {"account", "amount"}
               for l in entries[0]["lines"])
    assert "sk-" not in json.dumps(entries)
    assert "sk-" not in json.dumps(accounts)


def test_shadow_money_spellings_refused(tmp_path):
    path = tmp_path / "l.json"
    _seed(path)

    class EvilStr(str):
        def __str__(self):
            return "999"

    for amount in (EvilStr("5"), "1_000", "１００", "1e2",
                   "+5", ".5", "5.", " 7 ", 2.675, True):
        with pytest.raises(fin.FinanceError):
            fin.post_entry(space_id="s1",
                           entry_date="2026-12-01", memo="x",
                           path=path, lines=[
                               {"account": "Cash",
                                "amount": amount},
                               {"account": "Sales",
                                "amount": "-5"}])
    entry = fin.post_entry(space_id="s1",
                           entry_date="2026-12-01", memo="ok",
                           path=path, lines=[
                               {"account": "Cash",
                                "amount": Decimal("10.00")},
                               {"account": "Sales",
                                "amount": -10}])
    assert entry["lines"][0]["amount"] == "10.00"
    sheet = fin.tax_worksheet(space_id="s1",
                              since="2026-12-01",
                              until="2026-12-31", path=path)
    assert Decimal(sheet["total_income"]) == Decimal("10.00")
