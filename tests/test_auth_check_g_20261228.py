"""auth-check-g 2026-12-28: namespace/alias identities, enclosing/
PUA shadow text, separator-split secrets, sensitive synonyms."""
from src.common.auth_value import (
    api_key_hash_or_none, api_key_id_or_none, api_key_metadata_or_none,
    auth_claims_or_none, auth_event_type_or_none, auth_issuer_or_none,
    auth_password_or_none, auth_scopes_or_none, auth_text_or_none,
    judged_payload_or_none)


def test_namespace_and_windows_alias_identities_refused():
    for bad in ("agent:alice", "bot:alice", "space:ops", "human:alice",
                "human/alice", "owner:alice", "system:root",
                "company:acme", "admin:alice", "user:alice",
                "ａｇｅｎｔ:alice", "CON", "con.txt", "nul", "COM1",
                "lpt9.log", "alice."):
        assert auth_scopes_or_none([bad]) is None, bad
        assert auth_issuer_or_none(bad) is None, bad
        assert api_key_hash_or_none(bad) is None, bad
        assert api_key_id_or_none(bad) is None, bad
        assert auth_event_type_or_none(bad) is None, bad
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "jti": "agent:alice"}) is None
    assert judged_payload_or_none(
        {"sub": "alice", "type": "access", "aud": "CON"}) is None
    # Legitimate identities stay.
    assert auth_scopes_or_none(["read:docs", "llama3:8b", "console"]) == [
        "read:docs", "llama3:8b", "console"]
    assert auth_issuer_or_none("https://issuer.example") == \
        "https://issuer.example"
    assert auth_issuer_or_none("café") == "café"
    assert api_key_id_or_none("key-2026-01") == "key-2026-01"


def test_enclosing_pua_unassigned_shadow_refused():
    for bad in ("alice\u20d0", "alice\ue000", "alice\u0378",
                "alice\ufe20"):
        assert auth_issuer_or_none(bad) is None, repr(bad)
        assert auth_text_or_none(bad, 128) is None, repr(bad)
        assert api_key_metadata_or_none({"name": bad}) is None
        assert api_key_metadata_or_none({bad: 1}) is None
    assert auth_password_or_none("pass\ue000word123") is None
    assert auth_text_or_none("café 中文", 128) == "café 中文"
    assert api_key_metadata_or_none({"name": "café"}) == {"name": "café"}


def test_separator_split_secret_refused():
    for bad in ("s.k-" + "A" * 20, "sk/-" + "A" * 20,
                "ghp/." + "A" * 20, "sk_-" + "A" * 20):
        assert api_key_metadata_or_none({"note": bad}) is None, bad
        assert auth_claims_or_none({"note": bad}) is None, bad
        assert auth_text_or_none(bad, 256) is None, bad
    assert auth_text_or_none("docs/guide: intro", 256) == \
        "docs/guide: intro"
    assert api_key_metadata_or_none({"note": "gpt-4.1"}) == \
        {"note": "gpt-4.1"}


def test_sensitive_synonym_keys_dropped():
    meta = api_key_metadata_or_none({
        "pwd": "v1", "cvv": "v2", "authorization": "v3",
        "signature": "v4", "signing_key": "v5", "encryption_key": "v6",
        "master_key": "v7", "recovery_code": "v8", "backup_code": "v9",
        "csrf": "v10", "author": "ok", "monkey": "ok2"})
    assert meta == {"author": "ok", "monkey": "ok2"}
    claims = auth_claims_or_none(
        {"pwd": "v1", "authorization": "v2", "ok": 1})
    assert claims == {"ok": 1}
