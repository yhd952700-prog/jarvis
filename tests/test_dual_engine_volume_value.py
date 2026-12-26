"""Volume value judgement TS sole authority (dual331 A)."""
from __future__ import annotations

import math
from decimal import Decimal

import src.dual_engine.volume_value_judgement as contract
from src.common.volume_value import (
    clamped_amplitude, rms_volume, volume_or_default)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_clamped_and_volume_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert clamped_amplitude(0.5) == 0.5
    assert clamped_amplitude(2.0) == 1.0
    assert clamped_amplitude(-2.0) == -1.0
    assert clamped_amplitude("0.25") == 0.25
    assert clamped_amplitude(Decimal("0.5")) == 0.5
    assert volume_or_default(0.8, 0.5) == 0.8
    assert volume_or_default(0, 0.5) == 0.0  # explicit mute kept
    assert volume_or_default(1.5, 0.5) == 0.5
    assert volume_or_default(-0.1, 0.5) == 0.5


def test_bad_volumes_land_on_default(monkeypatch):
    _resident(monkeypatch)
    for bad in (math.nan, math.inf, -math.inf, True, None, "x"):
        assert clamped_amplitude(bad) == 0.0
        assert clamped_amplitude(bad, default=0.25) == 0.25
        assert volume_or_default(bad, 0.5) == 0.5


def test_rms_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert rms_volume([]) == 0.0
    assert rms_volume([0.0, 0.0]) == 0.0
    assert rms_volume([1.0, -1.0]) == 1.0
    assert math.isclose(rms_volume([0.5] * 100), 0.5)
    # Corrupt chunk reads as silence, never loud.
    for bad in ([0.5, math.nan], [0.5, math.inf],
                [0.5, True], [0.5, None], [0.5, "x"]):
        assert rms_volume(bad) == 0.0
    # Huge/tiny amplitudes scale, never overflow/underflow.
    assert math.isclose(rms_volume([1e308, 1e308]), 1e308)
    assert math.isclose(rms_volume([1e-308, 1e-308]), 1e-308)


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a fabricated loudness without the core.
    assert clamped_amplitude(0.5, default=0.25) == 0.25
    assert volume_or_default(0.8, 0.5) == 0.5
    assert rms_volume([1.0, -1.0]) == 0.0
