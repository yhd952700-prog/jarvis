"""Speech value judgement TS sole authority (dual339 A)."""
from __future__ import annotations

import src.dual_engine.speech_value_judgement as contract
from src.common.speech_value import (
    chunk_seconds_or_default, num_speakers_or_none,
    segment_bounds_or_none, setting_seconds_or_default)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_speech_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert segment_bounds_or_none(0, 1.5) == (0.0, 1.5)
    assert segment_bounds_or_none(2, 2) == (2.0, 2.0)
    assert chunk_seconds_or_default(0.5) == 0.5
    assert chunk_seconds_or_default(10) == 10.0
    assert setting_seconds_or_default(
        250, default_ms=300, low_ms=0, high_ms=1000) == 0.25
    # finite setting clamps to the validated range
    assert setting_seconds_or_default(
        5000, default_ms=300, low_ms=0, high_ms=1000) == 1.0
    assert setting_seconds_or_default(
        -5, default_ms=300, low_ms=0, high_ms=1000) == 0.0
    assert num_speakers_or_none(-1) == -1
    assert num_speakers_or_none(64) == 64


def test_bad_speech_refuses_or_defaults(monkeypatch):
    _resident(monkeypatch)
    for start, end in ((NAN, 1), (0, INF), (-1, 1), (2, 1),
                       (True, 1), ("0", 1), (None, 1),
                       (0, 10 ** 400)):
        assert segment_bounds_or_none(start, end) is None
    for bad in (NAN, INF, 0, -1, 10.5, 0.001, True, "0.5",
                None, 10 ** 400, [1]):
        assert chunk_seconds_or_default(bad) == 0.1
    for bad in (NAN, INF, True, "250", None, [250]):
        assert setting_seconds_or_default(
            bad, default_ms=300, low_ms=0,
            high_ms=1000) == 0.3
    for bad in (0, 65, -2, True, 2.0, "2", None, 10 ** 400):
        assert num_speakers_or_none(bad) is None


def test_core_unavailable_fail_safe(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert segment_bounds_or_none(0, 1) is None
    assert num_speakers_or_none(2) is None
    assert chunk_seconds_or_default(0.5) == 0.1
    assert setting_seconds_or_default(
        250, default_ms=300, low_ms=0, high_ms=1000) == 0.3
