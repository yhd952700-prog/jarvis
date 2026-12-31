"""pkce-check-i guards: wider structured predictable shapes.

Prior pkce first/b/c/d/e/h and oauth judged surfaces not redone.
Residual probe (temp-only, fake values): stride-5..10 interleaved
alphabets, counting blocks with step >= 3, base64url/hex encodings
of sequential bytes or an English phrase, and a long repeated
substring embedded in otherwise varied text all passed
verifier/challenge/pending -- distinct>=16, exact period and
stride<=4 / step<=2 runs do not catch them, yet anyone seeing
the challenge can guess them.
"""
import base64
import time

import pytest

from src.common.oauth_value import pending_record_or_none
from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import challenge_or_none, verifier_or_none

RFC_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"


def _stride(stride):
    cols = ["".join(chr(97 + ((i + j) % 26)) for i in range(30))
            for j in range(stride)]
    return "".join(cols[j][i] for i in range(30)
                   for j in range(stride))[:86]


PREDICTABLE = [
    _stride(5), _stride(6), _stride(7), _stride(8),
    _stride(9), _stride(10),
    "".join(f"{i * 3:02x}" for i in range(43)),
    "".join(f"{i * 5:02x}" for i in range(43)),
    "".join(f"{i * 10:02x}" for i in range(43)),
    base64.urlsafe_b64encode(bytes(range(64))).decode().rstrip("="),
    base64.urlsafe_b64encode(
        b"the quick brown fox jumps over the lazy dog and "
        b"runs away quickly today").decode().rstrip("="),
    (b"the quick brown fox jumps over the lazy dog "
     b"1234567890").hex()[:86],
    "correcthorsebatterystaple" * 3 + "12345678",
    "thequickbrownfoxjumpsoverthelazydog" * 2 + "1234567890AB",
    ("Xk9Qm2Zp7Lw4Rt8Nv3Hs6Yd1Fc5Bj0Ga" * 2
     + "1234567890abcdEFGH")[:86],
]
PREDICTABLE_CHALLENGES = [
    base64.urlsafe_b64encode(bytes(range(32))).decode().rstrip("="),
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


def test_wider_structured_predictable_verifier_refused():
    for weak in PREDICTABLE:
        assert 43 <= len(weak) <= 128, weak
        assert verifier_or_none(weak) is None, weak
        with pytest.raises(ValueError):
            code_challenge_s256(weak)
        now = time.time()
        assert pending_record_or_none(
            {"verifier": weak, "created_at": now}, now) is None, weak


def test_encoded_sequential_challenge_refused():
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
