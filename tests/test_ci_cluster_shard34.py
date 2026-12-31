"""shard34 guard: JWT expiry judgement must run on a real handler.

CI 52734254767 test_jwt_exp_zero_and_nan_rejected failed on the
*valid* token: the test built JWTHandler via __new__ (no judged
config snapshot), so _cfg rejected every token -- malformed exp
passed for the wrong reason and the valid token was refused.
Pin real construction and the exp/nbf judgement itself.
"""
from __future__ import annotations

import math
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SECRET = b"test-secret-key-for-shard34-guard-0123456789"


def _handler(tmp_path, monkeypatch):
    from src.security.jwt_handler import JWTHandler

    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "revocations.db"))
    return JWTHandler(
        algorithm="HS256", secret_key=SECRET,
        issuer="jarvis-ai-os", audience="jarvis-api", leeway=0)


def _token(pyjwt, **over):
    base = {"sub": "u1", "iss": "jarvis-ai-os", "aud": "jarvis-api",
            "iat": int(time.time()), "jti": "j1",
            "token_type": "access", "exp": int(time.time()) + 600}
    base.update(over)
    return pyjwt.encode(base, SECRET, algorithm="HS256")


def test_expiry_sweep_constructs_real_handler():
    text = (ROOT / "tests" / "test_expiry_sweep.py").read_text(
        encoding="utf-8")
    assert "JWTHandler.__new__" not in text
    assert "handler = JWTHandler(" in text


def test_real_handler_bad_exp_rejected_valid_accepted(
        tmp_path, monkeypatch):
    import jwt as pyjwt

    handler = _handler(tmp_path, monkeypatch)
    for exp in (0, math.nan, math.inf, "9999999999", True):
        with pytest.raises(pyjwt.InvalidTokenError):
            handler.validate_token(_token(pyjwt, exp=exp))
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(_token(pyjwt, nbf=math.nan))
    assert handler.validate_token(_token(pyjwt)).sub == "u1"
