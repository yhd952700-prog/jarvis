"""calendar-check-h: filler/encoded-secret/entity-id/shadow-cancel/
garbage-prefix/empty-id/query-credential shapes."""
import pathlib
import tempfile
from datetime import datetime, timezone

import pytest

from src.common.calendar_value import (
    account_ids_or_none, caldav_url_or_none, cancelled_status,
    event_id_or_none, text_or_none,
)

S = "sk-" + "1234567890abcdefghij"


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


def test_filler_and_encoded_secret_text_refused():
    for bad in ("a\u3164b", "\u3164\u2800\uffa0", "a\ufffcb",
                "%73k-1234567890abcdefghij",
                "sk&#45;1234567890abcdefghij",
                "sk\u20101234567890abcdefghij",
                "sk\u22121234567890abcdefghij"):
        assert text_or_none(bad, 1000) is None, repr(bad)
    assert text_or_none("fish & chips", 1000) == "fish & chips"
    assert text_or_none("100% coverage", 1000) == "100% coverage"
    assert text_or_none("café 会议", 1000) == "café 会议"


def test_entity_injection_event_id_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                "alice;bob", "alice|bob", "alice?bob",
                "alice,bob", "alice#bob", "alice<bob"):
        assert event_id_or_none(bad) is None, bad
    assert event_id_or_none("abc@google.com") == "abc@google.com"
    assert event_id_or_none("urn:uuid:1234") == "urn:uuid:1234"


def test_shadow_cancelled_never_live():
    pytest.importorskip("icalendar")
    for status in ("ｃａｎｃｅｌｌｅｄ", "cancelle&#100;"):
        assert cancelled_status(status) is True, status
    assert cancelled_status("CONFIRMED") is False
    tmp, store = _store()
    with tmp:
        assert store.import_ics(_ics("keep1")) == 1
        assert store.import_ics(
            _ics("keep1", "STATUS:ｃａｎｃｅｌｌｅｄ\r\n")) == 0
        assert store.list() == []


def test_account_garbage_prefix_never_hides_real():
    assert account_ids_or_none([123] * 10000 + ["alice"]) == ["alice"]
    assert account_ids_or_none(["alice"] * 10000 + ["bob"]) == \
        ["alice", "bob"]


def test_empty_id_add_is_visible_and_deletable():
    from src.calendar_ledger.calendar_store import CalendarEvent

    tmp, store = _store()
    with tmp:
        event = store.add(CalendarEvent(
            id="", title="empty id",
            start=datetime(2030, 1, 1, tzinfo=timezone.utc)))
        assert event.id
        assert [e.id for e in store.list()] == [event.id]
        assert store.get(event.id) is not None
        assert store.delete(event.id) is True


def test_caldav_query_credential_refused():
    for bad in ("https://example.com/cal?password=x",
                "https://example.com/cal?token=" + S,
                "https://example.com/cal?x=1"):
        assert caldav_url_or_none(bad) is None, bad
    assert caldav_url_or_none(
        "https://nextcloud.local/remote.php/dav") is not None
