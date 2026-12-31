"""scheduler-check-d 2026-12-27 guards: shadow/invisible identity,
split-secret cron outcome, noncanonical stamps, duplicate garbage
rows, numeric filter consistency, -0.0 normalization."""
from __future__ import annotations

from src.common import scheduler_value as s

SECRET = "sk-" + "a" * 40


def test_label_invisible_shadow_identity():
    for ch in ("\u034f", "\ufe0f", "\U000e0100"):
        assert s.label_or_empty("abc" + ch) == ""
        assert s.label_or_empty("ab" + ch + "c") == ""
    assert s.name_list(["abc", "abc\u034f"]) == ["abc"]
    assert s.stats_dict({"abc": 1, "abc\u034f": 2}) == {"abc": 1}
    assert s.expired_run_ids(["abc", "abc\u034f"]) == ["abc"]
    # ZWNJ/ZWJ legitimate names and emoji display stay.
    assert s.label_or_empty("a\u200cb")
    assert s.presentation_text("ok \u2764\ufe0f")


def test_cron_outcome_split_secret_and_unicode_digits():
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": "run sk- " + "a" * 40}) is None
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": "sk-\u00a0" + "a" * 40}) is None
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": "x\ufdd0"}) is None
    assert s.judged_cron_outcome(
        {"cron": "٠١ ٩ * * *", "description": "x"}) is None
    assert s.judged_cron_outcome(
        {"cron": "*/٢ * * * *", "description": "x"}) is None
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": "daily \u2764\ufe0f"}) is not None


def test_stamp_canonical_and_target_utc_date():
    assert s._stamp_or_none("20260101T090000", future_ok=True) == \
        "2026-01-01T09:00:00"
    assert s._stamp_or_none("2026-01-01 09:00:00", future_ok=True) == \
        "2026-01-01T09:00:00"
    assert s.judged_target_date("2026-01-01T23:00:00-05:00") == "2026-01-02"
    assert s.judged_target_date("2026-01-02") == "2026-01-02"


def test_duplicate_garbage_rows_never_double_fire():
    assert s.trigger_rows(
        [{"trigger_key": SECRET}, {"trigger_key": SECRET}]) == []
    assert s.claimed_job_rows([{"id": SECRET}, {"id": SECRET}], 10) == []
    assert len(s.trigger_rows([{"trigger_key": "ok"}])) == 1
    assert len(s.claimed_job_rows([{"id": 1}, {"id": 1}], 10)) == 1


def test_status_secret_and_huge_scan():
    assert s.job_status_or_none(SECRET, [SECRET]) is None
    assert s.job_status_or_none("running", ["x" * 100000, "running"]) == "running"
    assert s.job_status_or_none("running\u034f", ["running"]) == "running"


def test_numeric_filter_and_negative_zero():
    assert s.filter_matches({"filters": {"a": 0}}, {"a": -0.0})
    assert s.filter_matches({"filters": {"a": 1}}, {"a": 1.0})
    assert not s.filter_matches({"filters": {"a": True}}, {"a": 1})
    assert repr(s.retry_seconds(-0.0, 5, 300)) == "0.0"
    assert repr(s.minutes_or_none(-0.0, maximum=60, allow_zero=True)) == "0.0"
