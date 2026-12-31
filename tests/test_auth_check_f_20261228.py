"""auth-check-f 2026-12-28: reserved placeholder identities,
case-shadow duplicates, sensitive-key variants (fake values)."""
from src.common.auth_value import (
    api_key_hash_or_none, api_key_id_or_none, api_key_metadata_or_none,
    auth_claims_or_none, auth_event_type_or_none, auth_issuer_or_none,
    auth_scopes_or_none, judged_payload_or_none)


def test_reserved_placeholder_identities_refused():
    for bad in ("null", "None", "undefined", "n/a", "global_legacy",
                "role:admin", "principal:alice", "__unassigned__",
                "ｎｕｌｌ"):
        assert auth_scopes_or_none([bad]) is None, bad
        assert auth_issuer_or_none(bad) is None, bad
        assert api_key_hash_or_none(bad) is None, bad
        assert api_key_id_or_none(bad) is None, bad
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "jti": "null"}) is None
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "aud": "global_legacy"}
    ) is None
    assert auth_event_type_or_none("null") is None
    # Legitimate identities stay.
    assert auth_scopes_or_none(["admin", "read:docs"]) == [
        "admin", "read:docs"]
    assert auth_issuer_or_none("jarvis") == "jarvis"
    assert auth_event_type_or_none("login") == "login"
    assert auth_scopes_or_none(["*"]) == ["*"]
    assert auth_claims_or_none(
        {"sub ": "evil", "SUB": "evil", "ok": 1}) == {"ok": 1}


def test_case_shadow_duplicates_one_identity():
    assert auth_scopes_or_none(["admin", "Admin", "ADMIN"]) == ["admin"]
    payload = judged_payload_or_none(
        {"sub": "alice", "type": "access",
         "aud": ["api", "API", "Ａｐｉ"],
         "scopes": ["read", "Read"]})
    assert payload["aud"] == ["api"]
    assert payload["scopes"] == ["read"]


def test_sensitive_key_variants_dropped():
    meta = api_key_metadata_or_none({
        "cookies": "v1", "sessions": "v2", "authkey": "v3",
        "sessionkey": "v4", "totp": "v5", "mfa": "v6", "2fa": "v7",
        "passw0rd": "v8", "otpcode": "v9", "author": "ok"})
    assert meta == {"author": "ok"}
    claims = auth_claims_or_none(
        {"cookies": "v1", "totp": "v2", "authkey": "v3", "ok": 1})
    assert claims == {"ok": 1}
