"""Pool bounds judgement TS sole authority (dual322 A)."""
from __future__ import annotations

import src.dual_engine.pool_bounds_judgement as contract
from src.common.pool_bounds import bounded_workers


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_value_clamps(monkeypatch):
    _resident(monkeypatch)
    assert bounded_workers(8) == 8
    assert bounded_workers(100000) == 32
    assert bounded_workers(-5) == 1
    assert bounded_workers(8, cap=4) == 4
    assert bounded_workers("12") == 12
    assert bounded_workers(7.9) == 7


def test_sentinel_and_malformed_fall_back(monkeypatch):
    _resident(monkeypatch)
    assert bounded_workers(None, default=4) == 4
    assert bounded_workers(0, default=4) == 4
    assert bounded_workers("bad", default=3) == 3
    assert bounded_workers(True, default=3) == 3
    assert bounded_workers(None, default=99, cap=8) == 8
    assert bounded_workers(None, default=0, cap=0) == 1


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never an unbounded count without the core.
    assert bounded_workers(100000) == 1
    assert bounded_workers(None, default=4) == 1
