"""JWT check 2026-12-27: signed-token residual shapes fail closed.

Probes before the fix: evil str subclasses turned a subject /
claim label into a secret-shaped value and ``none`` into HS256;
secret-shaped subjects and metadata rode into signed tokens and
introspection; duplicate JSON keys in a signed payload validated
as the second subject and ``jku``/``jwk`` header params were
accepted; a future ``iat`` validated; tampering handler
algorithm/issuer/audience/leeway after construction widened
validation; a 1-byte HS secret minted tokens; a symlinked key
file was trusted and ``save_keys`` overwrote a symlink target;
``rotate="false"`` rotated and revoked; garbage aud/exp/iat/nbf
rode through ``TokenPayload.from_dict`` and a huge exp crashed
``is_expired``.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os

import jwt as pyjwt
import pytest

from src._time import stable_now_epoch
from src.common import token_value as tv
from src.security.jwt_handler import JWTHandler, TokenPayload

SECRET = "sk-proj-" + "A" * 40


@pytest.fixture()
def handler(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "revoke.db"))
    return JWTHandler(algorithm="HS256", secret_key=("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq"))


def _claims(**over):
    now = int(stable_now_epoch())
    payload = {
        "sub": "alice", "iss": "jarvis-ai-os", "aud": "jarvis-api",
        "exp": now + 600, "iat": now, "nbf": now, "jti": "jti-1",
        "token_type": "access", "scopes": [], "roles": [],
        "permissions": [], "metadata": {},
    }
    payload.update(over)
    return payload


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _manual(header: bytes, payload: bytes, key: bytes = b"x" * 40) -> str:
    signing = _b64(header) + "." + _b64(payload)
    sig = hmac.new(key, signing.encode(), hashlib.sha256).digest()
    return signing + "." + _b64(sig)


class EvilStr(str):
    def strip(self, *a, **k):
        return SECRET


def test_exact_and_secret_shapes():
    assert tv.subject_or_none(EvilStr("alice")) is None
    assert tv.subject_or_none(SECRET) is None
    assert tv.claim_list_clean([EvilStr("read")]) == []
    assert tv.claim_list_clean(["read", SECRET]) == ["read"]
    assert tv.bearer_token_or_none(EvilStr("Bearer abc")) is None

    class EvilAlg(str):
        def strip(self, *a, **k):
            return "HS256"

    with pytest.raises(ValueError):
        tv.algorithm_or_raise(EvilAlg("none"))
    with pytest.raises(ValueError):
        tv.metadata_or_raise({"note": SECRET})
    with pytest.raises(ValueError):
        tv.metadata_or_raise({"api_key": "x"})
    cleaned = tv.metadata_clean(
        {"kind": "human", "note": SECRET, "api_key": "x"})
    assert cleaned == {"kind": "human"}


def test_strict_segments_and_header_params(handler):
    now = int(stable_now_epoch())
    dup = _manual(
        b'{"alg":"HS256","typ":"JWT"}',
        ('{"sub":"alice","sub":"mallory","iss":"jarvis-ai-os",'
         '"aud":"jarvis-api","exp":%d,"iat":%d,"jti":"dup",'
         '"token_type":"access"}' % (now + 600, now)).encode())
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(dup)
    assert handler.get_token_info(dup) is None
    for header in (
            b'{"alg":"HS256","typ":"JWT","jku":"https://evil.example/k"}',
            b'{"alg":"HS256","typ":"JWT","jwk":{"kty":"oct","k":"eA"}}',
            b'{"alg":"HS256","typ":"JWT","x5u":"https://evil.example/c"}',
            b'{"alg":"HS512","typ":"JWT"}'):
        token = _manual(header, json.dumps(_claims()).encode())
        with pytest.raises(pyjwt.InvalidTokenError):
            handler.validate_token(token)
    info = handler.get_token_info(pyjwt.encode(
        _claims(api_key=SECRET), "x" * 40, algorithm="HS256"))
    assert info is not None and "api_key" not in info
    assert SECRET not in json.dumps(info)


def test_payload_shapes_and_future_iat(handler):
    for over in ({"aud": {"x": SECRET}}, {"aud": [SECRET]},
                 {"aud": 123}, {"exp": "9999999999"},
                 {"iat": [SECRET]}, {"nbf": True},
                 {"iss": {"x": 1}}):
        with pytest.raises(ValueError):
            TokenPayload.from_dict(_claims(**over))
    assert TokenPayload(sub="a", exp=10 ** 400).is_expired() is True
    now = int(stable_now_epoch())
    future = pyjwt.encode(
        _claims(iat=now + 100000, exp=now + 100600, jti="fut"),
        "x" * 40, algorithm="HS256")
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(future)
    long_lived = pyjwt.encode(
        _claims(exp=now + 40 * 24 * 3600, jti="long"),
        "x" * 40, algorithm="HS256")
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(long_lived)


def test_tampered_handler_config_ignored(handler):
    now = int(stable_now_epoch())
    handler.algorithm = "HS512"
    handler.issuer = "evil"
    handler.audience = "evil"
    handler.leeway = 10 ** 9
    forged = pyjwt.encode(
        _claims(iss="evil", aud="evil", jti="tamper"),
        "x" * 40, algorithm="HS512")
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(forged)
    expired = pyjwt.encode(
        _claims(exp=now - 100000, iat=now - 100600, jti="exp"),
        "x" * 40, algorithm="HS256")
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(expired)
    token, _ = handler.create_token("alice")
    assert handler.validate_token(token).sub == "alice"


def test_weak_secret_and_key_files(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "revoke.db"))
    with pytest.raises(ValueError):
        JWTHandler(algorithm="HS256", secret_key="x")
    with pytest.raises(ValueError):
        JWTHandler(algorithm="HS512", secret_key=("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq"))
    real = tmp_path / "real.pem"
    real.write_text("PRIVATE KEY " + SECRET, encoding="utf-8")
    link = tmp_path / "link.pem"
    os.symlink(real, link)
    with pytest.raises(ValueError):
        JWTHandler(algorithm="HS256", key_file=str(link))
    handler = JWTHandler(algorithm="HS256", secret_key=("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq"))
    out = tmp_path / "out"
    out.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("victim", encoding="utf-8")
    os.symlink(victim, out / "public.pem")
    handler.save_keys(str(out))
    assert victim.read_text(encoding="utf-8") == "victim"


def test_pair_scope_and_rotate_shapes(handler):
    class EvilList(list):
        def __iter__(self):
            return iter([SECRET])

    with pytest.raises(ValueError):
        handler.create_token_pair(
            "alice", scopes=EvilList(["read"]),
            metadata={"kind": "human"})
    pair = handler.create_token_pair(
        "alice", scopes=["read"], metadata={"kind": "human"})
    assert pair["scope"] == "read"
    signed = pyjwt.encode(_claims(metadata={"client_id": SECRET}), ("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq"), algorithm="HS256")
    info = handler.introspect_token(signed)
    assert info["active"] is True
    assert info.get("client_id") is None
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.refresh_access_token(pair["refresh_token"], rotate="false")
    # The refused rotation must not have revoked the refresh token.
    assert handler.validate_refresh_token(
        pair["refresh_token"]).sub == "alice"
