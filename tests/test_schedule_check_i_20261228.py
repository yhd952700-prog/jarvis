"""schedule-check-i: encoded/punct secret, payload secret/shadow
keys, garbage-prefix hiding, job identity edge/injection, job
row status/identity consistency."""
from src.common import scheduler_value as s

A = "A" * 40
ENTITY = "&#115;k-" + A
PCT = "%73k-" + A
PUNCT = "s,k-" + A


def test_encoded_punct_secret_display_faces():
    assert s.presentation_text("meet " + ENTITY) == ""
    assert s.presentation_text(PUNCT) == ""
    assert s.event_title_or_empty(PCT) == ""
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": ENTITY}) is None
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": PUNCT}) is None
    assert s.filter_matches(
        {"filters": {"a": PUNCT}}, {"a": PUNCT}) is False
    assert s.filter_matches(
        {"filters": {"a": ENTITY}}, {"a": ENTITY}) is False
    row = [1, "k", "n", "{}", "running", None, 0, 3,
           "err " + PUNCT, None, "2026-12-27T00:00:00",
           None, None, None, 60, 0, "space", 0]
    assert s.job_fields_or_none(row)["last_error"] is None
    # Ordinary prose keeps.
    assert s.presentation_text("100% coverage, fish & chips")
    assert s.judged_cron_outcome(
        {"cron": "0 9 * * *",
         "description": "100% coverage & fish"}) is not None


def test_payload_secret_never_rides():
    assert s.judged_payload_dict({"note": ENTITY}) == {"note": None}
    assert s.judged_payload_dict(
        {"x": {"note": PUNCT}}) == {"x": {"note": None}}
    assert s.judged_payload_dict(
        {"x": [PCT]}) == {"x": [None]}
    assert s.judged_payload_dict(
        {"note": "sk- " + A}) == {"note": None}
    assert s.judged_enqueue_payload({"note": ENTITY}) == {"note": None}
    # Shadow secret-named keys drop, ordinary keys keep.
    assert s.judged_payload_dict(
        {"ＴＯＫＥＮ": "y", "ok": 1}) == {"ok": 1}
    assert s.judged_payload_dict(
        {"note": "100% coverage", "count": 3}) == {
            "note": "100% coverage", "count": 3}
    row = [1, "k", "n", '{"note":"' + ENTITY + '"}', "running",
           None, 0, 3, None, '{"note":"' + PCT + '"}',
           "2026-12-27T00:00:00", None, None, None, 60, 0,
           "space", 0]
    judged = s.job_fields_or_none(row)
    assert judged["payload"] == {"note": None}
    assert judged["result"] == {"note": None}


def test_payload_shadow_duplicate_keys_first_wins():
    assert s.judged_payload_dict({"a": 1, "Ａ": 2}) == {"a": 1}
    assert s.judged_payload_dict(
        {"user_name": "a", "userName": "b"}) == {"user_name": "a"}
    assert s.judged_enqueue_payload({"a": 1, "Ａ": 2}) == {"a": 1}
    assert s.judged_payload_dict(
        {"x": {"a": 1, "Ａ": 2}}) == {"x": {"a": 1}}


def test_garbage_prefix_never_hides_true_rows():
    stats = {f"token{i}": 1 for i in range(64)}
    stats["running"] = 5
    assert s.stats_dict(stats) == {"running": 5}
    assert s.name_list([""] * 1000 + ["real"]) == ["real"]
    assert s.name_list(["jarvis.backup.daily", "job"]) == [
        "jarvis.backup.daily", "job"]
    assert s.expired_run_ids([""] * 1000 + ["real"]) == ["real"]
    rows = s.trigger_rows(
        [{"trigger_key": "\u200b"}] * 1000
        + [{"trigger_key": "real"}])
    assert rows == [{"trigger_key": "real"}]
    claimed = s.claimed_job_rows(
        [{"id": "\u200b"}] * 10000 + [{"id": "real"}], 10)
    assert claimed == [{"id": "real"}]
    payload = {f"bad{i}": 0 for i in range(256)}
    payload = {"\u200b" + str(i): 0 for i in range(256)}
    payload["a"] = 1
    assert s.filter_matches({"filters": {"a": 1}}, payload) is True


def test_job_identity_edge_injection_refused():
    for bad in ("(alice)", ".alice", "alice,", "alice;bob",
                "alice|bob", "alice<bob", "alice?x=1",
                "alice#frag", "-alice", "a..b", "alice::bob"):
        assert s.judged_job_identity(bad, 200) is None, bad
    for good in ("daily.backup-1_2", "routine:daily:2026-12-28",
                 "Daily Backup", "café-job", "每日备份",
                 "alice@example.com", "jarvis.backup.daily",
                 "jarvis.local.heartbeat",
                 # ci40: system-job idempotency keys derived
                 # from the job name keep (seed/converge).
                 "jarvis.backup.daily:2026-01-05",
                 "jarvis.local.heartbeat:300:7",
                 "jarvis.local.heartbeat:33.3:7",
                 "jarvis.intel.weekly_scan:2026-W01",
                 "jarvis.routine.fire:r1:1700000000",
                 "jarvis.upgrade.weekly-check",
                 "jarvis.upgrade.weekly-check:2026-01-05T00:00:00+00:00"):
        assert s.judged_job_identity(good, 500) == good, good
    for bad in ("jarvis.backup.daily::2026-01-05",
                "jarvis.backup.daily:", "jarvis.backup.daily:(x)",
                "jarvis.backup.daily:a;b", "jarvis.backup.daily:a|b",
                "jarvis.backup.daily:a..b",
                "jarvis.backup.daily:sk-" + A):
        assert s.judged_job_identity(bad, 500) is None, bad


def test_job_row_status_identity_consistency():
    row = [1, "(k)", "n", "{}", "RUNNING", None, 0, 3, None,
           None, "2026-12-27T00:00:00", None, None, "(grp)",
           60, 0, "(space)", 0]
    judged = s.job_fields_or_none(row)
    assert judged["status"] == "running"
    assert judged["job_key"] == ""
    assert judged["concurrency_key"] is None
    assert judged["space_id"] is None
    row[4] = "banana_status"
    assert s.job_fields_or_none(row)["status"] == ""
    row[4] = "retry_wait"
    row[1] = "reminder:abc:quiet:2026-12-28T00:00:00"
    row[13] = "reminder:abc"
    row[16] = "space-1"
    judged = s.job_fields_or_none(row)
    assert judged["status"] == "retry_wait"
    assert judged["job_key"] == "reminder:abc:quiet:2026-12-28T00:00:00"
    assert judged["concurrency_key"] == "reminder:abc"
    assert judged["space_id"] == "space-1"


def test_run_at_epoch_slot_year_parity():
    from datetime import datetime

    assert s.run_at_iso_or_none(
        datetime(1970, 1, 1, 9, 15, 33)) == "1970-01-01T09:15:33"
    assert s.run_at_iso_or_none(
        "1970-01-01T09:15:33") == "1970-01-01T09:15:33"
    assert s.run_at_iso_or_none(datetime(1969, 12, 31)) is None
    assert s.run_at_iso_or_none(datetime(2101, 1, 1)) is None
