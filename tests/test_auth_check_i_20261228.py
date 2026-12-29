"""Auth check i: variant/wrapped identities, shadow reserved keys,
invisible-only text, leet sensitive keys (2026-12-28)."""
from src.common.auth_value import (
    api_key_hash_or_none, api_key_metadata_or_none, api_key_scopes_or_none,
    auth_claims_or_none, auth_issuer_or_none, auth_metadata_or_none,
    auth_scopes_or_none, auth_text_or_none, judged_payload_or_none)


def test_variant_slash_colon_backslash_identity_rejected():
    for bad in ("alice\u2044bob", "agent\u2236alice", "role\u02f8admin",
                "read\ua789docs", "alice\\bob", "\u249clice"):
        assert auth_issuer_or_none(bad) is None, bad
        assert api_key_hash_or_none(bad) is None, bad
    assert auth_scopes_or_none(["read\u2044docs"]) is None
    assert auth_scopes_or_none(["read\u2236docs"]) is None
    assert auth_metadata_or_none({"a/b": "x", "a\u2044b": "y"}) is None
    assert api_key_scopes_or_none(["read"], ["read", "alice\u2044bob"]) is None
    # Legitimate spellings stay.
    assert auth_issuer_or_none("https://issuer.example.com") == \
        "https://issuer.example.com"
    assert auth_scopes_or_none(["read:docs"]) == ["read:docs"]
    assert auth_issuer_or_none("caf\u00e9") == "caf\u00e9"
    assert auth_issuer_or_none("AT&T") == "AT&T"


def test_wrapped_reserved_identity_rejected():
    for bad in ("\u00abnull\u00bb", "[null]", "(none)", "{undefined}"):
        assert auth_issuer_or_none(bad) is None, bad
    assert auth_issuer_or_none("alice") == "alice"


def test_wrapped_reserved_claim_keys_not_extras():
    assert auth_claims_or_none({"[sub]": "evil", "ok": 1}) == {"ok": 1}
    assert auth_claims_or_none({"\u00absub\u00bb": "evil", "ok": 1}) == \
        {"ok": 1}
    payload = judged_payload_or_none(
        {"sub": "alice", "type": "access", "[sub]": "evil"})
    assert payload is None or "[sub]" not in payload


def test_invisible_only_text_and_metadata_rejected():
    for bad in ("\ufe0f" * 5, "\u200d" * 5, "\u0301" * 5):
        assert auth_text_or_none(bad, 100) is None, repr(bad)
        assert auth_metadata_or_none({"note": bad}) is None, repr(bad)
        assert api_key_metadata_or_none({"note": bad}) is None, repr(bad)
    assert auth_text_or_none("\U0001f600", 100) == "\U0001f600"
    assert auth_text_or_none("cafe\u0301", 100) is not None
    assert auth_metadata_or_none({"note": ""}) == {"note": ""}


def test_leet_sensitive_keys_dropped():
    for key in ("p@ssword", "p4ssword", "s3cret", "t0ken", "api-k3y",
                "b3arer", "sessi0n", "c00kie", "credentia1"):
        assert auth_metadata_or_none({key: "x", "ok": 1}) == {"ok": 1}, key
    assert auth_metadata_or_none({"author": "x"}) == {"author": "x"}
    assert auth_metadata_or_none({"sha256": "x"}) == {"sha256": "x"}
