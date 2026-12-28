"""JWT check c guards: shadow identities, placeholder HS secrets,
metadata sensitive/DAG shapes, HS save_keys secret disclosure,
payload time/type consistency, tracking bounds, store path shapes.
"""
import os
import time

import pytest

os.environ.setdefault(
    "JARVIS_JWT_REVOCATION_DB",
    os.path.join(os.path.dirname(__file__), ".jwt-check-c-revocations.db"))

from src.common.token_value import (  # noqa: E402
    audience_clean, claim_list_clean, hs_secret_or_raise,
    judged_jwt_payload, metadata_clean, metadata_or_raise,
    subject_or_none)

SECRET = "kX9$mQ2!vR7#zL4&pW8@nB3%yT6^sD1*fG5"


def test_shadow_identity_spellings_refused_or_folded():
    assert subject_or_none("alice\u034f") is None
    assert subject_or_none("alice\ufe0f") is None
    assert subject_or_none("alice\ufffe") is None
    assert subject_or_none("alice\U000e0041") is None
    assert subject_or_none("\u0301\u0301") is None
    assert subject_or_none("\u200d") is None
    assert subject_or_none("alice\u00a0bob") == "alice bob"
    assert subject_or_none("cafe\u0301") == "café"
    assert claim_list_clean(["admin\u034f", "read"]) == ["read"]
    assert audience_clean("jarvis\u00a0api") == "jarvis api"
    # Legitimate ZWNJ/ZWJ names survive.
    assert subject_or_none("a\u200cb") == "a\u200cb"


def test_placeholder_hs_secrets_refused():
    for weak in ("0123456789abcdef0123456789abcdef",
                 "password-password-password-12345",
                 "qwertyuiopasdfghjklzxcvbnm123456",
                 "abcdefghijklmnopqrstuvwxyzabcdef"):
        with pytest.raises(ValueError):
            hs_secret_or_raise(weak, "HS256")
    assert hs_secret_or_raise(SECRET, "HS256") == SECRET.encode()


def test_metadata_sensitive_canonical_and_dag():
    cleaned = metadata_clean({
        "cookie": "abc", "bearer": "y", "otp": "123456",
        "x-api-key": "z", "auth": "w", "author": "alice",
        "a ": "1", "a": "2", "cafe\u0301": "3", "café": "4",
        "note": "hi\u034fthere", "kind": "human"})
    assert cleaned == {"author": "alice", "a": "1",
                       "café": "3", "kind": "human"}
    # Gateway login metadata must mint: auth_method is a
    # descriptive compound, not a credential (ci31 root).
    assert metadata_or_raise(
        {"kind": "human", "auth_method": "password",
         "account_epoch": 1})["auth_method"] == "password"
    assert metadata_clean({"auth_token": "x",
                           "session_id": "y"}) == {}
    dag = {"x": "y" * 100}
    for _ in range(6):
        dag = {"a": dag, "b": dag, "c": dag, "d": dag}
    start = time.time()
    assert metadata_clean(dag) == {}
    with pytest.raises(ValueError):
        metadata_or_raise(dag)
    assert time.time() - start < 1.0


def test_shadow_reserved_payload_keys_refused():
    import jwt as pyjwt
    now = int(time.time())
    base = {"sub": "alice", "iss": "jarvis-ai-os",
            "aud": "jarvis-api", "exp": now + 600, "iat": now,
            "nbf": now, "jti": "j2", "token_type": "access"}
    for extra in ({"sub ": "mallory"}, {"token_type\u00a0": "refresh"},
                  {"custom ": 1, "custom": 2}):
        token = pyjwt.encode({**base, **extra}, SECRET,
                             algorithm="HS256")
        assert judged_jwt_payload(token, "HS256") is None
    token = pyjwt.encode(base, SECRET, algorithm="HS256")
    assert judged_jwt_payload(token, "HS256")["sub"] == "alice"


def test_payload_type_and_time_consistency():
    from src.security.jwt_handler import TokenPayload
    now = int(time.time())
    base = {"sub": "alice", "iss": "jarvis-ai-os",
            "aud": "jarvis-api", "exp": now + 600, "iat": now,
            "nbf": now, "jti": "j1", "token_type": "access"}
    assert TokenPayload.from_dict(base).sub == "alice"
    for bad in ({**base, "token_type": " ACCESS "},
                {**base, "token_type": "ACCESS"},
                {**base, "exp": now - 10},
                {**base, "nbf": now + 700},
                {k: v for k, v in base.items() if k != "iat"}):
        with pytest.raises(ValueError):
            TokenPayload.from_dict(bad)


def test_hs_save_keys_never_writes_secret_as_public(tmp_path):
    from src.security.jwt_handler import JWTHandler
    handler = JWTHandler(algorithm="HS256", secret_key=SECRET)
    handler.save_keys(str(tmp_path))
    assert (tmp_path / "private.pem").read_bytes() == SECRET.encode()
    assert not (tmp_path / "public.pem").exists()


def test_revocation_store_path_and_tracking_bounds(tmp_path):
    from src.security.jwt_handler import JWTHandler, RevocationStore
    for bad in (123, "", "x" * 5000, "bad\u202epath.db"):
        with pytest.raises(ValueError):
            RevocationStore(path=bad)
    handler = JWTHandler(algorithm="HS256", secret_key=SECRET)
    handler._subject_tokens = {"alice": {f"j{i}" for i in range(20000)}}
    handler._subject_token_expiry = {}
    token, _payload = handler.create_token("alice")
    assert token
    assert len(handler._subject_tokens["alice"]) <= 1001
