"""PKCE verifier shape judgement sole authority is
the TS core (dual203 A): src/common/pkce.py judges
through sidecar/src/pkce-verifier-judgement.ts via
the resident test transport injected in conftest;
only typed facts (value kind, length, character
class counts, trailing-newline flag) cross IPC --
the verifier itself never does -- and a core outage
fails closed. Authlib S256 computation and verifier
generation stay local.
"""
from __future__ import annotations

import pytest

import src.dual_engine.pkce_verifier_judgement as contract
from src.common.pkce import code_challenge_s256, generate_code_verifier

# RFC 7636 Appendix B vector.
RFC_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
RFC_CHALLENGE = "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_rfc7636_vector_and_generated_verifier():
    assert code_challenge_s256(RFC_VERIFIER) == RFC_CHALLENGE
    generated = generate_code_verifier()
    assert len(generated) == 86  # token_urlsafe(64)
    assert code_challenge_s256(generated)


def test_shape_gate_bounds_and_charset():
    # pkce-check-d: weak/predictable verifiers refused
    for weak in ("A" * 43, "A" * 128, "Az09-._~" * 6):
        with pytest.raises(ValueError, match="RFC 7636"):
            code_challenge_s256(weak)
    # pkce-check-c: trailing newline refused, matching
    # the exchange face (verifier_or_none).
    with pytest.raises(ValueError, match="RFC 7636"):
        code_challenge_s256("A" * 43 + "\n")
    for bad in ("", "A" * 42, "A" * 129, "A" * 42 + "+",
                "A" * 43 + "\n\n", "A" * 43 + "\r",
                " " + "A" * 43, None, 42, b"A" * 43):
        with pytest.raises(ValueError, match="RFC 7636"):
            code_challenge_s256(bad)  # type: ignore[arg-type]


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        code_challenge_s256(RFC_VERIFIER)
