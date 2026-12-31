"""schedule-check-f: scheduler_value residual exact/secret/bounded."""
from src.common import scheduler_value as s

SECRET = "sk-" + "A" * 40


def test_garbage_defaults_and_caps_never_ride_or_crash():
    assert s.tick_interval("x", default=float("inf")) == 5.0
    assert s.tick_interval("x", default=SECRET) == 5.0
    assert s.tick_interval("x", default=-5) == 5.0
    assert s.stop_timeout("x", default=10 ** 18) == 5.0
    assert s.count_or_zero(5, cap="x") == 5
    assert s.count_or_zero(5, cap=-1) == 0
    assert s.count_or_zero(5, cap=True) == 5
    assert s.job_limit("x", default=-1) == 100
    assert s.job_limit("x", default=10 ** 9) == 500
    assert s.retry_seconds("x", SECRET, 300) == 5.0
    assert s.retry_seconds(5, 5, "x") == 5.0


def test_giant_int_and_garbage_bounds_never_crash():
    assert s.minutes_or_none(10 ** 400, maximum=100, allow_zero=True) is None
    assert s.minutes_or_none(5, maximum="x", allow_zero=True) is None
    assert s.minutes_or_none(10 ** 18, maximum=float("inf"),
                             allow_zero=True) is None
    assert s.minutes_or_none(30, maximum=100, allow_zero=True) == 30.0
    assert s.due_epoch_or_none(10 ** 400) is None
    assert s.retry_seconds(10 ** 400, 5, 300) == 5.0
    assert s.retry_seconds(10 ** 18, 5, float("inf")) == 3600.0
    assert s.judged_interval_seconds(60, minimum="x") is None
    assert s.judged_interval_seconds(-5, minimum=-10) is None
    assert s.judged_interval_seconds(60, minimum=1) == 60


def test_presentation_title_id_secret_invisible():
    assert s.presentation_text(SECRET) == ""
    assert "\u202e" not in s.presentation_text("a\u202eb")
    assert s.presentation_text("abc", limit="x") == "abc"
    assert s.presentation_text("abcdef", limit=-2) == "abcdef"
    assert s.presentation_text("  hello  ") == "hello"
    assert s.event_title_or_empty(SECRET) == ""
    assert "\u202e" not in s.event_title_or_empty("a\u202eb\u200b")
    assert s.event_title_or_empty("Team lunch") == "Team lunch"
    assert s.event_id_or_none(SECRET) is None
    assert s.event_id_or_none(10 ** 100) is None
    assert s.event_id_or_none(-5) is None
    assert s.event_id_or_none(42) == 42
    assert s.event_id_or_none(" evt-1 ") == "evt-1"


def test_target_date_and_cron_must_be_real():
    assert s.judged_target_date("banana") is None
    assert s.judged_target_date("2026-99-99") is None
    assert s.judged_target_date("2026-01-01\u202e") is None
    assert s.judged_target_date("2026-01-02") == "2026-01-02"
    assert s.judged_cron_outcome(
        {"cron": "banana", "description": "x"}) is None
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *",
         "description": "a\u200b\u034f\u2028b"}) is None
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * 1-5", "description": "weekdays"}) == {
        "cron": "0 9 * * 1-5", "description": "weekdays"}


def test_filter_giant_secret_and_claimed_scan_bounded():
    assert s.filter_matches(
        {"filters": {"a": 10 ** 5000}}, {"a": 10 ** 5000}) is False
    assert s.filter_matches(
        {"filters": {"a": float("inf")}}, {"a": float("inf")}) is False
    assert s.filter_matches(
        {"filters": {SECRET: "x"}}, {SECRET: "x"}) is False
    assert s.filter_matches({"filters": {"a": "yes"}}, {"a": "yes"})
    assert s.claimed_job_rows([0] * 200000 + [{"id": 1}], 10) == []
    assert s.claimed_job_rows([{"id": 1}], 10) == [{"id": 1}]


def test_job_row_stats_names_error_fallback():
    row = [1, "k", "n", "{}", "pending", "2026-01-01", 1, 3,
           SECRET, "null", "2026-01-01", None, None, None, 60, 1,
           "space", 0]
    assert s.job_fields_or_none(row)["last_error"] is None
    assert s.stats_dict({" a ": 1, "a": 999}) == {"a": 1}
    assert s.name_list(["a", " a ", SECRET, "b"]) == ["a", "b"]
    parts = s.schedule_error_parts(None, SECRET)
    assert SECRET not in str(parts)
