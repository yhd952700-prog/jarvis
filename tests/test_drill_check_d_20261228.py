"""drill-check-d guards: residual drill shapes fail closed."""
from src.common.restore_value import (
    clean_drill_record, judged_drill_evidence_ok, judged_drill_history)
from src.common.simulation_value import (
    chaos_evidence_or_none, chaos_passed_evidence_or_none)

AT = "2026-12-27T00:00:00Z"
BASE = {"ok": True, "backup_id": "b1", "restored_files": 2,
        "restored_bytes": 10}
SPLIT = [f"s,k-{'a' * 24}", f"s(k-{'a' * 24}", f"s#k-{'a' * 24}",
         f"&#115;k-{'a' * 24}", f"%73k-{'a' * 24}",
         f"s;k-{'a' * 24}"]


def test_encoded_split_secret_never_rides_record_or_evidence():
    for secret in SPLIT:
        row = clean_drill_record({**BASE, "message": secret}, at=AT)
        assert row["message"] == "", secret
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True, "detail": secret}}}) is False
        hist = judged_drill_history(
            [{**BASE, "at": AT, "message": secret}])
        assert hist and hist[0]["message"] == "", secret
    for prose in ("100% coverage", "fish & chips"):
        row = clean_drill_record({**BASE, "message": prose}, at=AT)
        assert row["message"] == prose


def test_record_shadow_keys_and_disk_mismatch_not_ok():
    assert clean_drill_record(BASE, at=AT)["ok"] is True
    assert clean_drill_record(
        {**BASE, "disk_files": 2, "disk_bytes": 10}, at=AT)["ok"] is True
    for bad in ({"ｏｋ": False}, {"ｂａｃｋｕｐ＿ｉｄ": "evil"},
                {"token": "sk-" + "a" * 24},
                {"disk_files": 0}, {"disk_files": 3},
                {"disk_bytes": 999}, {"disk_files": "2"},
                {"disk_bytes": None, "disk_files": 2}):
        assert clean_drill_record(
            {**BASE, **bad}, at=AT)["ok"] is False, bad


def test_backup_id_edge_encoded_second_identity():
    for bad in ("(b1)", ".b1", "b1,", "&#98;1", "conin$",
                "b1;rm", "b..1", "-b1", "b1?x=1", "b1#frag"):
        row = clean_drill_record({**BASE, "backup_id": bad}, at=AT)
        assert row["ok"] is False and row["backup_id"] is None, bad
    for good in ("b1", "backup-2026-12-27", "20261227_120000"):
        row = clean_drill_record({**BASE, "backup_id": good}, at=AT)
        assert row["ok"] is True and row["backup_id"] == good


def test_evidence_top_level_consistency_and_check_identity():
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "at": AT}) is True
    for bad in ({"ok": False}, {"status": "failed"},
                {"verdict": "error"}, {"result": "degraded"},
                {"started_at": "2026-12-27T02:00:00Z",
                 "finished_at": "2026-12-27T01:00:00Z"}):
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True}}, **bad}) is False, bad
    for name in (".a", "(a)", "%61", "&#97;", "a;rm", "a..b"):
        assert judged_drill_evidence_ok(
            {"checks": {name: {"ok": True}}}) is False, name
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}, "b-2": {"ok": True}},
         "started_at": "2026-12-27T01:00:00Z",
         "finished_at": "2026-12-27T02:00:00Z"}) is True


def test_chaos_evidence_key_identity():
    assert chaos_evidence_or_none({"recovered": True}) == {
        "recovered": True}
    for key in (".a", "(a)", "%61", "&#97;", "a;rm", "a..b",
                "%65rror"):
        assert chaos_evidence_or_none({key: 1}) is None, key
    assert chaos_passed_evidence_or_none(
        {"%65rror": "x", "recovered": True}) is None
