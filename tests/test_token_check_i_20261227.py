"""Token-check-i guards: residual exact/secret/unbounded shapes."""
import base64
import json
from datetime import datetime, timedelta, timezone

import pytest

from src.common import token_value as tv

SECRET = "sk-" + "A" * 40
NBSP_SECRET = "sk-\u00a0" + "A" * 40


def test_invisible_token_and_compact_secret():
    for bad in ("abc\u034fdef", "abc\ufe0fdef", "abc\ufdd0def",
                "abc\u2028def"):
        assert tv.token_text_or_none(bad) is None
        assert tv.proof_token_or_none(bad) is None
    assert tv.token_text_or_none("abc.def-123_~") == "abc.def-123_~"
    assert tv.shared_secret_or_none(
        "qwerty\u034fuiopasdf\u034fghjklz") is None
    assert tv.subject_or_none(NBSP_SECRET) is None
    assert tv.metadata_clean({"note": NBSP_SECRET}) == {}
    assert tv.judged_token_params({"note": NBSP_SECRET}) == {}
    with pytest.raises(ValueError):
        tv.metadata_or_raise({"note": NBSP_SECRET})
    assert tv.subject_or_none("Mary Jane") == "Mary Jane"
    assert tv.metadata_clean({"note": "hello world"}) == {
        "note": "hello world"}


def test_expiry_ttl_bearer_bounds():
    assert tv.finite_expiry_or_none(1e308) is None
    assert tv.finite_expiry_or_none(-5) is None
    assert tv.finite_expiry_or_none(0) is None
    assert tv.finite_expiry_or_none(1893456000) == 1893456000.0
    with pytest.raises(ValueError):
        tv.ttl_or_raise(0.5, "ttl")
    assert tv.ttl_or_raise(1.9, "ttl") == 1
    assert tv.bearer_token_or_none("Bearer abc" + "=" * 100) is None
    assert tv.bearer_token_or_none("Bearer ab==") == "ab=="
    assert tv.revocation_expiry("x", now=1e308) == 3600.0
    assert tv.revocation_expiry(123, now=-1e308) == 123.0


def test_params_canonical_bounded_and_search_exact_keys():
    cleaned = tv.judged_token_params({
        "api\u034fkey": "plainvalue", "api\u00a0key": "v2",
        "api key": "v3", "a ": 1, "a": 2, "note": "x\u2028y",
        "total_tokens": 42})
    assert cleaned == {"a": 1, "total_tokens": 42}
    big = {f"k{i}": "x" * 10000 for i in range(300)}
    cleaned = tv.judged_token_params(big)
    assert sum(len(v) for v in cleaned.values()) <= 16384

    class EvilStr(str):
        def __eq__(self, other):
            raise AssertionError("evil eq hook ran")

        def __hash__(self):
            return str.__hash__(self)

    assert tv.judged_search_token_params(
        {EvilStr("x"): 1, "codes": [1, 2]}) == {"codes": [1, 2]}
    assert tv.token_error_parts(
        Exception("x"), SECRET)["message"] == "token core refused"
    assert tv.token_error_parts(
        Exception("x"), "y" * 100000)["message"] == "token core refused"
    assert tv.token_error_parts(
        Exception("x"), "ops token report core refused")["message"] \
        == "ops token report core refused"


def test_invite_row_timestamps_consistent():
    now = datetime.now(timezone.utc)
    row = {"principal": "alice", "role": "member",
           "created_by": "bob", "created_at": now.isoformat(),
           "expires_at": (now + timedelta(days=7)).isoformat(),
           "used": False, "used_at": None}
    assert tv.invite_row_clean(row)["principal"] == "alice"
    for patch in ({"created_at": "banana"},
                  {"expires_at": "also-bad"},
                  {"used_at": now.isoformat()},
                  {"expires_at": (now - timedelta(days=1)).isoformat()},
                  {"created_at": (now + timedelta(days=1)).isoformat()}):
        assert tv.invite_row_clean({**row, **patch}) is None, patch
    used = {**row, "used": True, "used_at": now.isoformat()}
    assert tv.invite_row_clean(used)["used"] is True


def test_store_path_and_metadata_sensitive_aliases():
    for bad in ("a\u00a0b.db", "CON.db", "a.db:stream",
                "dir /x.db", "x.db ", "a<b.db"):
        with pytest.raises(ValueError):
            tv.store_path_or_raise(bad)
    assert tv.store_path_or_raise("/tmp/data/revoked.db") \
        == "/tmp/data/revoked.db"
    assert tv.store_path_or_raise("C:\\data\\revoked.db") \
        == "C:\\data\\revoked.db"
    assert tv.metadata_clean({
        "signing_key": "plainvalue123", "signing key": "v",
        "totp": "123456", "pwd": "hunter2plain",
        "author": "alice"}) == {"author": "alice"}


def test_jwt_payload_extra_key_and_exact_faces():
    def b64(obj):
        return base64.urlsafe_b64encode(
            json.dumps(obj).encode()).rstrip(b"=").decode()

    head = b64({"alg": "HS256", "typ": "JWT"})
    for payload in ({"sub": "alice", "foo\u034f": "x"},
                    {"sub": "alice", "bar": SECRET},
                    {"sub": "alice", "bar": NBSP_SECRET}):
        assert tv.judged_jwt_payload(
            f"{head}.{b64(payload)}.abc", "HS256") is None
    assert tv.judged_jwt_payload(
        f"{head}.{b64({'sub': 'alice'})}.abc", "HS256") == {"sub": "alice"}
    with pytest.raises(ValueError):
        tv.algorithm_or_raise(" HS256 ")
    assert tv.algorithm_or_raise("hs256") == "HS256"
    with pytest.raises(ValueError):
        tv.revocation_kind_or_raise(" access ")
    assert tv.hash_hex_or_none(" " + "a" * 64) is None
    assert tv.hash_hex_or_none("A" * 64) == "a" * 64
