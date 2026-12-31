"""restore-check-f: shadow/invisible/consistency residual shapes."""
from pathlib import Path

from src.common.restore_value import (
    clean_archive_data, clean_drill_record, clean_trash_record,
    judged_collection, judged_drill_evidence_ok, judged_drill_history,
    judged_restore_id, judged_rollback_shapes, judged_sources,
)

TOK = "A" * 24


def test_shadow_identity_one_spelling():
    assert judged_sources(["Alice", "Ａｌｉｃｅ"]) == ["Alice"]
    assert judged_sources(["alice  smith", "alice\u00a0smith"]) == [
        "alice smith"]
    assert judged_restore_id("аdmin") is None  # Cyrillic а + Latin
    assert judged_restore_id("alice\u2800") is None
    assert judged_restore_id("alice\u3164") is None
    assert judged_restore_id("\u2800") is None
    assert judged_sources(["café", "★", "中文源", "Москва"]) == [
        "café", "★", "中文源", "Москва"]
    assert judged_sources([" " * 2000 + "alice"]) == ["alice"]
    assert judged_collection("ａｕｔｏ") == "auto"
    assert judged_collection("auto\u2800") is None


def test_reserved_and_substance():
    assert judged_restore_id("!!!") is None
    assert judged_sources(["!!!"]) is None
    assert judged_restore_id("role:admin") is None
    assert judged_restore_id("ｒｏｌｅ：admin") is None
    assert judged_sources(["__unassigned__"]) is None
    assert clean_trash_record(
        {"space_id": "global_legacy", "deleted_at": 1})["space_id"] == ""
    assert clean_archive_data({"data": {
        "s": {"exists": True, "type": "file", "content": "x",
              "encoding": "!!!"}}}) is None
    assert clean_archive_data({"data": {
        "s": {"exists": True, "type": "file", "content": "x",
              "encoding": "ｕｔｆ-８"}}}) is None
    assert clean_archive_data({"data": {
        "s": {"exists": True, "type": "file", "content": "x",
              "machine_bound": {"env": ["ＨＯＭＥ"]}}}}) is None


def test_split_secret_never_rides():
    assert judged_sources([f"sk-|{TOK}"]) is None
    assert judged_sources([f"s.k.-{TOK}"]) is None
    assert judged_sources([f"sk_-{TOK}"]) is None
    assert clean_trash_record(
        {"path": f"/tmp/sk-|{TOK}"})["path"] == ""
    rec = clean_drill_record(
        {"ok": True, "backup_id": "b", "restored_files": 1,
         "restored_bytes": 1, "message": f"sk-|{TOK}"},
        at="2026-01-01T00:00:00")
    assert rec["message"] == ""
    assert judged_sources(["docs/guide"]) == ["docs/guide"]


def test_trash_epoch_consistency():
    assert clean_trash_record({"deleted_at": 10**400})["deleted_at"] is None
    assert repr(clean_trash_record(
        {"deleted_at": -0.0})["deleted_at"]) == "0.0"


def test_evidence_shadow_keys_and_dag_budget():
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "ａｔ": "banana"})
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "x": 1, "ｘ": 2}}})
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ｏｋ": True, "ok": True}}})
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "ratio": -0.0}}})
    lvl = ["hello"] * 100
    for _ in range(2):
        lvl = [lvl] * 100
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "extra": lvl}}})
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "extra": ["hello"] * 10}}})


def test_archive_shadow_and_history_prefix():
    assert clean_archive_data({"data": {
        "Alice": {"exists": False},
        "Ａｌｉｃｅ": {"exists": False}}}) is None
    assert clean_archive_data({"data": {
        "s": {"exists": True, "type": "file", "content": "x",
              "ｃｏｎｔｅｎｔ": "evil"}}}) is None
    real = {"at": "2026-01-01T00:00:00", "ok": True, "backup_id": "b1",
            "restored_files": 3, "restored_bytes": 10}
    hist = judged_drill_history([real] + [{"junk": 1}] * 1000)
    assert len(hist) == 1 and hist[0]["backup_id"] == "b1"
    files, _dirs, _keys = judged_rollback_shapes(
        [123] * 200000 + [Path("/tmp/x")], [], set())
    assert files == [Path("/tmp/x")]
