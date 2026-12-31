"""Circuit value judgement TS sole authority (dual343 A)."""
from __future__ import annotations

import pytest

import src.dual_engine.circuit_value_judgement as contract
from src.common import circuit_value as cv

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_circuit_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert cv.threshold("fail_max", 1) == 1
    assert cv.threshold("fail_max", 1000) == 1000
    assert cv.reset_timeout(0.5) == 0.5
    assert cv.reset_timeout(86400) == 86400.0
    assert cv.count(5) == 5
    assert cv.count(10 ** 13) == 10 ** 12
    assert cv.count(10 ** 400) == 10 ** 12
    assert cv.restore_count("failure_count", 0) == 0
    assert cv.epoch("last_failure_time", 1.5) == 1.5
    assert cv.moment(0) == 0.0


def test_bad_circuit_refused_or_cleaned(monkeypatch):
    _resident(monkeypatch)
    for bad in (True, 1.0, "5", 0, 1001, -1, 10 ** 400,
                NAN, INF, None, [1]):
        with pytest.raises(ValueError):
            cv.threshold("fail_max", bad)
    for bad in (True, "5", 0, -1, 86400.5, 10 ** 400,
                NAN, INF, None, [1]):
        with pytest.raises(ValueError):
            cv.reset_timeout(bad)
    for bad in (True, 1.0, "5", -1, -(10 ** 400),
                NAN, INF, None, [1]):
        assert cv.count(bad) == 0
    for bad in (True, 1.0, "5", -1, 10 ** 12 + 1,
                NAN, None, [1]):
        with pytest.raises(ValueError):
            cv.restore_count("failure_count", bad)
    for bad in (True, "5", -1, -0.5, 10 ** 400,
                NAN, INF, None, [1]):
        with pytest.raises(ValueError):
            cv.epoch("last_failure_time", bad)
        assert cv.moment(bad) is None


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(ValueError):
        cv.threshold("fail_max", 5)
    with pytest.raises(ValueError):
        cv.reset_timeout(5)
    with pytest.raises(ValueError):
        cv.restore_count("failure_count", 5)
    with pytest.raises(ValueError):
        cv.epoch("last_failure_time", 5)
    assert cv.count(5) == 0
    assert cv.moment(5) is None
