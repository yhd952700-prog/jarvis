"""auth-check-h 2026-12-28: entity/injection/unicode/QP/filler
identities, encoded shadow keys, QP/entity secrets, sensitive
synonym keys, encoded token type, filler credentials."""
from src.common.auth_value import (
    api_key_hash_or_none, api_key_metadata_or_none, auth_claims_or_none,
    auth_issuer_or_none, auth_metadata_or_none, auth_password_or_none,
    auth_scopes_or_none, auth_secret_or_none, auth_text_or_none,
    judged_payload_or_none)

F = "\u3164"


def test_entity_injection_unicode_identities_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob", "alice#bob",
                "alice\u3002bob", "alice\u2010bob", "alice=20bob",
                "%61lice", "alice%20bob", "\\u0061lice",
                "alice\u00b7bob", "\u1d00lice"):
        assert auth_issuer_or_none(bad) is None, bad
        assert auth_scopes_or_none([bad]) is None, bad
        assert api_key_hash_or_none(bad) is None, bad
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "aud": "alice&ampbob"}) is None
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "jti": "alice;bob"}) is None
    assert auth_scopes_or_none(["admin", "&#97;dmin"]) is None
    assert auth_issuer_or_none("https://issuer.example") == \
        "https://issuer.example"
    assert auth_issuer_or_none("AT&T") == "AT&T"
    assert auth_scopes_or_none(["read:docs", "alice.bob"]) == [
        "read:docs", "alice.bob"]


def test_filler_shadow_and_credentials_refused():
    for bad in ("alice" + F + "bob", F * 3, "hello" + F + "world"):
        assert auth_issuer_or_none(bad) is None, repr(bad)
        assert auth_text_or_none(bad, 128) is None, repr(bad)
        assert api_key_metadata_or_none({"note": bad}) is None
        assert auth_metadata_or_none({"note": bad}) is None
    assert auth_password_or_none(F * 8) is None
    assert auth_secret_or_none(F * 8) is None
    assert auth_text_or_none("fish & chips 100% coverage", 128) == \
        "fish & chips 100% coverage"


def test_encoded_shadow_keys_dropped_or_refused():
    assert auth_claims_or_none(
        {"s&#117;b": "mallory", "ok": 1}) == {"ok": 1}
    assert auth_claims_or_none(
        {"pass&#119;ord": "x", "ok": 1}) == {"ok": 1}
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access",
         "s&#117;b": "mallory"}) is None
    for key in ("pass&#119;ord", "pass%77ord", "=70assword"):
        assert auth_metadata_or_none({key: "v", "ok": 1}) == {"ok": 1}, key
        assert api_key_metadata_or_none({key: "v", "ok": 1}) == \
            {"ok": 1}, key


def test_sensitive_synonym_keys_dropped():
    for key in ("database_url", "connection_string", "client_assertion"):
        assert auth_metadata_or_none({key: "v", "ok": 1}) == {"ok": 1}, key
        assert api_key_metadata_or_none({key: "v", "ok": 1}) == \
            {"ok": 1}, key
    assert api_key_metadata_or_none({"country_code": "HK"}) == {"country_code": "HK"}
    assert api_key_metadata_or_none({"author": "ok"}) == {"author": "ok"}


def test_encoded_secret_values_refused():
    for bad in ("=73k-" + "A" * 20, "sk&#45;" + "A" * 20,
                "sk%2d" + "A" * 20, "s" + F + "k-" + "A" * 20):
        assert auth_metadata_or_none({"note": bad}) is None, bad
        assert api_key_metadata_or_none({"note": bad}) is None, bad
        assert auth_text_or_none(bad, 256) is None, bad
        assert auth_claims_or_none({"note": bad}) is None, bad
    assert auth_text_or_none("a=20b", 128) == "a=20b"


def test_encoded_token_type_reads_true_word():
    out = judged_payload_or_none({"sub": "alice", "type": "&#97;ccess"})
    assert out is not None and out["type"] == "access"
    out = judged_payload_or_none({"sub": "alice", "type": "%72efresh"})
    assert out is not None and out["type"] == "refresh"
    assert judged_payload_or_none(
        {"sub": "alice", "type": "&#97;dmin"}) is None
