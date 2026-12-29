"""scheduler-check-g guards: entity/injection identity, payload
synonym/encoded keys, garbage-prefix hiding, unsafe ints."""
from src.common import scheduler_value as sv


def test_entity_injection_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                "alice,bob", "caf&eacute;"):
        assert sv.judged_job_identity(bad, 200) is None, bad
        assert sv.label_or_empty(bad) == "", bad
    for bad in ("alice;bob", "alice|bob", "alice?bob", "alice#bob"):
        assert sv.label_or_empty(bad) == "", bad
    assert sv.judged_job_identity("AT&T", 200) == "AT&T"
    assert sv.judged_job_identity("café", 200) == "café"
    assert sv.judged_job_identity("jarvis.backup.daily", 200)
    assert sv.canonical_job_status("pend&#105;ng") == "pending"


def test_payload_synonym_encoded_unsafe():
    out = sv.judged_payload_dict({
        "jwt": "x", "database_url": "z", "one_time_code": "d",
        "dsn": "y", "access_key": "a", "country_code": "HK",
        "token_count": 3, "a": 1, "&#97;": 2, "%62": 3, "b": 4,
        "n": 9007199254740993})
    # schedule-check-l: token_count keep face restored
    assert out == {"country_code": "HK", "token_count": 3,
                   "a": 1, "b": 4}, out
    assert "9007199254740993" not in sv.judged_result_text(
        {"n": 9007199254740993})
    assert sv.payload_space_ok({"space&#95;id": "other"}, "mine") is False
    assert sv.payload_space_ok({"%73pace_id": "other"}, "mine") is False
    assert sv.payload_space_ok({"space_id": "mine"}, "mine") is True


def test_garbage_prefix_not_hide_true():
    bad = ["bad;%d" % i for i in range(2000)]
    assert sv.name_list(bad + ["alice"]) == ["alice"]
    assert sv.expired_run_ids(bad + ["alice"]) == ["alice"]
    stats = sv.stats_dict({**{"bad;%d" % i: 1 for i in range(200)},
                           "pending": 5})
    assert stats == {"pending": 5}, stats
    rows = sv.trigger_rows(
        [{"trigger_key": "bad;%d" % i} for i in range(2000)]
        + [{"trigger_key": "alice"}])
    assert [r["trigger_key"] for r in rows] == ["alice"]
    claimed = sv.claimed_job_rows(
        [{"id": "bad;%d" % i} for i in range(200)] + [{"id": 7}], 10)
    assert [r["id"] for r in claimed] == [7]
    payload = {**{"bad;%d" % i: 1 for i in range(10001)},
               "space": "alice"}
    assert sv.filter_matches({"filters": {"space": "alice"}}, payload)
    assert sv.filter_matches(
        {"filters": {"sp&#97;ce": "alice"}}, {"space": "alice"})
    assert sv.filter_matches(
        {"filters": {"space": "alice"}}, {"sp&#97;ce": "alice"})


def test_cron_filler_description_refused():
    assert sv.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": "ㅤ"}) is None
    assert sv.judged_cron_outcome(
        {"cron": "0 9 * * *", "description": "daily"}) is not None
