"""日历导入幂等：同一 UID 重复导入/CalDAV 重同步不得复制日程。"""
from datetime import datetime, timedelta, timezone

import pytest

from src.calendar_ledger.calendar_store import CalendarEvent, CalendarStore


def _at(hour=9):
    return datetime(2026, 12, 27, hour, tzinfo=timezone.utc)


@pytest.fixture()
def cal(tmp_path):
    return CalendarStore(path=tmp_path / "cal.db")


def _event(uid="uid-1", title="晨会", account_id="alice", hour=9):
    return CalendarEvent(
        id="ignored-on-upsert", title=title, start=_at(hour),
        end=_at(hour) + timedelta(hours=1), location="A",
        description="", source="caldav", uid=uid, account_id=account_id)


def test_upsert_same_uid_updates_not_duplicates(cal):
    first = cal.upsert_imported(_event())
    second = cal.upsert_imported(_event(title="晨会改期", hour=10))
    rows = cal.list(account_ids={"alice"})
    assert len(rows) == 1
    assert rows[0].id == first.id == second.id
    assert rows[0].title == "晨会改期"
    assert rows[0].start == _at(10)


def test_upsert_uid_scoped_by_account(cal):
    cal.upsert_imported(_event(account_id="alice"))
    cal.upsert_imported(_event(account_id="bob", title="他的"))
    assert [e.title for e in cal.list(account_ids={"alice"})] == ["晨会"]
    assert [e.title for e in cal.list(account_ids={"bob"})] == ["他的"]


def test_upsert_cleans_preexisting_duplicates(cal):
    # 旧版重复同步已复制出的同 UID 行：下一次导入收敛为一行。
    cal.create("晨会", _at(), uid="uid-1", account_id="alice")
    cal.create("晨会", _at(), uid="uid-1", account_id="alice")
    cal.upsert_imported(_event(title="晨会最新"))
    rows = cal.list(account_ids={"alice"})
    assert len(rows) == 1
    assert rows[0].title == "晨会最新"


def test_create_rejects_blank_title_and_end_before_start(cal):
    with pytest.raises(ValueError):
        cal.create("   ", _at(), account_id="alice")
    with pytest.raises(ValueError):
        cal.create("倒置", _at(10), end=_at(9), account_id="alice")
    assert cal.list(account_ids={"alice"}) == []


def test_import_ics_twice_idempotent_and_all_day_end(cal):
    pytest.importorskip("icalendar")
    ics = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//t//t//EN\r\n"
        "BEGIN:VEVENT\r\nUID:evt-1\r\nSUMMARY:全天活动\r\n"
        "DTSTART;VALUE=DATE:20261227\r\nDTEND;VALUE=DATE:20261228\r\n"
        "END:VEVENT\r\nEND:VCALENDAR\r\n"
    ).encode()
    assert cal.import_ics(ics, account_id="alice") == 1
    assert cal.import_ics(ics, account_id="alice") == 1
    rows = cal.list(account_ids={"alice"})
    assert len(rows) == 1
    assert rows[0].end == datetime(2026, 12, 28, tzinfo=timezone.utc)
