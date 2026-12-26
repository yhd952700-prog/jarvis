"""Timbre value judgement TS sole authority (dual333 A)."""
from __future__ import annotations

import src.dual_engine.timbre_value_judgement as contract
from src.common.timbre_value import (
    cloud_voice_or_default, program_or_none,
    voice_name_or_default)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_timbre_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert cloud_voice_or_default(" nova ", "echo") == "nova"
    assert cloud_voice_or_default("zm_010", "echo") == "echo"
    assert cloud_voice_or_default("", "") == "alloy"
    assert voice_name_or_default(" zm_010 ", "zf_001") == "zm_010"
    assert program_or_none(0) == 0
    assert program_or_none(127) == 127


def test_bad_timbres_refuse(monkeypatch):
    _resident(monkeypatch)
    for bad in ("", "   ", "junk", None, True, 123,
                float("nan"), float("inf")):
        assert cloud_voice_or_default(bad, bad) == "alloy"
    # Well-formed unknown local names pass (engine owns table).
    assert voice_name_or_default("junk", "zf_001") == "junk"
    for bad in ("", "   ", None, True, 123,
                float("nan"), float("inf")):
        assert voice_name_or_default(bad, "zf_001") == "zf_001"
    for bad in (-1, 128, 10**30, True, False, 5.0,
                float("nan"), float("inf"), "5", None):
        assert program_or_none(bad) is None


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a guessed timbre without the core.
    assert cloud_voice_or_default("nova", "echo") == "alloy"
    assert voice_name_or_default("zm_010", "zf_001") == "zf_001"
    assert program_or_none(5) is None
