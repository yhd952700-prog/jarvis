"""Calendar sweep2: viewer write gate + timezone-correct window/order."""
from datetime import datetime, timedelta, timezone

from src.calendar_ledger.calendar_store import CalendarStore
from src.gateway import calendar_ledger as cl
from src.gateway.account_context import require_write_account_principal

UTC = timezone.utc
PLUS8 = timezone(timedelta(hours=8))


def test_window_and_order_across_offsets(tmp_path):
    cal = CalendarStore(path=tmp_path / "cal.db")
    # 17:00+08:00 == 09:00Z ; 10:00Z is later but lexically smaller start string
    cal.create("plus8", datetime(2026, 12, 27, 17, tzinfo=PLUS8), account_id="a")
    cal.create("utc10", datetime(2026, 12, 27, 10, tzinfo=UTC), account_id="a")
    assert [e.title for e in cal.list(account_ids={"a"})] == ["plus8", "utc10"]
    window = cal.list(start=datetime(2026, 12, 27, 9, 30, tzinfo=UTC),
                      end=datetime(2026, 12, 27, 11, tzinfo=UTC),
                      account_ids={"a"})
    assert [e.title for e in window] == ["utc10"]


def test_legacy_offset_rows_window(tmp_path):
    # Rows stored before UTC normalisation keep their offset text.
    cal = CalendarStore(path=tmp_path / "cal.db")
    with cal._connect() as conn:
        conn.execute(
            "INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("legacy1", "legacy", "2026-12-27T17:00:00+08:00", None,
             "", "", "ics-import", "u1", "a", "2026-12-26T00:00:00+00:00"))
    window = cal.list(start=datetime(2026, 12, 27, 8, tzinfo=UTC),
                      end=datetime(2026, 12, 27, 9, 30, tzinfo=UTC),
                      account_ids={"a"})
    assert [e.title for e in window] == ["legacy"]


def test_calendar_writes_require_write_principal():
    for fn in (cl.create_event, cl.delete_event, cl.import_ics,
               cl.caldav_sync, cl.delete_expense):
        import inspect
        params = inspect.signature(fn).parameters
        ctx = params["context"].default
        assert ctx.dependency is require_write_account_principal, fn.__name__
