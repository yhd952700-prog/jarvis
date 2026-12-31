"""Pitch value judgement TS sole authority (dual332 A)."""
from __future__ import annotations

import src.dual_engine.pitch_value_judgement as contract
from src.common.pitch_value import (
    midi_pitch_or_none, semitones_or_none,
    transposed_pitch_or_none)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_pitch_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert midi_pitch_or_none(0) == 0
    assert midi_pitch_or_none(127) == 127
    assert semitones_or_none(-127) == -127
    assert semitones_or_none(127) == 127
    assert transposed_pitch_or_none(60, 12) == 72


def test_bad_pitches_refuse(monkeypatch):
    _resident(monkeypatch)
    for bad in (-1, 128, 200, 10**30, True, False, 60.0,
                float("nan"), float("inf"), "60", None):
        assert midi_pitch_or_none(bad) is None
    for bad in (-128, 128, True, 1.5, float("nan"), "2", None):
        assert semitones_or_none(bad) is None
    assert transposed_pitch_or_none(60, 100) is None
    assert transposed_pitch_or_none(200, -100) is None
    assert transposed_pitch_or_none(60, True) is None


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a guessed pitch without the core.
    assert midi_pitch_or_none(60) is None
    assert semitones_or_none(2) is None
    assert transposed_pitch_or_none(60, 12) is None
