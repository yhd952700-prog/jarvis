"""restore-check-l: synonym/non-ASCII namespace and leet-reserved
second identities, bank/pin/dot-slash/leet labelled text riding
display/extra/path, bare email refused in display, leet shadow
source duplicates, deep/garbage-prefix secret extra."""
from src.common.restore_value import (
    clean_archive_data, clean_drill_record, clean_trash_record,
    judged_drill_evidence_ok, judged_entry_path, judged_restore_id,
    judged_row_text, judged_sources)


def test_synonym_nonascii_leet_reserved_identity_refused():
    for bad in ("account:alice", "person:alice", "worker:alice",
                "4ccount:alice", "human密alice", "role😀alice",
                "account密alice", "nu11", "n0ne", "undef1ned",
                "gl0bal_legacy", "bank_account-123456",
                "magic.link.abc123", "passw0rd"):
        assert judged_restore_id(bad) is None, bad
        assert judged_sources([bad]) is None, bad
    for good in ("alice", "café", "read:docs", "llama3:8b",
                 "alice@example.com", "unknown", "null",
                 "mary-ann", "alice密bob", "token_count"):
        assert judged_restore_id(good) == good, good
    trash = clean_trash_record({
        "account": "account:alice", "deleted_by": "human密alice",
        "kind": "nu11"})
    assert trash["account"] == trash["deleted_by"] == ""
    assert trash["kind"] == ""


def test_labelled_text_display_extra_evidence_refused():
    for bad in ("bank_account-123456", "account_number-123",
                "national_id-123", "ssh_key-abc123",
                "pin code 1234", "my pin is 1234",
                "credit-score-750", "信用分 750",
                "magic.link.abc123", "magic/link/abc123",
                "magic_1ink-abc123", "credit_sc0re-750",
                "bank_acc0unt-123"):
        assert judged_row_text({"m": bad}, "m") == "", bad
        assert clean_archive_data({"data": {"src": {
            "exists": True, "type": "file", "content": "hi",
            "size_bytes": 2, "note": bad}}}) is None, bad
    base = {"ok": True, "backup_id": "bk1",
            "restored_files": 1, "restored_bytes": 2}
    record = clean_drill_record(
        {**base, "message": "bank_account-123456"},
        at="2026-12-28T00:00:00")
    assert record["message"] == ""
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "note": "pin code 1234"}}})
    for good in ("pin count is 3", "bank account explained",
                 "password manager", "token count 5",
                 "alice@example.com"):
        assert judged_row_text({"m": good}, "m") == good, good


def test_path_segment_second_identity_refused():
    for bad in ("docs/human密alice.txt", "docs/nu11.txt",
                "docs/bank_account-123.txt", "docs/[alice].txt",
                "docs/magic.link.abc123.txt",
                "docs/account密alice.txt"):
        assert judged_entry_path(bad) is None, bad
    for good in ("docs/alice.txt", "docs/café.txt",
                 "docs/password-manager.txt", "docs/null.txt",
                 "docs/report,final.txt"):
        assert judged_entry_path(good) == good, good


def test_leet_shadow_sources_one_identity():
    assert judged_sources(["alice", "4lice"]) == ["alice"]
    assert judged_sources(["alice", "bob"]) == ["alice", "bob"]
    assert judged_sources(["mary-ann", "maryann"]) == [
        "mary-ann", "maryann"]
    assert clean_archive_data({"data": {
        "alice": {"exists": False},
        "4lice": {"exists": False}}}) is None


def test_deep_and_garbage_prefix_secret_extra_refused():
    secret = "sk-" + "a" * 30
    deep = secret
    for _ in range(7):
        deep = [deep]
    assert clean_archive_data({"data": {"src": {
        "exists": True, "type": "file", "content": "hi",
        "size_bytes": 2, "note": deep}}}) is None
    assert clean_archive_data({"data": {"src": {
        "exists": True, "type": "file", "content": "hi",
        "size_bytes": 2,
        "note": ["plain"] * 1001 + [secret]}}}) is None
    assert clean_archive_data({"data": {"src": {
        "exists": True, "type": "file", "content": "hi",
        "size_bytes": 2, "note": ["plain"] * 10}}}) is not None
