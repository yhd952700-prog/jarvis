"""avatar-check-h: variant/overlay/wrapped identity, bare email,
labelled PII, synonym/leet sensitive keys, shadow known keys,
garbage-prefix masking. Probe-proven 2026-12-28."""
from src.common.mascot_value import (
    collaborators_or_empty, detail_or_empty, detail_text,
    mascot_event_type_or_none, mascot_id_or_none, meta_seq_or_none,
    payload_or_none, persist_path_or_none, seen_ids_or_empty)

VARIANT = ["alice\u2022bob", "alice\u2044bob", "alice\u29f5bob",
           "alice\u2982bob", "alice\u2e31bob", "alice\u0589bob",
           "alice\u0964bob", "alice\u2237bob", "alice\u2022",
           "alice\u3002", "\u00abalice\u00bb", "a\u0336lice"]


def test_variant_overlay_wrapped_identity_refused():
    for bad in VARIANT:
        assert mascot_id_or_none(bad) is None, bad
        assert mascot_event_type_or_none(bad) is None, bad
    assert collaborators_or_empty(VARIANT + ["alice"]) == ["alice"]
    assert seen_ids_or_empty(VARIANT + ["alice"]) == ["alice"]
    assert persist_path_or_none("alice\u2022bob.db") is None
    assert persist_path_or_none("[alice].db") is None
    assert persist_path_or_none("a\u0336lice.db") is None
    for keep in ("alice.bob", "mary-ann", "caf\u00e9",
                 "llama3:8b", "AT&T"):
        assert mascot_id_or_none(keep) == keep
    assert mascot_event_type_or_none("session.open") == "session.open"
    assert persist_path_or_none("my avatar.db") == "my avatar.db"


def test_bare_email_identity_kept_labelled_refused():
    assert mascot_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert mascot_id_or_none("email: alice@example.com") is None
    assert detail_text("alice@example.com") == ""


def test_labelled_pii_and_variant_synonym_secret_refused():
    for bad in ("voter id: V123456789", "\u53d6\u4ef6\u7801\uff1a123456",
                "magic\u2022link abcdefghijklmnop",
                "invite\u2044code abcdefghijklmnop"):
        assert detail_text(bad) == "", bad
        assert payload_or_none({"note": bad}) is None, bad
    assert detail_text("password manager notes") == \
        "password manager notes"
    assert detail_text("token count 5") == "token count 5"


def test_synonym_leet_sensitive_payload_keys_dropped():
    for key in ("magic_link", "invite_code", "reset_code",
                "p@ssword", "passw0rd", "s3cret", "api-k3y",
                "t0ken"):
        out = payload_or_none({key: "plainvalue", "author": "alice"})
        assert out == {"author": "alice"}, key
    out = payload_or_none({"token_count": 5, "country_code": "HK",
                           "author": "alice"})
    assert out == {"token_count": 5, "country_code": "HK",
                   "author": "alice"}
    assert payload_or_none({"author": "a", "4uthor": "b"}) is None


def test_shadow_known_keys_and_garbage_prefix():
    for key in ("[prompt]", "prompt\u3002", "pr0mpt",
                "\u00abprompt\u00bb", "prompt\u2022"):
        assert detail_or_empty({key: "hello"}) == \
            {"prompt": "hello"}, key
    assert detail_or_empty(
        {"[prompt]": "shadow", "prompt": "real"}) == \
        {"prompt": "real"}
    assert collaborators_or_empty(
        ["alice\u2022bob"] * 10001 + ["alice"]) == ["alice"]
    assert seen_ids_or_empty(
        ["alice\u2022bob"] * 200001 + ["alice"]) == ["alice"]
    assert meta_seq_or_none("\uff11\uff12\uff13") == 123
