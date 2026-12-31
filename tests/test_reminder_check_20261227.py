"""reminder-check guards 20261227.

Container titles/space must never repr (secret) into storage,
"false" must never read as a snooze flag refiring a completed
reminder, bool/float must never pose as version/delivery_id,
inf/huge snooze minutes must fail before ack (no lost ack),
bare-string delivery_ids must never char-split, and one tampered
stored row must never kill the whole list/describe.
"""
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from src.tasks.reminder_time import ReminderSpec
from src.tasks.reminders import ReminderService, ReminderStore

SECRET = {"api_key": "SECRET123"}


class _FakeScheduler:
    owner = "fake"

    def __init__(self):
        self.calls = []
        self._now = datetime.now(timezone.utc).replace(tzinfo=None)

    def now(self):
        return self._now

    def enqueue(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return len(self.calls)

    def cancel_jobs_by_prefix(self, prefix):
        return 0

    def audit_event(self, *args):
        pass

    def list_dead_letters(self, limit=100):
        return []


def _svc(tmp_path):
    store = ReminderStore(str(tmp_path / "rem.db"))
    return ReminderService(_FakeScheduler(), store=store,
                           notifier=object()), store


def _future():
    return (datetime.now(timezone.utc) + timedelta(days=1)).strftime(
        "%Y-%m-%dT%H:%M")


def _tamper(store, sql, params=()):
    conn = sqlite3.connect(store.db_path)
    conn.execute(sql, params)
    conn.commit()
    conn.close()


def test_tampered_row_never_kills_list(tmp_path):
    svc, store = _svc(tmp_path)
    created = svc.create_explicit("u1", title="开会", run_at_local=_future())
    _tamper(store, "UPDATE reminders SET version='garbage', hour=99,"
                   " minute=-5, weekday=9, lead_minutes='x',"
                   " repeat_kind='weekly', run_at='garbage'")
    listed = svc.list("u1")
    assert len(listed) == 1
    assert listed[0]["version"] == 0
    assert listed[0]["run_at"] == ""
    assert listed[0]["human_time"] == "时间读不出来"
    assert svc._next_run_at(store.get(created["id"]),
                            datetime.now(timezone.utc).replace(
                                tzinfo=None)) is None
    # update still works and mints a fresh version
    updated = svc.update_explicit("u1", created["id"], title="新标题",
                                  run_at_local=_future())
    assert updated["status"] == "updated"


def test_container_inputs_never_repr_or_crash(tmp_path):
    svc, store = _svc(tmp_path)
    fut = _future()
    for kwargs in ({"title": SECRET, "run_at_local": fut},
                   {"title": "x", "run_at_local": SECRET},
                   {"title": "x", "run_at_local": fut,
                    "lead_minutes": float("inf")},
                   {"title": "x", "run_at_local": fut,
                    "lead_minutes": SECRET},
                   {"title": "x", "run_at_local": fut,
                    "lead_minutes": True}):
        with pytest.raises(ValueError) as exc:
            svc.create_explicit("u1", **kwargs)
        assert "SECRET123" not in str(exc.value)
    created = svc.create_explicit("u1", title="x" * 100000,
                                  run_at_local=fut)
    assert len(created["title"]) == 500
    assert "SECRET123" not in store.get(created["id"])["title"]


def test_update_container_title_rejected(tmp_path):
    svc, store = _svc(tmp_path)
    created = svc.create_explicit("u1", title="开会", run_at_local=_future())
    with pytest.raises(ValueError):
        svc.update_explicit("u1", created["id"], title=SECRET)
    assert store.get(created["id"])["title"] == "开会"


def test_fake_snooze_flag_never_refires_completed(tmp_path):
    svc, store = _svc(tmp_path)
    fut = _future()
    created = svc.create_explicit("u1", title="开会", run_at_local=fut)
    _tamper(store, "UPDATE reminders SET status='completed',"
                   " repeat_kind='once', version=1")
    for payload in (
            {"reminder_id": created["id"], "version": True,
             "occurrence": fut, "user_id": "u1", "snooze": "false"},
            {"reminder_id": created["id"], "version": 1.9,
             "occurrence": fut, "user_id": "u1", "snooze": True},
            "garbage",
            {"reminder_id": SECRET, "version": 1,
             "occurrence": fut, "user_id": "u1"}):
        result = svc.handle_fire(payload)
        assert result["status"] == "skipped"
    assert svc.handle_dead_letter("garbage") is None
    assert svc.handle_digest("garbage")["status"] == "skipped"


def test_snooze_garbage_minutes_fail_before_ack(tmp_path):
    svc, store = _svc(tmp_path)
    fut = _future()
    created = svc.create_explicit("u1", title="开会", run_at_local=fut)
    _tamper(store, "UPDATE reminders SET status='completed'")
    store.record_delivery(reminder_id=created["id"], user_id="u1",
                          occurrence="2027-01-01T08:00:00", status="delivered",
                          channels=[], error=None, now_iso=fut)
    for bad in (float("inf"), 10 ** 12, SECRET, True, 0, -5):
        result = svc.snooze("u1", reminder_id=created["id"], minutes=bad)
        assert result["status"] == "error"
    # ack untouched: still pending, valid snooze still possible
    pending = store.latest_pending_ack("u1")
    assert pending is not None and pending["ack_status"] is None
    ok = svc.snooze("u1", reminder_id=created["id"], minutes=5)
    assert ok["status"] == "snoozed" and ok["minutes"] == 5


def test_bare_string_delivery_ids_never_char_split(tmp_path):
    svc, store = _svc(tmp_path)
    fut = _future()
    created = svc.create_explicit("u1", title="开会", run_at_local=fut)
    for occ in ("o1", "o2"):
        store.record_delivery(reminder_id=created["id"], user_id="u1",
                              occurrence=occ, status="missed", channels=[],
                              error=None, now_iso=fut)
    store.mark_digested("12", fut)
    assert all(d["digested_at"] is None
               for d in store.list_deliveries("u1"))
    ids = [d["id"] for d in store.list_deliveries("u1")]
    store.mark_digested(ids, fut)
    assert all(d["digested_at"] for d in store.list_deliveries("u1"))
    # bool/float delivery_id never poses as delivery 1
    assert svc.done("u1", delivery_id=True)["status"] == "error"
    assert svc.done("u1", delivery_id=1.9)["status"] == "error"
    assert store.ack_delivery(1, "u1", SECRET, fut) is False
    assert store.get(SECRET) is None


def test_container_space_never_persisted(tmp_path):
    svc, store = _svc(tmp_path)
    spec = ReminderSpec(
        title="t",
        run_at=datetime.now(timezone.utc).replace(tzinfo=None)
        + timedelta(days=1),
        repeat_kind="once", weekday=None, hour=8, minute=0,
        time_text="", source_text="", lead_minutes=0)
    record = store.create(reminder_id="rid1", user_id="u1", spec=spec,
                          now_iso=_future(), space_id=SECRET)
    assert record["space_id"] is None
    assert "SECRET123" not in str(record)
    assert svc.failures("u1", limit=SECRET)["count"] == 0
    assert svc.failures("u1", limit=-1)["count"] == 0
