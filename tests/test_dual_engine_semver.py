"""Strict semver + legacy-target judgement sole
authority is the TS core (dual209 A):
src/common/semver.py judges through
sidecar/src/semver-judgement.ts via the resident
test transport injected in conftest; only typed
facts (kind, truthiness/str probes, character-class
token skeleton) cross IPC -- the original text
never does -- and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.semver_judgement as contract
from src.common.semver import (
    SemverError,
    parse_semver,
    target_is_legacy,
)


def test_parse_strict_only():
    assert parse_semver("1.2.3") == (1, 2, 3)
    assert parse_semver(" 0.1.2\n") == (0, 1, 2)
    for text in ("01.2.3", "v1.2.3", "1.2", "1.2.3rc1",
                 "1!1.2.3", "1.2.3+local"):
        with pytest.raises(SemverError) as caught:
            parse_semver(text)
        assert str(caught.value) == (
            f"not MAJOR.MINOR.PATCH semver: {text!r}")
        assert caught.value.__cause__ is None
    with pytest.raises(SemverError) as caught:
        parse_semver("garbage")
    assert str(caught.value.__cause__) == (
        "Invalid version: 'garbage'")
    with pytest.raises(SemverError):
        parse_semver(123)  # type: ignore[arg-type]


def test_target_is_legacy():
    assert target_is_legacy("0.1.1", "0.1.2") is True
    assert target_is_legacy("0.1.2", "0.1.2") is False
    assert target_is_legacy("", "0.1.2") is True
    assert target_is_legacy(None, "0.1.2") is True
    assert target_is_legacy("garbage", "0.1.2") is True
    assert target_is_legacy("1.0.dev1", "1.0") is True
    assert target_is_legacy("1!0.1", "999.0") is False


def test_core_outage_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_semver("1.2.3")
    with pytest.raises(contract.SidecarUnavailableError):
        target_is_legacy("0.1.1", "0.1.2")
