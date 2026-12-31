"""reminder-check-g guards: shadow/invisible/consistency residual."""
from src.common.reminder_value import (
    clean_reminder_record, judged_ack_status, judged_reminder_id,
    judged_reminder_outcome, judged_reminder_space_ids,
    judged_reminder_text, judged_reminder_title)

SECRET = "sk-" + "a" * 40
BASE = {"id": "r1", "user_id": "u1", "title": "t", "status": "active",
        "repeat_kind": "daily", "hour": 9, "minute": 30,
        "run_at": "2026-01-01T09:30:00",
        "created_at": "2025-12-31T00:00:00",
        "updated_at": "2025-12-31T00:00:00"}


def test_shadow_identity_canonical():
    assert judged_reminder_id("cafe\u0301") == "caf\u00e9"
    assert judged_reminder_id("a\u00a0b") == "a b"
    assert judged_reminder_space_ids(
        ["cafe\u0301", "caf\u00e9", "a\u00a0b", "a b"]) == ["caf\u00e9", "a b"]
    assert judged_reminder_title("a\u3000b") == "a b"
    # ZWNJ/ZWJ legitimate names and emoji VS in body retained.
    assert judged_reminder_title("a\u200db") == "a\u200db"
    assert judged_reminder_text("ok \u2764\ufe0f", 100) == "ok \u2764\ufe0f"


def test_noncharacter_and_no_substance():
    assert judged_reminder_id("a\ufdd0") == ""
    assert judged_reminder_title("\ufffe") == ""
    assert judged_reminder_title("\u0301\u0301") == ""
    assert judged_reminder_title("\u200d") == ""
    assert judged_reminder_id("\u0301") == ""
    assert judged_reminder_text("a\U000e0100b", 100) == ""


def test_shadow_status_repeat_ack_read_true():
    for raw, want in (("active\u200b", "active"), ("ACTIVE", "active"),
                      ("completed\u034f", "completed"),
                      ("cancelled\ufe0f", "cancelled")):
        assert clean_reminder_record(dict(BASE, status=raw))["status"] == want
    for raw, want in (("daily\u200b", "daily"), ("DAILY", "daily"),
                      ("weekly\u00a0", "weekly")):
        rec = dict(BASE, repeat_kind=raw, weekday=3)
        assert clean_reminder_record(rec)["repeat_kind"] == want
    assert judged_ack_status("done\u200b") == "done"
    assert clean_reminder_record(dict(BASE, status="bogus"))["status"] \
        == "cancelled"


def test_run_at_canonical_bounded():
    clean = lambda **kw: clean_reminder_record(dict(BASE, **kw))
    assert clean(run_at="2026-01-01")["run_at"] == ""
    assert clean(run_at="0001-01-01T00:00:00")["run_at"] == ""
    assert clean(run_at="9999-12-31T23:59:59")["run_at"] == ""
    # Aware stamps canonicalize to naive UTC (producer shape).
    assert clean(run_at="2026-01-01T09:30:00+08:00")["run_at"] \
        == "2026-01-01T01:30:00"
    assert clean(run_at="2026-01-01T09:30:00Z")["run_at"] \
        == "2026-01-01T09:30:00"
    assert clean(run_at="20260101T093000")["run_at"] \
        == "2026-01-01T09:30:00"
    assert clean(created_at="9999-01-01T00:00:00")["created_at"] == ""
    assert clean(last_fired_at="9999-01-01T00:00:00")["last_fired_at"] is None
    assert clean()["run_at"] == "2026-01-01T09:30:00"


def test_last_error_split_secret():
    clean = lambda le: clean_reminder_record(dict(BASE, last_error=le))
    assert clean(SECRET)["last_error"] is None
    assert clean("sk- " + "a" * 40)["last_error"] is None
    assert clean("sk-\u00a0" + "a" * 40)["last_error"] is None
    assert clean("sk-\U000e0100" + "a" * 40)["last_error"] is None
    assert clean("disk full")["last_error"] == "disk full"


def test_repeat_consistency_and_outcome():
    clean = lambda **kw: clean_reminder_record(dict(BASE, **kw))
    assert clean(repeat_kind="weekly", weekday=None)["repeat_kind"] == "once"
    assert clean(repeat_kind="daily", hour=None)["repeat_kind"] == "once"
    assert clean(repeat_kind="once", weekday=3)["weekday"] is None
    assert clean(repeat_kind="weekly", weekday=3)["repeat_kind"] == "weekly"
    out = {"run_at_epoch_us": 1767225600000000, "title": "t",
           "repeat_kind": "weekly", "weekday": 3, "hour": 9,
           "minute": 0, "lead_minutes": 0}
    assert judged_reminder_outcome(dict(out))["weekday"] == 3
    assert judged_reminder_outcome(dict(out, weekday=None)) is None
    assert judged_reminder_outcome(dict(out, hour=None)) is None
    assert judged_reminder_outcome(
        dict(out, repeat_kind="once", weekday=3)) is None
    assert judged_reminder_outcome(
        dict(out, repeat_kind="daily", weekday=3)) is None
    assert judged_reminder_outcome(dict(out, run_at_epoch_us=0)) is None
    assert judged_reminder_outcome(
        dict(out, run_at_epoch_us=253402300799000000)) is None
    # Once with clock fields (date/clock producer shape) retained.
    once = dict(out, repeat_kind="once", weekday=None)
    assert judged_reminder_outcome(once)["hour"] == 9
