"""过期判定扫查：畸形/NaN/inf/0/偏移 ISO 一律 fail-closed。

旧面浮点过期比较对 NaN 恒 False（永不过期）、
``if payload.exp and ...`` 对 exp=0 跳过判定、ISO 串比较对
+08:00 偏移与畸形串误判未过期。本测钉统一权威口径。
"""
import math
import time

import pytest

NOW = 1_800_000_000.0


def test_epoch_expired_authority():
    from src.common.expiry import epoch_expired

    assert epoch_expired(None, now=NOW) is False  # 未设过期
    assert epoch_expired(NOW + 60, now=NOW) is False
    assert epoch_expired(NOW - 1, now=NOW) is True
    assert epoch_expired(NOW, now=NOW) is True
    assert epoch_expired(0, now=NOW) is True
    for bad in (math.nan, math.inf, -math.inf, "nan", "inf", "junk",
                "", True, False, [], {}, object()):
        assert epoch_expired(bad, now=NOW) is True, bad
    assert epoch_expired(str(NOW + 60), now=NOW) is False


def test_iso_expired_authority():
    from src.common.expiry import iso_expired

    assert iso_expired(None) is False
    assert iso_expired("") is False
    assert iso_expired("2999-01-01T00:00:00+00:00") is False
    assert iso_expired("2000-01-01T00:00:00+00:00") is True
    # +08:00 偏移：墙钟串大于 UTC now 串，实际已过期
    from datetime import datetime, timedelta, timezone
    aware = datetime.now(timezone.utc) - timedelta(hours=1)
    shifted = aware.astimezone(timezone(timedelta(hours=8))).isoformat()
    assert iso_expired(shifted) is True
    for bad in ("zzz", "2026-13-99T99:99:99+00:00",
                "2999-01-01T00:00:00", 12345, math.nan):
        assert iso_expired(bad) is True, bad


def test_jwt_exp_zero_and_nan_rejected():
    import jwt as pyjwt

    from src.security.jwt_handler import JWTHandler

    handler = JWTHandler.__new__(JWTHandler)
    # 最小构造：只走 validate 的 exp/nbf 判定面
    handler.algorithm = "HS256"
    handler.issuer = "jarvis-ai-os"
    handler.audience = "jarvis-api"
    handler.leeway = 0
    handler._secret_key = b"test-secret-key-for-expiry-sweep-0123456789"
    handler._private_key = None
    handler._public_key = None

    class _Rev:
        def contains(self, *a):
            return False

    handler._revocations = _Rev()
    base = {"sub": "u1", "iss": "jarvis-ai-os", "aud": "jarvis-api",
            "iat": int(time.time()), "jti": "j1", "token_type": "access"}
    for exp in (0, math.nan, math.inf, "9999999999", True):
        token = pyjwt.encode({**base, "exp": exp},
                             handler._secret_key, algorithm="HS256")
        with pytest.raises(pyjwt.InvalidTokenError):
            handler.validate_token(token)
    ok = pyjwt.encode({**base, "exp": int(time.time()) + 600},
                      handler._secret_key, algorithm="HS256")
    assert handler.validate_token(ok).sub == "u1"
    # nbf 畸形同样拒绝
    token = pyjwt.encode(
        {**base, "exp": int(time.time()) + 600, "nbf": math.nan},
        handler._secret_key, algorithm="HS256")
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.validate_token(token)


def test_gateway_approval_is_expired_malformed():
    from src.gateway.approvals import approval_is_expired

    row = {"status": "pending", "expires_at": math.nan}
    assert approval_is_expired(row, now=NOW) is True
    row["expires_at"] = "junk"
    assert approval_is_expired(row, now=NOW) is True
    row["expires_at"] = NOW + 60
    assert approval_is_expired(row, now=NOW) is False
    row["expires_at"] = None
    assert approval_is_expired(row, now=NOW) is False


def test_api_key_nan_expiry_invalid():
    from src.security.api_keys import APIKey

    key = APIKey(id="k1", name="n", key_hash="h",
                 expires_at=math.nan)
    assert key.is_valid() is False
    key.expires_at = time.time() + 600
    assert key.is_valid() is True


def test_host_command_nan_expiry():
    from types import SimpleNamespace

    from src.ai.host_command.approval import ApprovalInterface

    iface = ApprovalInterface.__new__(ApprovalInterface)
    iface._now = lambda: NOW
    ar = SimpleNamespace(expires_at=math.nan)
    assert iface._is_expired(ar) is True
    ar.expires_at = NOW + 60
    assert iface._is_expired(ar) is False
    ar.expires_at = None
    assert iface._is_expired(ar) is False
