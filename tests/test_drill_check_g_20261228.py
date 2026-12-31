"""drill-check-g guards: residual drill shapes fail closed."""
from src.common.restore_value import (
    clean_drill_record, judged_drill_evidence_ok,
    judged_drill_history)
from src.common.simulation_value import chaos_evidence_or_none

AT = "2026-12-27T00:00:00Z"
BASE = {"ok": True, "backup_id": "b1", "restored_files": 2,
        "restored_bytes": 10}
NS_KEYS = ("account:author", "person:author", "worker:author",
           "4ccount:author", "human\u5bc6author",
           "worker\U0001f600author", "nu11", "n0ne",
           "undef1ned", "gl0bal_legacy", "[author]")


def test_namespace_extra_key_never_rides_record():
    assert clean_drill_record(BASE, at=AT)["ok"] is True
    for key in NS_KEYS:
        assert clean_drill_record(
            {**BASE, key: "alice"}, at=AT)["ok"] is False, key
        assert clean_drill_record(
            {**BASE, "meta": {key: "alice"}}, at=AT)["ok"] is False, key
        assert clean_drill_record(
            {**BASE, "meta": [{key: "alice"}]},
            at=AT)["ok"] is False, key
        assert chaos_evidence_or_none({key: "alice"}) is None, key
    for key in ("author", "token_count", "country_code",
                "note", "caf\u00e9", "read:docs"):
        assert clean_drill_record(
            {**BASE, key: "alice"}, at=AT)["ok"] is True, key
    assert chaos_evidence_or_none({"author": "alice"}) == {
        "author": "alice"}


def test_leet_duplicate_extra_key_is_one_key():
    assert clean_drill_record(
        {**BASE, "author": "a"}, at=AT)["ok"] is True
    assert clean_drill_record(
        {**BASE, "author": "a", "4uthor": "b"},
        at=AT)["ok"] is False
    assert clean_drill_record(
        {**BASE, "meta": {"author": "a", "4uthor": "b"}},
        at=AT)["ok"] is False
    assert clean_drill_record(
        {**BASE, "author": "a", "account:author": "b"},
        at=AT)["ok"] is False


def test_history_namespace_row_never_passes():
    clean = {**BASE, "at": AT}
    assert judged_drill_history([clean])[0]["ok"] is True
    dirty = {**clean, "account:author": "alice"}
    rows = judged_drill_history([dirty])
    assert rows and rows[0]["ok"] is False
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}}) is True
