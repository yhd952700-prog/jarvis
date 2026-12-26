"""Ledger check B 2026-12-26: expense / upgrade / selfmod ledgers.

Finance ledger was ledger-check (fa35dbbd8); its residual named
the task/calendar ledgers.  This batch covers the three ledger
stores beside it.  Probes before the fix: a bare-string
``account_ids="alice"`` was iterated per character, so listing
saw (and deleting removed) an expense belonging to account
``"a"``; a ``datetime`` occurred_on was stored whole and then
crashed every later list/summary read; bool/float/huge amounts,
list merchants and 100k merchants landed or crashed with
sqlite errors; upgrade/selfmod detail accepted lists, int
kind/status were str()-ified by TEXT affinity, garbage limits
crashed, and stored non-dict JSON shapes read back as-is.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime

import pytest

from src.calendar_ledger.ledger import Expense, LedgerStore
from src.selfmod.ledger import SelfModLedger
from src.upgrade.ledger import UpgradeLedger


@pytest.fixture()
def expenses(tmp_path):
    return LedgerStore(path=tmp_path / "exp.db")


def _expense(eid="e1", **kw):
    base = dict(id=eid, occurred_on=date(2026, 12, 1),
                amount_cents=100, category="餐饮", merchant="店",
                account_id="alice")
    base.update(kw)
    return Expense(**base)


def test_expense_amount_shape(expenses):
    for bad in (True, 1.5, "100", 10 ** 30, 0, -5, None):
        with pytest.raises(ValueError):
            expenses.add(_expense(amount_cents=bad))
    assert expenses.list() == []
    assert expenses.add(_expense(amount_cents=250)).amount_cents == 250


def test_expense_fields_shape(expenses):
    with pytest.raises(ValueError):
        expenses.add(_expense(occurred_on=datetime(2026, 12, 1, 5, 0)))
    with pytest.raises(ValueError):
        expenses.add(_expense(occurred_on="2026-12-01"))
    with pytest.raises(ValueError):
        expenses.add(_expense(merchant=["x"]))
    with pytest.raises(ValueError):
        expenses.add(_expense(merchant="x" * 100000))
    with pytest.raises(ValueError):
        expenses.add(_expense(category="餐饮\n伪造"))
    with pytest.raises(ValueError):
        expenses.add(_expense(category=""))
    with pytest.raises(ValueError):
        expenses.add(_expense(account_id=123))
    with pytest.raises(ValueError):
        expenses.add(_expense(id=""))
    assert expenses.list() == []


def test_expense_account_ids_bare_string_is_one_account(expenses):
    expenses.add(_expense("mine"))
    expenses.add(_expense("hers", account_id="a"))
    assert [e.id for e in expenses.list(account_ids="alice")] == ["mine"]
    assert expenses.delete("hers", account_ids="alice") is False
    assert expenses.get("hers") is not None
    assert expenses.delete("mine", account_ids="alice") is True


def test_expense_period_shape(expenses):
    expenses.add(_expense())
    for kwargs in ({"year": 2026, "month": 13},
                   {"year": 2026, "month": 1.5},
                   {"year": True, "month": 1},
                   {"year": "2026", "month": 12}):
        with pytest.raises(ValueError):
            expenses.list(**kwargs)
    with pytest.raises(ValueError):
        expenses.monthly_summary(2026, 13)
    assert expenses.monthly_summary(2026, 12)["total_cents"] == 100


def test_expense_stored_bad_rows_do_not_poison_reads(expenses, tmp_path):
    expenses.add(_expense("good"))
    conn = sqlite3.connect(tmp_path / "exp.db")
    conn.execute(
        "INSERT INTO expenses VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("bad-date", "garbage", 100, "餐饮", "", "", "manual", "",
         "alice", "2026-12-01"))
    conn.execute(
        "INSERT INTO expenses VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("bad-amount", "2026-12-02", "abc", "餐饮", "", "", "manual",
         "", "alice", "2026-12-01"))
    conn.execute(
        "INSERT INTO expenses VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("blob-cat", "2026-12-03", 300, b"\xff\xfe", b"\xff", "",
         "manual", "", "alice", "2026-12-01"))
    conn.commit()
    conn.close()
    rows = expenses.list()
    assert [e.id for e in rows] == ["blob-cat", "good"]
    assert rows[0].category == "其他"
    assert rows[0].merchant == ""
    assert expenses.get("bad-date") is None
    assert expenses.monthly_summary(2026, 12)["total_cents"] == 400


def test_add_from_invoice_amount_not_truncated(expenses):
    from src.calendar_ledger.ledger import ParsedInvoice
    parsed = ParsedInvoice(amount_cents=None, occurred_on=None,
                           merchant="店", category="餐饮", raw_text="")
    for bad in (True, 1.9, "100"):
        with pytest.raises(ValueError):
            expenses.add_from_invoice(parsed, amount_cents=bad)
    ok = expenses.add_from_invoice(parsed, amount_cents=1200)
    assert ok.amount_cents == 1200


@pytest.fixture()
def upgrade(tmp_path):
    return UpgradeLedger(tmp_path / "up.db")


def test_upgrade_record_shape(upgrade):
    with pytest.raises(ValueError):
        upgrade.record(kind="apply", status="completed", detail=["x"])
    with pytest.raises(ValueError):
        upgrade.record(kind=123, status="completed")
    with pytest.raises(ValueError):
        upgrade.record(kind=["apply"], status="completed")
    with pytest.raises(ValueError):
        upgrade.record(kind="apply", status="completed",
                       from_version=["1.0"])
    rec = upgrade.record(kind="apply", status="failed",
                         reason="x" * 200000)
    assert len(rec["reason"]) <= 10020
    assert upgrade.list_records()[0]["detail"] == {}


def test_upgrade_limit_and_id_shape(upgrade):
    upgrade.record(kind="apply", status="completed")
    assert len(upgrade.list_records(limit="abc")) == 1
    assert len(upgrade.list_records(limit=None)) == 1
    assert len(upgrade.list_records(limit=True)) == 1
    assert len(upgrade.list_records(limit=10 ** 18)) == 1
    assert upgrade.get(["x"]) is None
    with pytest.raises(ValueError):
        upgrade.update("whatever", status=["completed"])
    with pytest.raises(ValueError):
        upgrade.update("whatever", status="completed", detail=[1])


def test_upgrade_stored_detail_shape(upgrade, tmp_path):
    conn = sqlite3.connect(tmp_path / "up.db")
    conn.execute(
        "INSERT INTO upgrade_records VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("bad", "2026-01-01", "apply", "completed", None, None, "",
         "123", None, None))
    conn.commit()
    conn.close()
    assert upgrade.get("bad")["detail"] == {}
    assert upgrade.latest_successful_apply()["detail"] == {}


@pytest.fixture()
def selfmod(tmp_path):
    return SelfModLedger(tmp_path / "sm.db")


def _create(selfmod, pid="p1", **kw):
    base = dict(proposal_id=pid, title="t", rationale="r",
                status="draft", base_version="1", diff_text="d",
                edits=[{"path": "a.py"}], base_hashes={"a.py": "h"},
                test_command=["pytest"])
    base.update(kw)
    return selfmod.create(**base)


def test_selfmod_create_shape(selfmod):
    with pytest.raises(ValueError):
        _create(selfmod, edits={"a": 1})
    with pytest.raises(ValueError):
        _create(selfmod, base_hashes=[1])
    with pytest.raises(ValueError):
        _create(selfmod, test_command="pytest")
    with pytest.raises(ValueError):
        _create(selfmod, title=["t"])
    assert _create(selfmod)["edits"] == [{"path": "a.py"}]


def test_selfmod_update_and_event_shape(selfmod):
    _create(selfmod)
    with pytest.raises(ValueError):
        selfmod.update("p1", reason=["x"])
    with pytest.raises(ValueError):
        selfmod.update("p1", status=123)
    with pytest.raises(ValueError):
        selfmod.add_event("p1", "k", "s", ["x"])
    with pytest.raises(ValueError):
        selfmod.add_event("p1", ["k"], "s", {})
    assert len(selfmod.list(limit="abc")) == 1
    assert selfmod.get(["p1"]) is None


def test_selfmod_stored_shapes_cleaned(selfmod, tmp_path):
    _create(selfmod)
    conn = sqlite3.connect(tmp_path / "sm.db")
    conn.execute(
        "UPDATE selfmod_proposals SET edits_json='123',"
        " base_hashes_json='[1]', test_command_json='\"rm\"',"
        " test_summary_json='[2]' WHERE id='p1'")
    conn.commit()
    conn.close()
    row = selfmod.get("p1")
    assert row["edits"] == []
    assert row["base_hashes"] == {}
    assert row["test_command"] is None
    assert row["test_summary"] == {}
