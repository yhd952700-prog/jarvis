"""backup-check-k: namespace/leet-reserved id, labelled
bank/pin text, bare email text, bank metadata key,
manifest/path second identity."""
from src.common.backup_value import (
    clean_backup_metadata, judged_backup_id,
    judged_backup_manifest, judged_backup_path,
    judged_json_object, judged_text_or_empty)

H = "a" * 64


def test_namespace_leet_reserved_id_refused():
    for bad in ("human密alice", "role😀alice", "nu11", "n0ne",
                "undef1ned", "gl0bal_legacy"):
        assert judged_backup_id(bad) is None, bad
    for keep in ("alice", "alice@example.com", "café",
                 "mary-ann"):
        assert judged_backup_id(keep) == keep, keep


def test_labelled_text_refused_bare_email_keeps():
    for bad in ("bank_account-123456", "pin code 1234",
                "my pin is 1234", "magic_link-abc123",
                "credit-score-750", "信用分 750", "passw0rd"):
        assert judged_text_or_empty(bad) == "", bad
    for keep in ("alice@example.com", "token count 5",
                 "password manager", "bank account explained",
                 "weekly backup done"):
        assert judged_text_or_empty(keep) == keep, keep


def test_metadata_bank_key_and_labelled_value_dropped():
    out = clean_backup_metadata({
        "bank_account": "123", "author": "alice@example.com",
        "note": "bank_account-123456",
        "note2": "my pin is 1234", "token_count": 5,
        "country_code": "HK"})
    assert "bank_account" not in out
    assert out["author"] == "alice@example.com"
    assert "note" not in out and "note2" not in out
    assert out["token_count"] == 5
    assert out["country_code"] == "HK"


def test_json_labelled_value_refused_bare_email_keeps():
    assert judged_json_object(
        {"note": "bank_account-123456"}) is None
    assert judged_json_object(
        {"author": "alice@example.com"}) == {
            "author": "alice@example.com"}


def test_manifest_path_second_identity_refused():
    for bad in ("human密alice.txt", "nu11.txt",
                "bank_account-123456.txt", "[alice].txt"):
        assert judged_backup_manifest({bad: H}) is None, bad
        assert judged_backup_path(
            "docs/" + bad) is None, bad
    for keep in ("docs/guide.txt", "café.txt",
                 "password-manager.txt", "alice.txt",
                 "null.txt", "mary-ann.txt"):
        assert judged_backup_manifest({keep: H}) == {keep: H}
        assert judged_backup_path(keep) is not None, keep
