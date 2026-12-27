"""calendar-check 20261227 guards: residual shape fail-closed."""
from datetime import date, datetime, timezone

import pytest

from src.calendar_ledger.calendar_store import CalendarEvent, CalendarStore

UTC = timezone.utc
NOW = datetime(2026, 12, 27, 10, tzinfo=UTC)
SECRET = {"api_key": "SECRET"}


def _cal(tmp_path):
    cal = CalendarStore(path=tmp_path / "c.db")
    cal.create("good", NOW, account_id="a")
    cal.create("other", NOW, account_id="b")
    return cal


def test_account_set_bare_string_and_garbage(tmp_path):
    cal = _cal(tmp_path)
    assert [e.title for e in cal.list(account_ids="a")] == ["good"]
    assert cal.list(account_ids="ab") == []
    assert cal.list(account_ids=[SECRET]) == []
    assert [e.title for e in cal.list(account_ids=["a", SECRET, "a"])] == ["good"]
    assert cal.delete("x", account_ids=[SECRET]) is False


def test_create_garbage_fields_rejected_no_echo(tmp_path):
    cal = _cal(tmp_path)
    for kwargs in ({"title": SECRET}, {"title": "x" * 100000},
                   {"title": "t", "location": SECRET},
                   {"title": "t", "description": ["x"]},
                   {"title": "t", "account_id": SECRET},
                   {"title": "t", "source": SECRET},
                   {"title": "t", "uid": SECRET}):
        title = kwargs.pop("title")
        with pytest.raises(ValueError) as exc:
            cal.create(title, NOW, **{"account_id": "a", **kwargs})
        assert "SECRET" not in str(exc.value)
    with pytest.raises(ValueError):
        cal.create("t", "2026-12-27", account_id="a")
    # date start is a legitimate all-day shape
    ev = cal.create("allday", date(2026, 12, 28), account_id="a")
    assert ev.start == datetime(2026, 12, 28, tzinfo=UTC)
    assert [e.title for e in cal.list(account_ids={"a"})] == ["good", "allday"]


def test_bad_stored_rows_skipped_not_kill_list(tmp_path):
    cal = _cal(tmp_path)
    with cal._connect() as conn:
        conn.execute("INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
                     ("bad1", "bad", "not-a-date", None, "", "", "local",
                      "u1", "a", "2026-01-01"))
        conn.execute("INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
                     ("bad2", "badend", "2026-12-27T11:00:00+00:00",
                      "garbage", "", "", "local", "u2", "a", "2026-01-01"))
    titles = [e.title for e in cal.list(account_ids={"a"})]
    assert titles == ["good", "badend"]
    assert cal.get("bad1") is None
    assert cal.get(SECRET) is None
    assert cal.delete(SECRET, account_ids={"a"}) is False


def test_due_and_window_garbage(tmp_path):
    cal = _cal(tmp_path)
    assert [e.title for e in cal.due_events(
        now=NOW, within_minutes="60", account_ids={"a"})] == ["good"]
    assert cal.due_events(now=NOW, within_minutes=-5,
                           account_ids={"a"})[0].title == "good"
    assert cal.due_events(now=NOW, within_minutes=10 ** 12,
                           account_ids={"a"})[0].title == "good"
    with pytest.raises(ValueError):
        cal.list(start="2026", account_ids={"a"})


def test_import_and_path_garbage(tmp_path):
    cal = _cal(tmp_path)
    with pytest.raises(ValueError):
        cal.import_ics(SECRET, account_id="a")
    with pytest.raises(ValueError):
        cal.import_ics(b"BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n",
                       source=SECRET, account_id="a")
    with pytest.raises(ValueError):
        CalendarStore(path=SECRET)


def test_add_event_garbage_id(tmp_path):
    cal = _cal(tmp_path)
    with pytest.raises(ValueError) as exc:
        cal.add(CalendarEvent(id=SECRET, title="t", start=NOW, account_id="a"))
    assert "SECRET" not in str(exc.value)
