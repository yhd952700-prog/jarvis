"""restore-check-m: space-token namespace/leet second
identities riding sources/trash/archive/extra keys, space
and fullwidth-separator path segments, glued labelled
spaced text riding display."""
from src.common.restore_value import (
    clean_archive_data, clean_drill_record, clean_trash_record,
    judged_drill_evidence_ok, judged_entry_path, judged_row_text,
    judged_sources)


def test_space_namespace_identity_refused():
    for bad in ("lead human密alice", "team nu11",
                "teacher account:alice"):
        assert judged_sources([bad]) is None, bad
        assert clean_archive_data(
            {"data": {bad: {"exists": False}}}) is None, bad
    trash = clean_trash_record({
        "account": "lead human密alice",
        "deleted_by": "team nu11",
        "kind": "teacher account:alice"})
    assert trash["account"] == trash["deleted_by"] == ""
    assert trash["kind"] == ""
    for good in ("Alice Smith", "café ★", "read:docs guide",
                 "alice@example.com", "mary-ann",
                 "100% coverage"):
        assert judged_sources([good]) == [good], good


def test_space_namespace_extra_key_refused():
    base = {"ok": True, "backup_id": "bk1",
            "restored_files": 1, "restored_bytes": 2}
    for bad in ("lead human密author", "team nu11"):
        record = clean_drill_record(
            {**base, bad: "x"}, at="2026-12-28T00:00:00")
        assert record["ok"] is False, bad
        assert not judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True, bad: "x"}}}), bad
        assert clean_archive_data({"data": {"src": {
            "exists": True, "type": "file", "content": "hi",
            "size_bytes": 2,
            "note": {bad: "x", "author": "y"}}}}) is None, bad


def test_space_fullwidth_path_segment_refused():
    for bad in ("docs/lead human密alice.txt",
                "docs/team nu11.txt",
                "docs/alice：bob.txt", "docs/alice－bob.txt",
                "docs/alice＿bob.txt", "docs/alice．bob.txt"):
        assert judged_entry_path(bad) is None, bad
    for good in ("docs/alice.txt", "docs/café.txt",
                 "docs/password-manager.txt",
                 "docs/report,final.txt",
                 "docs/Alice Smith.txt", "/tmp/x.txt",
                 "C:/dir/a.txt"):
        assert judged_entry_path(good) == good, good
    for bad in ("docs//guide.txt", "//tmp/x.txt"):
        assert judged_entry_path(bad) is None, bad


def test_glued_labelled_spaced_text_refused():
    for bad in ("credit score750", "magic linkabc123",
                "pin code1234", "bank account123456"):
        assert judged_row_text({"m": bad}, "m") == "", bad
    base = {"ok": True, "backup_id": "bk1",
            "restored_files": 1, "restored_bytes": 2}
    record = clean_drill_record(
        {**base, "message": "credit score750"},
        at="2026-12-28T00:00:00")
    assert record["message"] == ""
    for good in ("token count 5", "bank account explained",
                 "credit score explained",
                 "password manager", "pin count is 3",
                 "alice@example.com"):
        assert judged_row_text({"m": good}, "m") == good, good
