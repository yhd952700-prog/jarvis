"""reminder-check-h 20261228: write/read residual shapes."""
from datetime import datetime

import pytest

from src.common.reminder_value import (
    judged_reminder_id, judged_reminder_space_ids)
from src.tasks.reminder_time import ReminderSpec
from src.tasks.reminders import ReminderStore

SECRET = "sk-" + "a" * 30
NOW = "2026-12-28T00:00:00"
RUN = "2027-01-01T08:00:00"


def _store(tmp_path):
    return ReminderStore(str(tmp_path / "r.db"))


def _spec(**kw):
    base = dict(title="喝水", run_at=datetime(2027, 1, 1, 8),
                repeat_kind="once", weekday=None, hour=8, minute=0,
                time_text="2027-01-01 08:00", source_text="",
                lead_minutes=0)
    base.update(kw)
    return ReminderSpec(**base)


def _create(store, **kw):
    return store.create(reminder_id="r1", user_id="alice",
                        spec=_spec(**kw), now_iso=NOW)


def test_identity_second_spellings_refused(tmp_path):
    for bad in ("agent:alice", "human/alice", "alice:ads",
                "alice::$DATA", "%61lice", "alice%2fbob", "CON",
                "alice.", ".alice", "-alice", "a..b", "alice@",
                "system", "admin", "a//b", "a/./b", "../alice",
                "alice\\bob", "*"):
        assert judged_reminder_id(bad) == "", bad
    assert judged_reminder_id("ａｌｉｃｅ") == "alice"
    assert judged_reminder_id("alice@example.com") == "alice@example.com"
    assert judged_reminder_id("café") == "café"
    assert judged_reminder_id("__digest__") == "__digest__"
    assert judged_reminder_space_ids(
        ["Alice", "ALICE", "ａｌｉｃｅ", "bob"]) == ["Alice", "bob"]


def test_create_rearm_consistency(tmp_path):
    store = _store(tmp_path)
    for kw in (dict(title=""), dict(title={"x": SECRET}),
               dict(repeat_kind="weekly", weekday=None),
               dict(repeat_kind="daily", hour=None),
               dict(repeat_kind="bogus"),
               dict(run_at=datetime(9999, 1, 1)),
               dict(run_at=datetime(1999, 1, 1)),
               dict(weekday=3)):
        with pytest.raises(ValueError):
            _create(store, **kw)
    with pytest.raises(ValueError):
        store.create(reminder_id="r1", user_id="alice", spec=_spec(),
                     now_iso="garbage")
    rec = _create(store)
    assert rec["title"] == "喝水" and rec["run_at"] == RUN
    # rearm garbage never crashes / never writes raw secret/9999
    assert store.rearm("r1", "alice", spec=_spec(title={"x": 1}),
                       version=2, now_iso=NOW) is None
    assert store.rearm("r1", "alice",
                       spec=_spec(title=SECRET,
                                  run_at=datetime(9999, 1, 1)),
                       version=2, now_iso="garbage") is None
    raw = store._conn.execute(
        "SELECT title, run_at, version FROM reminders").fetchall()
    assert raw == [("喝水", RUN, 1)]
    ok = store.rearm("r1", "alice", spec=_spec(title="开会"),
                     version=2, now_iso=NOW)
    assert ok["title"] == "开会" and ok["version"] == 2


def test_stamp_and_error_write_faces(tmp_path):
    store = _store(tmp_path)
    _create(store)
    store.set_error("r1", SECRET, "garbage")
    store.set_error("r1", {"x": 1}, NOW)  # no crash
    store.set_run_at("r1", "9999-01-01T00:00:00", "garbage")
    store.mark_fired("r1", "9999-01-01T00:00:00",
                     next_run_at="garbage", now_iso="garbage")
    raw = store._conn.execute(
        "SELECT run_at, last_fired_at, last_error, updated_at, status"
        " FROM reminders").fetchall()
    assert raw == [(RUN, None, None, NOW, "active")]
    store.set_error("r1", "通道失败", NOW)
    assert store.get("r1")["last_error"] == "通道失败"
    store.set_run_at("r1", "2027-01-02T08:00:00", NOW)
    assert store.get("r1")["run_at"] == "2027-01-02T08:00:00"
    store.mark_fired("r1", NOW, next_run_at=None, now_iso=NOW)
    rec = store.get("r1")
    assert rec["status"] == "completed" and rec["last_fired_at"] == NOW
    # shadow status filter reads the true status
    assert [r["id"] for r in store.list(
        "alice", status="COMPLETED\u200b")] == ["r1"]


def test_delivery_write_judged(tmp_path):
    store = _store(tmp_path)
    _create(store)
    base = dict(reminder_id="r1", user_id="alice", occurrence=RUN,
                status="delivered", channels=[], error=None,
                now_iso=NOW, lateness_seconds=1.5)
    for patch in (dict(status="delivered\u200b"),
                  dict(status="bogus"),
                  dict(occurrence="garbage"),
                  dict(occurrence="snooze:"),
                  dict(now_iso="garbage"),
                  dict(lateness_seconds=float("inf")),
                  dict(lateness_seconds=True),
                  dict(channels={"x": 1}),
                  dict(reminder_id="agent:r1")):
        assert store.record_delivery(**{**base, **patch}) is False, patch
    assert store._conn.execute(
        "SELECT COUNT(*) FROM reminder_deliveries").fetchone()[0] == 0
    assert store.record_delivery(**{
        **base,
        "channels": [{"channel": "toast", "ok": True,
                      "detail": SECRET, "secret": SECRET}],
        "error": SECRET, "lateness_seconds": -0.0}) is True
    raw = store._conn.execute(
        "SELECT status, channels, error, lateness_seconds"
        " FROM reminder_deliveries").fetchall()
    assert raw[0][0] == "delivered" and SECRET not in raw[0][1]
    assert raw[0][2] is None and raw[0][3] == 0.0
    assert store.has_delivered("r1", RUN) is True
    assert store.occurrence_status("r1", RUN) == "delivered"
    # snooze occurrence producer shape keeps
    assert store.record_delivery(**{
        **base, "occurrence": "snooze:abc123", "status": "missed"})


def test_dispatch_write_judged(tmp_path):
    store = _store(tmp_path)
    _create(store)
    claim = store.claim_dispatch(
        reminder_id="r1", user_id="alice", occurrence=RUN,
        idempotency_key="reminder:r1:v1:" + RUN + ":dispatch",
        owner="proc-1", now_iso=NOW)
    assert claim["status"] == "claimed"
    key = "reminder:r1:v1:" + RUN + ":dispatch"
    assert store.close_dispatch(
        key, status="delivered\u200b", channels=[], error=SECRET,
        now_iso="garbage") is False
    raw = store._conn.execute(
        "SELECT status, error, updated_at FROM reminder_dispatch"
    ).fetchall()
    assert raw == [("intent", None, NOW)]
    assert store.close_dispatch(
        key, status="delivered", channels=[], error=None,
        now_iso=NOW) is True
    again = store.claim_dispatch(
        reminder_id="r1", user_id="alice", occurrence=RUN,
        idempotency_key=key, owner="proc-1", now_iso=NOW)
    assert again == {"status": "duplicate", "existing": "delivered"}
    # garbage claim never writes a marker
    bad = store.claim_dispatch(
        reminder_id="agent:r1", user_id="alice", occurrence="garbage",
        idempotency_key=SECRET, owner={"x": 1}, now_iso="garbage")
    assert bad["status"] == "duplicate"
    assert store._conn.execute(
        "SELECT COUNT(*) FROM reminder_dispatch").fetchone()[0] == 1


def test_delivery_read_cleaned(tmp_path):
    store = _store(tmp_path)
    _create(store)
    store._conn.execute(
        "INSERT INTO reminder_deliveries (reminder_id, user_id,"
        " occurrence, status, channels, error, lateness_seconds,"
        " created_at, ack_status, acked_at, digested_at) VALUES"
        " ('r1', 'alice', ?, 'delivered\u200b', ?, ?, ?, 'garbage',"
        " 'done\u200b', 'garbage', NULL)",
        (RUN, '[{"channel": "toast", "ok": true, "detail": "'
         + SECRET + '"}]', SECRET, float("inf")))
    items = store.list_deliveries("alice")
    assert len(items) == 1
    item = items[0]
    assert item["status"] == "delivered"
    assert item["error"] is None and item["lateness_seconds"] is None
    assert item["created_at"] == "" and item["ack_status"] == "done"
    assert SECRET not in str(item["channels"])
    assert store.occurrence_status("r1", RUN) == "delivered"
    assert store.distinct_users() == ["alice"]
    counts = store.delivery_status_counts("alice")
    assert counts == {"r1": {"delivered": 1}}
