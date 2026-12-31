"""Rate value judgement TS sole authority (dual334 A)."""
from __future__ import annotations

import src.dual_engine.rate_value_judgement as contract
from src.common.rate_value import (
    rate_window_or_default, sample_rate_or_default)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_rate_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert rate_window_or_default(10, 60.0) == 10.0
    assert rate_window_or_default("30", 60.0) == 30.0
    assert rate_window_or_default(0.1, 60.0) == 0.1
    assert sample_rate_or_default(44100) == 44100
    assert sample_rate_or_default("24000") == 24000
    assert sample_rate_or_default(384000) == 384000


def test_bad_rates_refuse_to_default(monkeypatch):
    _resident(monkeypatch)
    for bad in (NAN, INF, -60.0, 0, 0.09, 86400.1,
                True, "junk", None):
        assert rate_window_or_default(bad, 60.0) == 60.0
    for bad in (0, -16000, 999, 384001, NAN, INF,
                True, "junk", None, 10 ** 12):
        assert sample_rate_or_default(bad) == 16000


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert rate_window_or_default(10, 60.0) == 60.0
    assert sample_rate_or_default(44100) == 16000
