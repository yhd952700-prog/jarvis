"""JWT check b 2026-12-27: residual signature/config shapes.

Probe-proven: audience list alias widened validation, revocation
store path tamper resurrected revoked tokens, missing token_type
read access, JwtManager accepted duplicate-key/jku segments and
tampered secret/ttl, weak/mismatched/EC/huge RSA pairs constructed
and crashed late, get_jwks crashed on PyJWT 2.15, placeholder-
repeated HS secrets minted, key-file errors echoed secret paths,
keep_jtis evil iterator ran unbounded.
"""
import base64
import hashlib
import hmac
import time

import jwt as pyjwt
import pytest

from src.common import token_value as tv
from src.security.authentication import JwtManager
from src.security.jwt_handler import JWTHandler, TokenPayload

SECRET = ("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq").encode()
NOW = int(time.time())


def _handler(tmp_path, monkeypatch, **kw):
    monkeypatch.setenv("JARVIS_JWT_REVOCATION_DB",
                       str(tmp_path / "rev.db"))
    return JWTHandler(algorithm="HS256", secret_key=SECRET, **kw)


def _claims(**over):
    claims = {"sub": "alice", "iss": "jarvis-ai-os",
              "aud": "jarvis-api", "exp": NOW + 600, "iat": NOW,
              "nbf": NOW, "jti": "j-1", "token_type": "access"}
    claims.update(over)
    return claims


def test_audience_alias_and_store_tamper_cannot_widen(
        tmp_path, monkeypatch):
    handler = _handler(tmp_path, monkeypatch,
                       audience=["jarvis-api"])
    handler.audience.append("evil-aud")
    evil = pyjwt.encode(_claims(aud="evil-aud"), SECRET,
                        algorithm="HS256")
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(evil)
    token, _ = handler.create_token("bob")
    assert handler.revoke_token(token) is True
    handler._revocations.path = str(tmp_path / "empty.db")
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(token)


def test_missing_type_aud_and_unknown_header_rejected(
        tmp_path, monkeypatch):
    handler = _handler(tmp_path, monkeypatch)
    for claims in (_claims(token_type=None), _claims(aud=None)):
        claims = {k: v for k, v in claims.items() if v is not None}
        token = pyjwt.encode(claims, SECRET, algorithm="HS256")
        with pytest.raises(pyjwt.InvalidTokenError):
            handler.validate_token(token)
        with pytest.raises(ValueError):
            TokenPayload.from_dict(claims)
    token = pyjwt.encode(_claims(), SECRET, algorithm="HS256",
                         headers={"zip": "DEF", "cty": "JWT"})
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(token)


def test_jwt_manager_strict_segments_and_config_snapshot():
    manager = JwtManager(("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq"))
    def b64(raw):
        if isinstance(raw, str):
            raw = raw.encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
    seg = b64('{"alg":"HS256","typ":"JWT",'
              '"jku":"https://evil.example/keys"}') + "." + b64(
        '{"sub":"alice","sub":"admin","iss":"jarvis-ai-os",'
        f'"exp":{NOW + 600},"iat":{NOW},"jti":"jd",'
        '"type":"access","scopes":[]}')
    sig = hmac.new(("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq").encode(),
                   seg.encode(), hashlib.sha256).digest()
    assert manager.verify_token(seg + "." + b64(sig)) is None
    assert manager.revoke_token(seg + "." + b64(sig)) is False
    token, _ = manager.create_access_token("carol")
    manager._secret = "n" * 48
    manager._access_ttl = 10 ** 12
    forged = pyjwt.encode(
        {"sub": "admin", "iss": "jarvis-ai-os", "exp": NOW + 600,
         "iat": NOW, "jti": "jf", "type": "access"},
        "n" * 48, algorithm="HS256")
    assert manager.verify_token(forged) is None
    assert manager.verify_token(token)["sub"] == "carol"
    _, expires = manager.create_access_token("dave")
    assert expires - NOW < 7200
    for kwargs in ({"algorithm": "RS256"}, {"algorithm": "ES256"},
                   {"algorithm": "HS512"},
                   {"secret_key": "changeme" * 4}):
        with pytest.raises(ValueError):
            JwtManager(
                kwargs.pop("secret_key",
                           ("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq")),
                **kwargs)


def _rsa_pair(bits=2048):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key = rsa.generate_private_key(65537, bits)
    return (
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()),
        key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo))


def test_rsa_pair_judged_and_jwks_works(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_JWT_REVOCATION_DB",
                       str(tmp_path / "rev.db"))
    private, public = _rsa_pair()
    handler = JWTHandler(algorithm="RS256", private_key=private,
                         public_key=public)
    token, _ = handler.create_token("alice")
    assert handler.validate_token(token).sub == "alice"
    jwks = handler.get_jwks()
    assert jwks["keys"][0]["kty"] == "RSA"
    assert jwks["keys"][0]["n"] and jwks["keys"][0]["e"]
    weak_private, weak_public = _rsa_pair(1024)
    _, other_public = _rsa_pair()
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    ec_key = ec.generate_private_key(ec.SECP256R1())
    ec_private = ec_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption())
    ec_public = ec_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo)
    for priv, pub in ((weak_private, weak_public),
                      (private, other_public),
                      (ec_private, ec_public),
                      (b"not a pem", public),
                      (b"A" * 200000, public),
                      (private, b"not a pem")):
        with pytest.raises(ValueError):
            JWTHandler(algorithm="RS256", private_key=priv,
                       public_key=pub)


def test_hs_secret_entropy_and_neutral_key_errors(
        tmp_path, monkeypatch):
    for weak in ("a" * 32, "changeme" * 4, "password" * 4,
                 "replace-me" * 4, "ab" * 20, "abcd" * 10):
        with pytest.raises(ValueError):
            tv.hs_secret_or_raise(weak, "HS256")
    assert tv.hs_secret_or_raise(SECRET, "HS256") == SECRET
    monkeypatch.setenv("JARVIS_JWT_REVOCATION_DB",
                       str(tmp_path / "rev.db"))
    secret_dir = tmp_path / "sk-proj-SECRETSECRETSECRETSECRET"
    secret_dir.mkdir()
    with pytest.raises(ValueError) as excinfo:
        JWTHandler(algorithm="RS256", key_file=str(secret_dir))
    assert "SECRETSECRET" not in str(excinfo.value)
    handler = _handler(tmp_path, monkeypatch)
    existing = tmp_path / "file.txt"
    existing.write_text("x")
    with pytest.raises(ValueError) as excinfo:
        handler.save_keys(str(existing))
    assert str(existing) not in str(excinfo.value)


def test_keep_jtis_bounded_exact(tmp_path, monkeypatch):
    handler = _handler(tmp_path, monkeypatch)
    handler.create_token("alice")

    class EvilIter:
        def __iter__(self):
            yield from range(200000)

    for bad in (EvilIter(), ["j"] * 10001, 123, {"j": 1}):
        with pytest.raises(ValueError):
            handler.revoke_all_user_tokens_except("alice", bad)
    assert handler.revoke_all_user_tokens_except(
        "alice", []) == 1
