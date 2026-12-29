"""pkce-check-h guards: structured predictable verifier/challenge.

Prior pkce first/b/c/d/e and oauth a-j not redone. Residual probe:
interleaved alphabets (aAbBcC...), paired/tripled letters
(aabbcc.../aaabbb...), stride-3 alphabets, counting blocks
(hex/base36/base62 pairs and triples), weak-word increment
(password0password1...) and truncated repeats (period > len/2
with a long exact overlap) passed mint/exchange/pending and
challenge shape -- distinct>=16, exact period<=64 with two full
tilings and adjacent sequential runs do not catch them, yet
anyone seeing the challenge can guess them.
"""
import time

import pytest

from src.common.oauth_value import pending_record_or_none
from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import challenge_or_none, verifier_or_none

RFC_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
INTER = "".join(
    a + b for a, b in zip(
        "abcdefghijklmnopqrstuvwxyz",
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
PREDICTABLE = [
    INTER,
    (INTER * 2)[:86],
    "".join(c * 2 for c in
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    "".join(c * 3 for c in
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "0123456789")[:86],
    "".join(a + b + c for a, b, c in zip(
        "abcdefghijklmnopqrstuvwxyz",
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789" * 3)),
    "".join(f"{i:02x}" for i in range(64))[:86],
    "".join(f"{i:03x}" for i in range(40))[:86],
    "".join(f"{i:02X}" for i in range(64))[:86],
    "".join(f"password{i}" for i in range(10))[:86],
    (RFC_VERIFIER + "QWERTYUI") * 2,
]
# Predictable shapes that also satisfy the S256 challenge shape
# (43 chars, restricted final char) rode the authorization URL.
PREDICTABLE_CHALLENGES = [
    "bBcCdDeEfFgGhHiIjJkKlLmMnNoOpPqQrRsStTuUvVw",
    "aA0bB1cC2dD3eE4fF5gG6hH7iI8jJ9kK0lL1mM2nN3o",
    "2b2c2d2e2f303132333435363738393a3b3c3d3e3f4",
]


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import shutil
    if not shutil.which("node"):
        yield
        return
    import src.dual_engine.pkce_verifier_judgement as contract
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def test_structured_predictable_verifier_refused():
    for weak in PREDICTABLE:
        assert 43 <= len(weak) <= 128, weak
        assert verifier_or_none(weak) is None, weak
        with pytest.raises(ValueError):
            code_challenge_s256(weak)
        now = time.time()
        assert pending_record_or_none(
            {"verifier": weak, "created_at": now}, now) is None, weak


def test_structured_predictable_challenge_refused():
    for weak in PREDICTABLE_CHALLENGES:
        assert len(weak) == 43, weak
        assert challenge_or_none(weak) is None, weak


def test_real_verifiers_still_pass():
    assert verifier_or_none(RFC_VERIFIER) == RFC_VERIFIER
    for _ in range(20):
        generated = generate_code_verifier()
        assert verifier_or_none(generated) == generated
        challenge = code_challenge_s256(generated)
        assert challenge_or_none(challenge) == challenge
