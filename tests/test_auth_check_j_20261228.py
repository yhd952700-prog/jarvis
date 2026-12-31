"""Auth-check-j guards: variant/wrapped/overlay identities, synonym
secret + PII labelled values, shadow keys, shadow token-type /
leet scope spellings (2026-12-28)."""
from src.common.auth_value import (
    api_key_hash_or_none, api_key_metadata_or_none,
    auth_claims_or_none, auth_issuer_or_none, auth_metadata_or_none,
    auth_scopes_or_none, auth_text_or_none, judged_payload_or_none)

VARIANT_IDENTITIES = [
    "alice•bob", "alice⦂bob", "alice⸱bob", "alice։bob",
    "alice।bob", "alice∷bob", "alice⧵bob", "alice•", "•alice",
    "[alice]", "«alice»", "(alice)", "a̶lice",
]
SYNONYM_SECRETS = [
    "magic_link abcdef123456", "invite_code abcdef123456",
    "reset_code abcdef123456", "verification_code 123456",
    "magic-link abcdef123456", "magic link abcdef123456",
]
PII_VALUES = [
    "身份证号：110101199001011234", "手机号：13800138000",
    "voter id: ABC123456",
]


def test_variant_wrapped_overlay_identities_refused():
    for bad in VARIANT_IDENTITIES:
        assert auth_issuer_or_none(bad) is None, bad
        assert auth_scopes_or_none([bad]) is None, bad
        assert api_key_hash_or_none(bad) is None, bad
        assert judged_payload_or_none(
            {"sub": "alice", "type": "access", "aud": bad}) is None, bad
        assert judged_payload_or_none(
            {"sub": "alice", "type": "access", "jti": bad}) is None, bad
    for good in ("alice.bob", "mary-ann", "read:docs",
                 "https://issuer.example", "café", "alice smith"):
        assert auth_issuer_or_none(good) == good, good


def test_synonym_secret_values_refused():
    for bad in SYNONYM_SECRETS:
        assert auth_text_or_none(bad, 256) is None, bad
        assert auth_metadata_or_none({"note": bad}) is None, bad
        assert api_key_metadata_or_none({"note": bad}) is None, bad
        assert auth_claims_or_none({"note": bad}) is None, bad
        assert judged_payload_or_none(
            {"sub": "alice", "type": "access", "note": bad}) is None, bad
    for good in ("password manager", "token count is 3"):
        assert auth_text_or_none(good, 256) == good, good
        assert auth_metadata_or_none({"note": good}) == {"note": good}


def test_pii_labelled_values_refused():
    for bad in PII_VALUES:
        assert auth_text_or_none(bad, 256) is None, bad
        assert auth_metadata_or_none({"note": bad}) is None, bad
        assert api_key_metadata_or_none({"note": bad}) is None, bad
        assert auth_claims_or_none({"note": bad}) is None, bad
    assert auth_metadata_or_none({"note": "alice smith"}) == {
        "note": "alice smith"}


def test_shadow_keys_refused():
    for bad in ("name•", "name。", "[name]", "«name»", "a̶lice"):
        assert auth_metadata_or_none(
            {bad: "x", "name": "alice"}) is None, bad
        assert api_key_metadata_or_none(
            {bad: "x", "name": "alice"}) is None, bad
        assert auth_claims_or_none({bad: "x"}) is None, bad
    assert auth_metadata_or_none({"author": "x"}) == {"author": "x"}
    assert api_key_metadata_or_none({"sha256": "x"}) == {"sha256": "x"}


def test_shadow_token_type_and_leet_scope():
    for spelling in ("[access]", "«access»", "access。", "acc355",
                     "4ccess"):
        payload = judged_payload_or_none(
            {"sub": "alice", "type": spelling})
        assert payload is not None and payload["type"] == "access", \
            spelling
    assert judged_payload_or_none(
        {"sub": "alice", "type": "garbage"}) is None
    assert auth_scopes_or_none(["admin", "4dmin"]) == ["admin"]
    assert auth_scopes_or_none(["read:docs", "write:docs"]) == [
        "read:docs", "write:docs"]
