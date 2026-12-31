"""Auth residual guards (auth-check-d): shadow spellings, sensitive
metadata keys, payload time consistency, invisible secrets."""
import time

from src.common import auth_value as a

SECRET = "sk-" + "a" * 40


def test_scopes_issuer_canonical_no_shadow():
    assert a.auth_scopes_or_none(["admin", "admin", "cafe\u0301",
                                  "caf\u00e9"]) == ["admin", "caf\u00e9"]
    assert a.auth_scopes_or_none(["admin\u034f"]) is None
    assert a.auth_scopes_or_none(["admin\ufe0f"]) is None
    assert a.auth_scopes_or_none(["ad\u00a0min"]) is None
    assert a.auth_issuer_or_none("cafe\u0301") == "caf\u00e9"
    assert a.auth_issuer_or_none("jarvis\u034f") is None
    assert a.auth_issuer_or_none("jarvis\ufdd0") is None
    assert a.auth_issuer_or_none("jarvis") == "jarvis"
    assert a.api_key_id_or_none(SECRET) is None
    assert a.api_key_id_or_none("key-1") == "key-1"


def test_metadata_sensitive_keys_and_dup_canonical():
    out = a.auth_metadata_or_none({
        "cookie": "x", "session_id": "x", "bearer": "x", "otp": "1",
        "auth": "x", "author": "alice", "a ": 1, "a": 2,
        "nested": {"cookie": "x", "ok": 1}})
    assert out == {"author": "alice", "a": 1, "nested": {"ok": 1}}
    claims = a.auth_claims_or_none({"sub ": "evil", "SUB": "evil",
                                    "ok": 1})
    assert claims == {"ok": 1}


def test_api_key_metadata_secret_and_shadow():
    assert a.api_key_metadata_or_none({"note": SECRET}) is None
    assert a.api_key_metadata_or_none({"cookie": "x", "ok": 1}) == {"ok": 1}
    assert a.api_key_metadata_or_none({"a ": 1, "a": 2}) == {"a": 1}
    assert a.api_key_metadata_or_none({"a\u034f": 1}) is None
    assert a.api_key_metadata_or_none({"note": "x\ufdd0y"}) is None
    assert a.api_key_metadata_or_none({"note": "family \U0001f468\u200d"
                                       "\U0001f469"}) is not None


def test_payload_time_consistency_and_dedup():
    now = int(time.time())
    base = {"sub": "alice", "type": "access"}
    assert a.judged_payload_or_none(
        {**base, "iat": now, "exp": now - 100}) is None
    assert a.judged_payload_or_none(
        {**base, "iat": now + 10 ** 7, "exp": now + 10 ** 7 + 100}) is None
    assert a.judged_payload_or_none(
        {**base, "nbf": now + 1000, "exp": now + 10}) is None
    out = a.judged_payload_or_none(
        {**base, "iat": now - 10, "exp": now + 1000,
         "aud": ["api", "api", " api "],
         "scopes": ["read", "read"], "cookie": "x"})
    assert out["aud"] == ["api"] and out["scopes"] == ["read"]
    assert "cookie" not in out
    assert a.judged_payload_or_none({**base, "jti": "id\u034f"}) is None
    # Padded reserved spellings overwrote sub/type via canonical
    # metadata keys (auth-check-d probe).
    assert a.judged_payload_or_none({**base, "sub ": "mallory"}) is None
    assert a.judged_payload_or_none({**base, "type ": "refresh"}) is None


def test_invisible_secret_password_text():
    assert a.auth_secret_or_none("\u200b" * 40) is None
    assert a.auth_secret_or_none("real-secret-value") is not None
    assert a.auth_password_or_none("\u200b" * 12) is None
    assert a.auth_password_or_none("abc\x00defgh") is None
    assert a.auth_password_or_none("correct horse") is not None
    assert a.auth_text_or_none("hello\u034f", 128) is None
    assert a.auth_text_or_none("hello\ufdd0", 128) is None
    assert a.auth_text_or_none("hello world", 128) == "hello world"


def test_api_key_scopes_shadow_and_secret():
    assert a.api_key_scopes_or_none(["read\u034f"], ["read\u034f"]) is None
    assert a.api_key_scopes_or_none([SECRET], [SECRET]) is None
    assert a.api_key_scopes_or_none(["Read"], ["read"]) == ["read"]
