"""Auth check 2026-12-27: JwtManager/AuthEvent/Password residual shapes."""
import jwt as pyjwt
import pytest

from src.security.authentication import (
    AuthEventLogger, AuthMethod, AuthResult, AuthStatus, JwtManager,
    PasswordAuthenticator)
from src.security.encryption import HashAlgorithm, PasswordHasher

SECRET = "example-secret-key-for-tests-only"


def test_extra_claims_cannot_override_reserved():
    m = JwtManager(SECRET)
    tok, _ = m.create_access_token(
        "alice", extra_claims={"sub": "admin", "type": "refresh",
                               "exp": 9999999999, "iss": "evil",
                               "jti": "fixed", "team": "blue"})
    payload = m.verify_token(tok)
    assert payload["sub"] == "alice"
    assert payload["type"] == "access"
    assert payload["iss"] == "jarvis-ai-os"
    assert payload["jti"] != "fixed"
    assert payload["exp"] < 9999999999
    assert payload["team"] == "blue"
    assert m.refresh_token(tok) is None


def test_jwt_construction_and_create_judged():
    for kwargs in ({"secret_key": ""}, {"secret_key": ["x"]},
                   {"secret_key": SECRET, "algorithm": "none"},
                   {"secret_key": SECRET, "access_token_ttl": float("nan")},
                   {"secret_key": SECRET, "access_token_ttl": True},
                   {"secret_key": SECRET, "refresh_token_ttl": "x"},
                   {"secret_key": SECRET, "issuer": ["x"]}):
        with pytest.raises(ValueError):
            JwtManager(**kwargs)
    m = JwtManager(SECRET)
    for bad in (["x"], "  ", "role:admin", None):
        with pytest.raises(ValueError):
            m.create_access_token(bad)
    with pytest.raises(ValueError):
        m.create_access_token("alice", scopes="admin")
    with pytest.raises(ValueError):
        m.create_access_token("alice", extra_claims={"x": "A" * 200000})
    with pytest.raises(ValueError):
        m.create_access_token("alice", extra_claims=[("a", 1)])


def test_verify_and_revoke_all_real():
    m = JwtManager(SECRET)
    tok, _ = m.create_access_token("alice")
    assert m.verify_token(tok)["sub"] == "alice"
    assert m.revoke_all_for_user("alice") == 1
    assert m.verify_token(tok) is None
    fresh, _ = m.create_access_token("alice")
    # minted after revocation (same second granularity: iat int)
    assert m.verify_token(["x"]) is None
    assert m.revoke_token(["x"]) is False
    forged = pyjwt.encode(
        {"sub": "alice", "type": ["access"], "scopes": "admin",
         "iss": "jarvis-ai-os", "exp": 9999999999, "jti": "j9"},
        SECRET, algorithm="HS256")
    assert m.verify_token(forged) is None
    no_sub = pyjwt.encode(
        {"type": "refresh", "iss": "jarvis-ai-os",
         "exp": 9999999999, "jti": "j10"}, SECRET, algorithm="HS256")
    assert m.refresh_token(no_sub) is None


def test_event_logger_judged():
    for bad in (0, -5, "x", True):
        with pytest.raises(ValueError):
            AuthEventLogger(max_events=bad)
    el = AuthEventLogger(max_events=2)
    el.log_event("login", "alice", AuthMethod.PASSWORD,
                 AuthStatus.FAILURE, metadata={"api_key": "LEAK",
                                               "reason": "bad"})
    ev = el.get_events()
    assert ev[0].metadata == {"reason": "bad"}
    with pytest.raises(ValueError):
        el.log_event(["x"], ["secret"], "password", "success")
    assert el.get_events(limit=0) == []
    with pytest.raises(ValueError):
        el.get_events(limit="2")
    with pytest.raises(ValueError):
        el.get_events(start_time="x")
    with pytest.raises(ValueError):
        el.get_failure_rate("x")
    el._events.append({"tampered": 1})
    assert len(el.get_events()) == 1
    assert el.get_failure_rate(3600) == 1.0


def test_password_authenticator_judged_and_works():
    pa = PasswordAuthenticator()
    pa.set_password("alice", "correct-horse-1")
    assert pa.authenticate("alice", "correct-horse-1").success is True
    assert pa.authenticate("alice", "wrong").success is False
    for bad_user, bad_pw in ((["x"], "pw"), ("alice", ["x"]),
                             ("  ", "pw"), ("alice", "")):
        result = pa.authenticate(bad_user, bad_pw)
        assert result.success is False
    with pytest.raises(ValueError):
        pa.set_password(["x"], "pw123456")
    with pytest.raises(ValueError):
        pa.set_password("bob", "")
    with pytest.raises(ValueError):
        AuthResult(success="false", status=AuthStatus.SUCCESS)
    with pytest.raises(ValueError):
        AuthResult(success=True, status="success", user_id=["x"])


def test_password_hasher_fallback_roundtrip():
    hasher = PasswordHasher(HashAlgorithm.ARGON2)
    hashed = hasher.hash("correct-horse-1")
    assert hasher.verify("correct-horse-1", hashed) is True
    assert hasher.verify("wrong", hashed) is False
    assert hasher.verify(["x"], hashed) is False
    assert hasher.verify("pw", ["x"]) is False
    assert hasher.verify("pw", "$pbkdf2-sha256$garbage$$") is False
