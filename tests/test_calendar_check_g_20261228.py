"""calendar-check-g: cancelled/duration/overflow/id-edge/url shapes."""
import pathlib

import pytest
import tempfile
from datetime import datetime, timezone

from src.common.calendar_value import caldav_url_or_none, event_id_or_none


def _store():
    from src.calendar_ledger.calendar_store import CalendarStore

    tmp = tempfile.TemporaryDirectory()
    return tmp, CalendarStore(pathlib.Path(tmp.name) / "c.db")


def _ics(uid, extra=""):
    return (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\n"
        f"UID:{uid}\r\nSUMMARY:{uid}\r\n"
        "DTSTART:20300101T100000Z\r\n"
        f"{extra}END:VEVENT\r\nEND:VCALENDAR\r\n"
    ).encode()


def test_cancelled_never_live_and_removes_existing():
    pytest.importorskip("icalendar")  # calendar extra, CI convention
    tmp, store = _store()
    with tmp:
        assert store.import_ics(_ics("gone1", "STATUS:CANCELLED\r\n")) == 0
        assert store.list() == []
        assert store.import_ics(_ics("keep1")) == 1
        assert store.import_ics(
            _ics("keep1", "STATUS:cancelled\r\n")) == 0
        assert store.list() == []
        assert store.import_ics(
            _ics("ok1", "STATUS:CONFIRMED\r\n")) == 1


def test_duration_judged_end():
    pytest.importorskip("icalendar")  # calendar extra, CI convention
    tmp, store = _store()
    with tmp:
        assert store.import_ics(_ics("dur1", "DURATION:PT2H\r\n")) == 1
        event = store.list()[0]
        assert event.end == datetime(2030, 1, 1, 12, tzinfo=timezone.utc)
        # Negative / astronomical durations skip, never end=None ride.
        assert store.import_ics(_ics("dur2", "DURATION:-PT1H\r\n")) == 0
        assert store.import_ics(_ics("dur3", "DURATION:P36500D\r\n")) == 0
        assert [e.uid for e in store.list()] == ["dur1"]


def test_stock_overflow_row_skipped_not_crash():
    from src.calendar_ledger.calendar_store import CalendarStore

    class Row(dict):
        def keys(self):
            return list(self)

    base = {"id": "a1", "title": "t", "end": None, "location": "",
            "description": "", "source": "local", "uid": "",
            "account_id": ""}
    for start in ("9999-12-31T23:00:00-14:00",
                  "0001-01-01T01:00:00+14:00"):
        assert CalendarStore._from_row(Row({**base, "start": start})) is None


def test_event_id_edge_second_identity_refused():
    for bad in (".alice", "-alice", "_alice", "alice-", "a//b",
                "a/./b", "a..b", "a b", "alice@", "@alice"):
        assert event_id_or_none(bad) is None, repr(bad)
    assert event_id_or_none("abc@google.com") == "abc@google.com"
    assert event_id_or_none("urn:uuid:1234") == "urn:uuid:1234"
    assert event_id_or_none("café-1") == "café-1"


def test_caldav_url_host_path_shadows_refused():
    for bad in ("https://exa_mple.com/cal",
                "https://example.com/%2e%2e/admin",
                "https://example.com/cal/../admin",
                "https://example.com//cal"):
        assert caldav_url_or_none(bad) is None, bad
    assert caldav_url_or_none(
        "https://nextcloud.local/remote.php/dav") is not None
    assert caldav_url_or_none("http://127.0.0.1:5232/cal") is not None
