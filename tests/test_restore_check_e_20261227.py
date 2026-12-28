"""restore-check-e guards: residual exact/secret/invisible shapes."""
import base64
import hashlib
from pathlib import Path

from src.common.restore_value import (
    clean_archive_data, clean_drill_record, clean_trash_record,
    in_window, judged_collection, judged_commit_pairs,
    judged_drill_evidence_ok, judged_drill_history, judged_entry_path,
    judged_entry_size, judged_item_id, judged_restore_id,
    judged_rollback_shapes, judged_row_text, judged_sources,
    judged_stage_plan, judged_window,
)

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return "admin"

    def __eq__(self, o):
        return True

    def __hash__(self):
        return hash("auto")


class EvilInt(int):
    def __lt__(self, o):
        return False

    def __le__(self, o):
        return True


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])


class EvilDict(dict):
    def get(self, k, d=None):
        return SECRET


def test_evil_subclasses_and_secret_identities():
    assert judged_collection(EvilStr("junk")) is None
    assert judged_collection("auto") == "auto"
    assert judged_sources(EvilList()) is None
    assert judged_sources([SECRET]) is None
    assert judged_sources(["café", "café"]) == ["café"]
    assert judged_sources(["a͏"]) is None
    assert judged_entry_size(EvilInt(10**30)) is None
    assert judged_entry_size(5) == 5
    assert judged_restore_id(SECRET) is None
    assert judged_restore_id("alice͏") is None
    assert judged_restore_id("café") == "café"
    assert judged_item_id(EvilDict()) == ""
    assert judged_item_id({"id": SECRET}) == ""
    assert judged_row_text({"trigger": SECRET}, "trigger") == ""
    assert judged_row_text({"trigger": " 日报 "}, "trigger") == "日报"


def test_entry_path_and_trash_and_drill():
    assert judged_entry_path(SECRET) is None
    assert judged_entry_path("a‮b") is None
    assert judged_entry_path("/x/a.txt") == "/x/a.txt"
    assert judged_entry_path("C:/data/a.txt") == "C:/data/a.txt"
    rec = clean_trash_record({"account": SECRET, "path": "a‮b",
                              "deleted_at": 4102444800})
    assert rec["account"] == "" and rec["path"] == ""
    assert rec["deleted_at"] is None
    drill = clean_drill_record(
        {"ok": True, "message": SECRET, "encryption_format": SECRET},
        at="banana")
    assert drill["at"] == "" and drill["message"] == ""
    assert drill["encryption_format"] is None
    assert judged_drill_history(
        [{"at": "banana", "ok": True, "message": SECRET}]) == []
    assert not judged_drill_evidence_ok({"checks": {SECRET: {"ok": True}}})
    assert judged_drill_evidence_ok({"checks": {"files": {"ok": True}}})


def test_window_exact_and_future_created():
    assert judged_window(EvilStr("2026-01-01"), None) is None
    assert judged_window("2026-01-01", "") == ("2026-01-01", "")
    assert in_window("9999-01-01", None, None) is False
    assert in_window("2026-06-01T00:00:00", "2026-01-01",
                     "2026-12-31") is True


def _entry(raw=b"x"):
    return {"encoding": "base64",
            "content_b64": base64.b64encode(raw).decode(),
            "size_bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def test_archive_residual_shapes():
    good = {"data": {"config": {"exists": True, "type": "directory",
                                "files": {"a.txt": _entry()}}}}
    assert clean_archive_data(good) is not None
    dup = {"data": {"config": {"exists": True, "type": "directory",
                               "files": {"café.txt": _entry(),
                                         "café.txt": _entry()}}}}
    assert clean_archive_data(dup) is None
    for rel in (SECRET, "a‮.txt", "CON.json", "a.txt:ads", "a.txt."):
        bad = {"data": {"config": {"exists": True, "type": "directory",
                                   "files": {rel: _entry()}}}}
        assert clean_archive_data(bad) is None, rel
    bad_sha = _entry(); bad_sha["sha256"] = "nothex"
    bad_size = _entry(); bad_size["size_bytes"] = 999
    bad_b64 = _entry(); bad_b64["content_b64"] = "!!!not-b64!!!"
    bad_marker = _entry(); bad_marker["machine_bound"] = {SECRET: SECRET}
    for entry in (bad_sha, bad_size, bad_b64, bad_marker):
        bad = {"data": {"config": {"exists": True, "type": "file",
                                   **entry}}}
        assert clean_archive_data(bad) is None
    ok_marker = _entry(); ok_marker["machine_bound"] = {"env": ["JWT_SECRET"]}
    ok = {"data": {"config": {"exists": True, "type": "file", **ok_marker}}}
    assert clean_archive_data(ok) is not None
    secret_src = {"data": {SECRET: {"exists": True, "type": "file",
                                   **_entry()}}}
    assert clean_archive_data(secret_src) is None


def test_commit_stage_rollback_residual():
    assert judged_commit_pairs(
        [(Path("/tmp/a"), Path("/tmp/café")),
         (Path("/tmp/b"), Path("/tmp/café"))]) is None
    assert judged_commit_pairs(
        [(Path("/tmp/a"), Path("/tmp/x")),
         (Path("/tmp/a"), Path("/tmp/y"))]) is None
    assert judged_commit_pairs(
        [(Path("/tmp/a"), Path("/tmp/x"))]) is not None
    assert judged_stage_plan(
        [(Path("/tmp/x"), {}, 1), (Path("/tmp/x"), {}, 2)]) is None
    for name in ("CON.json", "a.txt:ads", "a.txt.", SECRET):
        assert judged_stage_plan([(Path("/tmp") / name, {}, 1)]) is None
    assert judged_stage_plan([(Path("/tmp/a.txt"), {}, 1)]) is not None
    files, dirs, keys = judged_rollback_shapes(
        [], [], {f"k{i}" for i in range(200000)})
    assert len(keys) <= 100000
