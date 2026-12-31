"""pkce-check-e guards: predictable verifier/challenge residual.

Prior pkce first/b/c/d and oauth a-f not redone. Residual probe:
sequential/keyboard/mirrored verifiers and long-period repeats
(period 17-32, identical halves) passed mint/exchange/pending --
distinct>=16 and period<=16 (pkce-check-d) do not catch them,
yet anyone seeing the challenge can guess them; a predictable
challenge shape (A*43, sequential) rode into the authorization
URL labelled S256.
"""
import time

import pytest

from src.common.oauth_value import pending_record_or_none
from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import (
    challenge_or_none, verifier_or_none)

RFC_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
PREDICTABLE = [
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQ",
    "0123456789abcdefghijklmnopqrstuvwxyzABCDEFG",
    "ZYXWVUTSRQPONMLKJIHGFEDCBAzyxwvutsrqponmlkj",
    "qwertyuiopasdfghjklzxcvbnmQWERTYUIOPASDFGHJ",
    "abcdefghijklmnopq" * 3,
    "abcdefghijklmnopqrstuv" * 2,
    "abcdefghijklmnopqrstuvwxyzABCDEF" * 2,
    "aB3dF6hJ9kM2pQ5sT8vX1z" * 2,
    "aB3dF6hJ9kM2pQ5sT8vX1z" + "z1Xv8Ts5Qp2Mk9Jh6Fd3Ba",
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


def test_predictable_verifier_refused_mint_exchange_pending():
    for weak in PREDICTABLE:
        assert 43 <= len(weak) <= 128, weak
        assert verifier_or_none(weak) is None, weak
        with pytest.raises(ValueError):
            code_challenge_s256(weak)
        now = time.time()
        assert pending_record_or_none(
            {"verifier": weak, "created_at": now}, now) is None
    assert verifier_or_none(RFC_VERIFIER) == RFC_VERIFIER
    assert code_challenge_s256(RFC_VERIFIER) == \
        "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
    generated = generate_code_verifier()
    assert verifier_or_none(generated) == generated
    assert code_challenge_s256(generated)


def test_predictable_challenge_shape_refused():
    assert challenge_or_none("A" * 43) is None
    assert challenge_or_none(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPA") is None
    assert challenge_or_none(
        "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM") == \
        "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
