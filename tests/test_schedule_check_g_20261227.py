"""schedule-check-g: shadow identity, split secret, cron/row consistency."""
from datetime import datetime, timezone

from src.common import scheduler_value as s

SECRET = "sk-" + "A" * 40
SPLIT = "sk- " + "A" * 40


def test_shadow_identity_canonical_and_invisible_rejected():
    assert s.label_or_empty("cafe\u0301") == "caf\u00e9"
    assert s.label_or_empty("a\u00a0b") == "a b"
    assert s.label_or_empty("job\ufdd0") == ""
    assert s.label_or_empty("job\ufffe") == ""
    assert s.label_or_empty("\u0301\u0301") == ""
    assert s.label_or_empty("\u200d") == ""
    assert s.label_or_empty(SPLIT) == ""
    assert s.label_or_empty("family \U0001f468\u200d\U0001f469") != ""
    assert s.stats_dict({"caf\u00e9": 1, "cafe\u0301": 2,
                         "a\u00a0b": 3, "a b": 4}) == {
        "caf\u00e9": 1, "a b": 3}
    assert s.name_list(["caf\u00e9", "cafe\u0301", "a\u00a0b",
                        "a b"]) == ["caf\u00e9", "a b"]
    assert s.expired_run_ids(["x", "x", "cafe\u0301",
                              "caf\u00e9"]) == ["x", "caf\u00e9"]


def test_split_secret_and_nonchar_display():
    assert s.presentation_text(SPLIT) == ""
    assert s.presentation_text("sk-\u00a0" + "A" * 40) == ""
    assert s.event_title_or_empty("meet\ufdd0ing") == "meeting"
    assert s.presentation_text("cafe\u0301") == "caf\u00e9"
    parts = s.schedule_error_parts(None, SPLIT)
    assert "A" * 40 not in str(parts)


def test_status_shadow_reads_true_status():
    assert s.job_status_or_none(
        "running\u200b", ["running", "done"]) == "running"
    assert s.job_status_or_none(
        "RUNNING", ["running"]) == "running"
    assert s.job_status_or_none(
        "retry\u00a0wait", ["retry_wait"]) is None
    assert s.job_status_or_none("banana", ["running"]) is None


def test_cron_fields_must_be_real_ranges():
    for cron in ("99 99 99 99 99", "banana split foo bar baz",
                 "0 24 * * *", "*/0 * * * *", "0 9 * * 8",
                 "0 9 32 * *", "0 9 * 13 *", "5-1 * * * *"):
        assert s.judged_cron_outcome(
            {"cron": cron, "description": "x"}) is None, cron
    assert s.judged_cron_outcome(
        {"cron": "*/15 9-17 * JAN MON-FRI",
         "description": "work"}) == {
        "cron": "*/15 9-17 * JAN MON-FRI", "description": "work"}
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * 0", "description": "sun"}) is not None


def test_filter_bool_exact_shadow_key_split_secret():
    assert s.filter_matches({"filters": {"a": "1"}}, {"a": 1}) is True
    assert s.filter_matches(
        {"filters": {"a": True}}, {"a": "True"}) is False
    assert s.filter_matches({"filters": {"a": True}}, {"a": 1}) is False
    assert s.filter_matches({"filters": {"a": 1}}, {"a": 1}) is True
    assert s.filter_matches(
        {"filters": {"a\u00a0b": 1}}, {"a b": 1}) is True
    assert s.filter_matches(
        {"filters": {"a": SPLIT}}, {"a": SPLIT}) is False


def test_job_row_timestamps_attempts_consistency():
    row = [1, "k", "n", "{}", "running", "banana", 5, 3,
           "err " + SPLIT, None, "9999-01-01", "banana",
           None, None, 60, 0, "space", 0]
    judged = s.job_fields_or_none(row)
    assert judged["run_at"] == ""
    assert judged["created_at"] == ""
    assert judged["completed_at"] is None
    assert judged["attempts"] == 3
    assert judged["last_error"] is None
    row2 = [1, "k", "n", "{}", "done", "2026-01-02T00:00:00",
            1, 3, None, None, "2026-01-03T00:00:00",
            "2026-01-01T00:00:00", None, None, 60, 0, "s", 0]
    assert s.job_fields_or_none(row2)["completed_at"] is None
    row3 = [1, "k", "n", "{}", "pending", "2026-01-01", 1, 3,
            None, "null", "2026-01-01", None, None, None, 60, 1,
            "space", 0]
    judged3 = s.job_fields_or_none(row3)
    assert judged3["run_at"] == "2026-01-01"
    assert judged3["created_at"] == "2026-01-01"


def test_due_datetime_and_duplicate_rows():
    assert s.due_epoch_or_none(1) is None
    assert s.due_epoch_or_none(1767225600) == 1767225600.0
    assert s.datetime_or_none(datetime(1, 1, 1)) is None
    assert s.datetime_or_none(datetime(9999, 1, 1)) is None
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert s.datetime_or_none(now) == now
    assert s.claimed_job_rows(
        [{"id": 1}, {"id": 1}, {"id": 2}], 10) == [
        {"id": 1}, {"id": 2}]
    assert s.trigger_rows(
        [{"trigger_key": "t"}, {"trigger_key": "t"},
         {"trigger_key": "u"}]) == [
        {"trigger_key": "t"}, {"trigger_key": "u"}]
    assert s.queue_dict({"by_priority": {}, "active": 5,
                         "max_queue": 10,
                         "critical_reserve": 999})[
        "critical_reserve"] == 10
