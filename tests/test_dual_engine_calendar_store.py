"""Calendar store judgement TS sole authority (dual313 A)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

import src.dual_engine.calendar_store_judgement as contract
from src.calendar_ledger.calendar_store import CalendarEvent, CalendarStore

NOW = datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc)


def _event(**kw):
    base = dict(id="e1", title="会议", start=NOW,
                end=NOW + timedelta(hours=1), uid="u1",
                account_id="acct1")
    base.update(kw)
    return CalendarEvent(**base)


def test_validate_upsert_account_isolation(tmp_path):
    store = CalendarStore(tmp_path / "c.db")
    with pytest.raises(ValueError, match="标题不能为空"):
        store.add(_event(title="  "))
    with pytest.raises(ValueError, match="结束时间不能早于"):
        store.add(_event(end=NOW - timedelta(hours=1)))
    store.upsert_imported(_event())
    again = store.upsert_imported(_event(id="", title="改名"))
    rows = store.list(account_ids=["acct1"])
    assert len(rows) == 1 and rows[0].title == "改名"
    assert again.id == rows[0].id
    assert store.list(account_ids=["other"]) == []
    assert store.list(account_ids=[]) == []
    assert store.delete(rows[0].id, account_ids=[]) is False
    assert store.delete(rows[0].id, account_ids=["other"]) is False
    assert store.delete(rows[0].id, account_ids=["acct1"]) is True


def test_import_skip_and_idempotent(tmp_path):
    pytest.importorskip("icalendar")
    store = CalendarStore(tmp_path / "c.db")
    ics = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
        "BEGIN:VEVENT\r\nUID:u9\r\nSUMMARY:导入\r\n"
        "DTSTART:20261227T090000Z\r\nDTEND:20261227T100000Z\r\n"
        "END:VEVENT\r\n"
        "BEGIN:VEVENT\r\nUID:bad\r\nSUMMARY:倒置\r\n"
        "DTSTART:20261227T100000Z\r\nDTEND:20261227T090000Z\r\n"
        "END:VEVENT\r\n"
        "BEGIN:VEVENT\r\nUID:blank\r\nSUMMARY:\r\n"
        "DTSTART:20261227T090000Z\r\nEND:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    ).encode()
    assert store.import_ics(ics, account_id="acct1") == 1
    assert store.import_ics(ics, account_id="acct1") == 1
    assert len(store.list(account_ids=["acct1"])) == 1


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    def boom():
        raise RuntimeError("down")
    monkeypatch.setattr(contract, "default_client", boom)
    store = CalendarStore(tmp_path / "c.db")
    with pytest.raises(RuntimeError):
        store.list(account_ids=["acct1"])
