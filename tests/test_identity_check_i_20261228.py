"""identity-check-i: entity/injection/unicode/QP second identity,
encoded scope phantom, shadow keys, garbage-prefix hiding."""
from src.common.identity_value import (
    account_row_text_or_default, display_name_or_none,
    identity_rows_or_empty, identity_text_or_empty,
    metadata_or_none, permission_or_none, permissions_or_empty,
    plain_identity_mapping, principals_or_empty, scope_name_or_none,
    issuer_or_none, fingerprint_or_none)


def test_entity_injection_unicode_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob", "alice#bob",
                "alice。bob", "alice‐bob", "alice–bob",
                "alice=20bob", "%61lice", "alice\u17b4bob",
                "ᴀlice", "🇦lice", "Ꭺlice", "ꓮlice"):
        assert identity_text_or_empty(bad) == "", bad
        assert account_row_text_or_default(bad, "def") == "def", bad
    assert principals_or_empty(["alice&ampbob", "alice"]) == ["alice"]
    # Ordinary spellings keep.
    assert identity_text_or_empty("AT&T") == "AT&T"
    assert identity_text_or_empty("café") == "café"
    assert identity_text_or_empty("alice.bob") == "alice.bob"
    assert identity_text_or_empty("alice-bob") == "alice-bob"
    assert identity_text_or_empty("alice@example.com") == \
        "alice@example.com"
    assert identity_text_or_empty("100% coverage") == "100% coverage"


def test_qp_secret_and_filler_display_metadata_refused():
    assert display_name_or_none("=73k-1234567890abcdef") is None
    assert display_name_or_none("alice&ampbob") is None
    assert display_name_or_none("Doe, Jane") == "Doe, Jane"
    assert metadata_or_none(
        {"note": "=73k-1234567890abcdef"}) is None
    assert metadata_or_none({"note": "alice\u17b4bob"}) is None
    assert metadata_or_none({"note": "a=20b"}) == {"note": "a=20b"}
    assert fingerprint_or_none("abcd\u17b4" + "e" * 40) is None


def test_permission_encoded_second_spelling_refused():
    for bad in ("read&#58;all", "read。all", "read%3aall",
                "read=3aall", "read;all", "read‐all"):
        assert permission_or_none(bad) is None, bad
    assert permission_or_none("read:all") == "read:all"
    assert permission_or_none("role:admin") == "role:admin"
    assert permission_or_none("*") == "*"


def test_scope_encoded_reads_true_word():
    assert scope_name_or_none("L&#49;") == "L1"
    assert scope_name_or_none("%4c1") == "L1"
    assert scope_name_or_none("=4c1") == "L1"
    assert scope_name_or_none("L1") == "L1"
    assert scope_name_or_none("L9") is None
    assert scope_name_or_none("L&#57;") is None


def test_shadow_encoded_keys_refused():
    assert metadata_or_none({"name": "a", "n&#97;me": "b"}) is None
    assert metadata_or_none({"Name": "a", "name": "b"}) is None
    assert metadata_or_none({"n&#97;me": "b"}) is None
    assert metadata_or_none({"a": {"name": "x",
                                   "n&#97;me": "y"}}) is None
    assert metadata_or_none({"na\u17b4me": "x"}) is None
    assert plain_identity_mapping(
        {"name": "a", "n&#97;me": "b"}) is None
    assert plain_identity_mapping({"Name": "a", "name": "b"}) is None
    assert plain_identity_mapping({"na\u17b4me": "a"}) is None
    assert metadata_or_none({"name": "a"}) == {"name": "a"}
    assert plain_identity_mapping({"name": "a"}) == {"name": "a"}


def test_garbage_prefix_does_not_hide_true_rows():
    assert principals_or_empty([""] * 10001 + ["alice"]) == ["alice"]
    assert principals_or_empty(["alice"] * 10001 + ["bob"]) == \
        ["alice", "bob"]
    assert permissions_or_empty(["!!!"] * 300 + ["read:all"]) == \
        {"read:all"}
    assert permissions_or_empty(["read:all"] * 300
                                + ["write:all"]) == \
        {"read:all", "write:all"}
    rows = identity_rows_or_empty([None] * 10001 + [{"id": "alice"}])
    assert {"id": "alice"} in rows
    assert issuer_or_none(
        "https://example.com/=73k-1234567890abcdef") is None
    assert issuer_or_none("https://example.com") == \
        "https://example.com"
