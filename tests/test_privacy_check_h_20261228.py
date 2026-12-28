from src.common.privacy_value import (has_plaintext_key_field,
    judged_key_id, judged_record, judged_space_id)


def test_namespace_alias_enclosing_identity_refused():
    for bad in ("agent:alice", "space:alice", "human/alice",
                "CON", "con.txt", "alice.", "alice:ads", "a/b",
                "../alice", "alice\u20d0"):
        assert judged_space_id(bad) is None, bad
        assert judged_key_id(bad) is None, bad
    assert judged_space_id("café") == "café"
    assert judged_space_id("中文空间") == "中文空间"
    assert judged_space_id("alice bob") == "alice bob"
    assert judged_key_id("key-2026-01") == "key-2026-01"


def test_plaintext_field_variants_refused():
    for field in ("token2value", "api_key_value2", "secret_value2",
                  "bearer_token", "密碼", "密 碼"):
        assert has_plaintext_key_field({field: "x"}), field
    assert not has_plaintext_key_field({"token_count": 3})
    assert not has_plaintext_key_field({"secretary": "amy"})


def test_record_shadow_duplicate_keys_refused():
    assert judged_record({"space_id": "s1", "name": "a",
                          "n\u0430me": "b"}) is None
    assert judged_record({"space_id": "s1", "Name": "a",
                          "name": "b"}) is None
    assert judged_record({"space_id": "s1", "name": "a",
                          "name\u20d0": "b"}) is None
    assert judged_record({"space_id": "s1", "name": "a",
                          "note": "b"}) is not None


def test_record_separator_split_secret_refused():
    for note in ("s.k-" + "A" * 24, "sk/-" + "A" * 24,
                 "sk·-" + "A" * 24):
        assert judged_record({"space_id": "s1",
                              "note": note}) is None, note
    assert judged_record({"space_id": "s1",
                          "note": "docs/guide: intro"}) is not None
