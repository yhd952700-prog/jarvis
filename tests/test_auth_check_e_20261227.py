"""Auth residual guards (auth-check-e): fullwidth/homoglyph shadow
identity, sensitive-key variants, reserved homoglyphs, evil payload
keys, unbounded metadata DAG, -0.0 consistency."""
import math
import time

from src.common import auth_value as a


def test_identity_fullwidth_homoglyph_zwj_punct():
    # Fullwidth spelling is the same scope/issuer/aud identity.
    assert a.auth_scopes_or_none(["ａｄｍｉｎ", "admin"]) == ["admin"]
    assert a.auth_issuer_or_none("ｊａｒｖｉｓ") == "jarvis"
    out = a.judged_payload_or_none(
        {"sub": "alice", "type": "access", "aud": ["api", "ａｐｉ"]})
    assert out["aud"] == ["api"]
    # Mixed-script homoglyph and joiner suffixes split identity.
    assert a.auth_scopes_or_none(["аdmin"]) is None
    assert a.auth_issuer_or_none("jаrvis") is None
    assert a.auth_scopes_or_none(["admin\u200d"]) is None
    assert a.auth_scopes_or_none(["admin\u200c"]) is None
    # Pure punctuation is not an identity; wildcard scope and
    # legitimate non-Latin issuer names stay.
    assert a.auth_scopes_or_none(["!!!"]) is None
    assert a.auth_issuer_or_none("!!!") is None
    assert a.auth_scopes_or_none(["*"]) == ["*"]
    assert a.auth_issuer_or_none("Москва") == "Москва"
    assert a.auth_issuer_or_none("café") == "café"
    # api-key scopes: fullwidth spelling matches the allowed name.
    assert a.api_key_scopes_or_none(["ａｄｍｉｎ"], ["admin"]) == ["admin"]
    assert a.api_key_scopes_or_none(["admin"], ["ａｄｍｉｎ"]) == ["admin"]
    # Hash face: pure punctuation / joiner shadow is not a hash.
    assert a.api_key_hash_or_none("!!!") is None
    assert a.api_key_hash_or_none("abc\u200d") is None
    assert a.api_key_hash_or_none("h") == "h"


def test_sensitive_key_variants_dropped():
    for key in ("ｐａｓｓｗｏｒｄ", "pass word", "pass-word",
                "pаssword", "passphrase", "passcode", "pin", "jwt",
                "seed", "mnemonic", "private", "cookie2",
                "sessionid", "api key"):
        assert a.api_key_metadata_or_none({key: "x", "ok": 1}) == {"ok": 1}, key
        assert a.auth_metadata_or_none({key: "x", "ok": 1}) in (None, {"ok": 1}), key
    # Legitimate lookalikes stay.
    assert a.auth_metadata_or_none({"author": "alice"}) == {"author": "alice"}
    assert a.api_key_metadata_or_none({"author": "alice"}) == {"author": "alice"}


def test_reserved_homoglyph_claims_and_payload():
    assert a.auth_claims_or_none({"sυb": "mallory", "ok": 1}) == {"ok": 1}
    base = {"sub": "alice", "type": "access"}
    assert a.judged_payload_or_none({**base, "sυb": "mallory"}) is None
    assert a.judged_payload_or_none({**base, "ｔｙｐｅ": "refresh"}) is None


def test_payload_evil_key_hook_not_run():
    ran = []

    class Evil(str):
        def __new__(cls):
            return str.__new__(cls, "evil")

        def __hash__(self):
            return hash("sub")

        def __eq__(self, other):
            ran.append(other)
            return True

    payload = {Evil(): "mallory", "type": "access"}
    assert a.judged_payload_or_none(payload) is None
    assert ran == []


def test_metadata_dag_bounded_and_float_consistency():
    shared = ["a" * 100] * 20
    for _ in range(5):
        shared = [shared] * 20
    start = time.time()
    assert a.api_key_metadata_or_none({"x": shared}) is None
    assert time.time() - start < 5
    out = a.api_key_metadata_or_none({"x": -0.0})
    assert out["x"] == 0.0 and math.copysign(1.0, out["x"]) > 0
    assert a.api_key_metadata_or_none({"x": 1e308}) is None
    assert a.api_key_metadata_or_none({"x": 1.5}) == {"x": 1.5}


def test_negzero_consistency():
    assert math.copysign(1.0, a.auth_ttl_or_none(-0.0, 3600)) > 0
    assert math.copysign(1.0, a.auth_window_or_none(-0.0)) > 0
    out = a.judged_payload_or_none(
        {"sub": "alice", "type": "access", "iat": -0.0})
    assert math.copysign(1.0, out["iat"]) > 0
