"""Checkpoint value judgement TS sole authority (dual345 A)."""
from __future__ import annotations

import src.dual_engine.checkpoint_value_judgement as contract
from src.common import checkpoint_value as cv

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_checkpoint_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert cv.positive_int_or_none(1, high=10) == 1
    assert cv.positive_int_or_none(10, high=10) == 10
    assert cv.count_or_zero(0) == 0
    assert cv.count_or_zero(10 ** 9) == 10 ** 9
    assert cv.count_clean_zero(None) is True
    assert cv.count_clean_zero(0) is True
    assert cv.lock_timeout_or_none(0) == 0.0
    assert cv.lock_timeout_or_none(604800) == 604800.0
    assert cv.estimate_seconds(1000000, 2) == 2.0
    assert cv.estimate_seconds(5, 0) == 0.0


def test_bad_checkpoint_refused_or_zero(monkeypatch):
    _resident(monkeypatch)
    for bad in (True, 5.0, 0, 11, -1, 10 ** 20,
                NAN, INF, None, [5], "5"):
        assert cv.positive_int_or_none(bad, high=10) is None
    for bad in (True, 5.0, -1, 10 ** 9 + 1, 10 ** 20,
                NAN, [5], "5"):
        assert cv.count_or_zero(bad) == 0
        assert cv.count_clean_zero(bad) is False
    assert cv.count_or_zero(None) == 0
    for bad in (True, "5", -1, 604801, 10 ** 400,
                NAN, INF, None, [5]):
        assert cv.lock_timeout_or_none(bad) is None
    for bad in (True, "2", -1, NAN, INF, None, [2]):
        assert cv.estimate_seconds(1000, bad) == 0.0


def test_payload_numbers(monkeypatch):
    _resident(monkeypatch)
    base = {"version": 1, "scope": "s", "interval": 5,
            "completed_count": 3,
            "completed_ids_sha256": "a" * 64,
            "last_id": None, "output_bytes": 10,
            "updated_at": "2026-12-26"}
    assert cv.checkpoint_payload_or_none(base, scope="s") is base
    for key, bad in (("version", True), ("version", 2),
                     ("completed_count", True),
                     ("completed_count", 5.0),
                     ("completed_count", -1),
                     ("output_bytes", True),
                     ("output_bytes", 2 ** 40 + 1)):
        payload = dict(base, **{key: bad})
        assert cv.checkpoint_payload_or_none(
            payload, scope="s") is None


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert cv.positive_int_or_none(5, high=10) is None
    assert cv.count_or_zero(5) == 0
    assert cv.count_clean_zero(0) is False
    assert cv.lock_timeout_or_none(5) is None
    assert cv.estimate_seconds(1000, 2) == 0.0
