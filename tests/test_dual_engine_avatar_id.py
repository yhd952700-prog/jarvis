"""Avatar-id judgement sole authority is the TS core
(dual263 A): src/avatar_state_adapters.py judges through
sidecar/src/avatar-id-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.avatar_state_adapters as adapters
import src.dual_engine.avatar_id_judgement as contract


def test_validate_verdicts():
    assert adapters.validate_avatar_id(None) == ""
    assert adapters.validate_avatar_id("") == ""
    assert adapters.validate_avatar_id("  custom  ") == "custom"
    assert adapters.validate_avatar_id("jarvis-family-01") == (
        "jarvis-family-01")
    assert adapters.validate_avatar_id(" jarvis-family-14 ") == (
        "jarvis-family-14")
    assert adapters.is_valid_avatar_id("jarvis-family-07") is True
    assert adapters.is_valid_avatar_id("jarvis-family-15") is False


def test_validate_rejects():
    with pytest.raises(ValueError, match="必须是字符串"):
        adapters.validate_avatar_id(7)
    with pytest.raises(ValueError, match="Jarvis 本体"):
        adapters.validate_avatar_id("jarvis-family-00")
    with pytest.raises(ValueError, match="只认 jarvis-family-01"):
        adapters.validate_avatar_id("CUSTOM")
    with pytest.raises(ValueError, match="收到的是：jarvis-family-1"):
        adapters.validate_avatar_id("jarvis-family-1")


def test_probe_errors_propagate():
    class _EvilStr(str):
        def strip(self, *args):
            raise RuntimeError("strip boom")

    with pytest.raises(RuntimeError, match="strip boom"):
        adapters.validate_avatar_id(_EvilStr("custom"))
    # is_valid only swallows ValueError, never probe errors.
    with pytest.raises(RuntimeError, match="strip boom"):
        adapters.is_valid_avatar_id(_EvilStr("custom"))


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        adapters.validate_avatar_id("custom")
    with pytest.raises(contract.SidecarUnavailableError):
        adapters.is_valid_avatar_id("custom")
