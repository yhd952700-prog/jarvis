"""calendar-check-d: exact/secret/bidi residual shapes.

Secret/bidi/surrogate text rode into the store and back out;
bad account rows read as root legacy; inverted stored ends
kept; evil int/tzinfo/event hooks crashed echoing; CalDAV
bad port/percent host/fragment secret passed; due window
overflowed; .ics surrogate text crashed raw.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone, tzinfo

import pytest

import src.dual_engine.calendar_store_judgement as judgement
from src.calendar_ledger.calendar_store import CalendarEvent, CalendarStore
from src.common.calendar_value import (
    account_ids_or_none, caldav_url_or_none, datetime_or_none,
    due_minutes, path_or_none, text_or_none,
)

S = "sk-" + "SECRETXYZ1234567890abcdef"
NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def fake_judge(monkeypatch):
    def honest(m, e, f):
        if f.get("phase") == "account_set" and f.get("filtered") \
                and f.get("account_count") == 0:
            return {"action": "empty"}
        if f.get("title_empty"):
            return {"action": "refuse_title"}
        if f.get("end_before_start"):
            return {"action": "refuse_range"}
        return {"action": "proceed"}
    monkeypatch.setattr(judgement, "judge", honest)


def test_text_secret_bidi_surrogate_rejected():
    assert text_or_none(S, 1000) is None
    assert text_or_none("a\u202eevil", 1000) is None
    assert text_or_none("a\ud800b", 1000) is None
    assert text_or_none("周会\n备注", 1000) == "周会\n备注"
    assert path_or_none("/tmp/a\x00b") is None
    assert path_or_none("/tmp/" + S) is None


def test_caldav_url_residual():
    assert caldav_url_or_none("https://example.com:99999/cal") is None
    assert caldav_url_or_none("https://example.com/cal#" + S) is None
    assert caldav_url_or_none("https://%31%32%37.0.0.1/cal") is None
    assert caldav_url_or_none("https://example.com:443/cal") \
        == "https://example.com:443/cal"


def test_evil_int_and_tz_hooks_never_run():
    class EvilInt(int):
        def __lt__(self, o):
            raise RuntimeError(S)
        __gt__ = __lt__
    assert due_minutes(EvilInt(5)) == 60
    assert due_minutes(5) == 5

    class EvilTZ(tzinfo):
        def utcoffset(self, dt):
            raise RuntimeError(S)
        def tzname(self, dt):
            return "X"
        def dst(self, dt):
            return timedelta(0)
    assert datetime_or_none(datetime(2027, 1, 1, tzinfo=EvilTZ())) is None
    assert datetime_or_none(NOW) == NOW
    # account scan is bounded: garbage flood reads empty, no hang
    assert account_ids_or_none([{}] * 50000) == []


def test_store_secret_and_evil_event(tmp_path, fake_judge):
    store = CalendarStore(tmp_path / "a.db")
    with pytest.raises(ValueError) as exc:
        store.create(S, NOW, account_id="alice")
    assert S not in str(exc.value)
    with pytest.raises(ValueError):
        store.create("t", NOW, account_id=S)
    store.create("ok", NOW, account_id="alice")

    class EvilEvent(CalendarEvent):
        @property
        def title(self):
            raise RuntimeError(S)
    ev = EvilEvent.__new__(EvilEvent)
    ev.__dict__.update(id="x", title="t", start=NOW, end=None,
                       location="", description="", source="local",
                       uid="u", account_id="alice")
    with pytest.raises(ValueError) as exc:
        store.add(ev)
    assert S not in str(exc.value)


def test_bad_stock_rows_not_root_or_inverted(tmp_path, fake_judge):
    store = CalendarStore(tmp_path / "a.db")
    with store._connect() as conn:
        conn.execute(
            "INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("badacct", "t", "2027-01-02T00:00:00+00:00",
             "2027-01-01T00:00:00+00:00", "", "", "local", "u9",
             sqlite3.Binary(b"\xff\xfe"), "2027-01-01"))
        conn.execute(
            "INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("inv", "inverted", "2027-01-03T00:00:00+00:00",
             "2027-01-01T00:00:00+00:00", "", "", "local", "u8",
             "alice", "2027-01-01"))
        conn.execute(
            "INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("sectitle", S, "2027-01-04T00:00:00+00:00", None,
             "", "", "local", "u7", "alice", "2027-01-01"))
    assert store.get("badacct") is None
    inv = store.get("inv")
    assert inv is not None and inv.end is None
    assert store.get("sectitle") is None
    assert [e.id for e in store.list(account_ids=["alice", ""])] == ["inv"]


def test_due_overflow_and_ics_surrogate(tmp_path, fake_judge):
    store = CalendarStore(tmp_path / "a.db")
    out = store.due_events(
        now=datetime(9999, 12, 31, 23, 59, tzinfo=timezone.utc),
        within_minutes=60, account_ids=["alice"])
    assert out == []
    with pytest.raises(ValueError):
        store.import_ics("BEGIN:VCALENDAR\ud800", account_id="alice")
