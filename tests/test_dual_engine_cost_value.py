"""Cost value judgement TS sole authority (dual342 A)."""
from __future__ import annotations

import src.dual_engine.cost_value_judgement as contract
from src.common.cost_value import (
    cost_timestamp_or_none, cost_tokens_or_none,
    cost_total_or_none)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_cost_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert cost_tokens_or_none(0) == 0
    assert cost_tokens_or_none(10 ** 12) == 10 ** 12
    assert cost_timestamp_or_none(0) == 0.0
    assert cost_timestamp_or_none(4102444800) == 4102444800.0
    assert cost_timestamp_or_none(1.5) == 1.5
    assert cost_total_or_none(0) == 0.0
    assert cost_total_or_none(1.5) == 1.5
    assert cost_total_or_none(1e308) == 1e308


def test_bad_cost_reads_none(monkeypatch):
    _resident(monkeypatch)
    for bad in (True, 1.0, 1.9, "100", -1, 10 ** 12 + 1,
                10 ** 400, NAN, INF, None, [1]):
        assert cost_tokens_or_none(bad) is None
    for bad in (True, "1", -1, 4102444800.5, 10 ** 400,
                NAN, INF, None, [1]):
        assert cost_timestamp_or_none(bad) is None
    for bad in (True, "1.5", -1, -0.5, 10 ** 400,
                NAN, INF, None, [1]):
        assert cost_total_or_none(bad) is None


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never read within budget / free when the core is down.
    assert cost_tokens_or_none(5) is None
    assert cost_timestamp_or_none(5) is None
    assert cost_total_or_none(5) is None
