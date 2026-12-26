"""TOTP shell judgement TS sole authority (dual319 A)."""
from __future__ import annotations

import pytest

import src.dual_engine.totp_judgement as contract
from src.common import totp_core

SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


@pytest.fixture(autouse=True)
def _resident_core(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_rfc_code_and_verify_window():
    code = totp_core.code_at_counter(SECRET, 1)
    assert code is not None and len(code) == 6
    assert totp_core.verify_code_at(SECRET, code, now=59) == 1
    spaced = f"{code[:3]} {code[3:]}"
    assert totp_core.verify_code_at(SECRET, spaced, now=59) == 1
    assert totp_core.verify_code_at(
        SECRET, "abc" + code + "xyz", now=59) is None
    assert totp_core.verify_code_at(
        SECRET, code, now=59, window=3) is None
    assert totp_core.verify_code_at(
        SECRET, code, now=59, window=True) is None


def test_secret_and_params_fail_closed():
    assert totp_core.valid_params(6, 30) is True
    assert totp_core.valid_params(True, 30) is False
    assert totp_core.valid_params(6, 301) is False
    assert totp_core.code_at_counter("JBSWY3DP", 1) is None
    assert totp_core.code_at_counter(
        SECRET[:16] + " " + SECRET[16:], 1) is None
    assert totp_core.code_at_counter(SECRET + "=======", 1) is None
    assert totp_core.code_at_counter(SECRET, -1) is None
    assert totp_core.code_at_counter(SECRET, 2**63) is None
    assert totp_core.code_at_counter(SECRET, True) is None
    assert totp_core.code_at_counter(
        SECRET.lower(), 1) == totp_core.code_at_counter(SECRET, 1)


def test_provisioning_uri_gate():
    uri = totp_core.provisioning_uri(SECRET, "user@example.com")
    assert uri.startswith("otpauth://totp/Jarvis:user%40example.com?")
    assert f"secret={SECRET}" in uri
    with pytest.raises(ValueError):
        totp_core.provisioning_uri("weak", "user")
    with pytest.raises(ValueError):
        totp_core.provisioning_uri(SECRET, "user", digits=5)
