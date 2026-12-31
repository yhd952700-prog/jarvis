"""Price value judgement TS sole authority (dual338 A)."""
from __future__ import annotations

import src.dual_engine.price_value_judgement as contract
from src.common.price_value import (
    model_price_per_1m_or_none, provider_flat_price_or_none,
    token_price_or_none)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_price_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert token_price_or_none(0) == 0.0
    assert token_price_or_none(0.002) == 0.002
    assert model_price_per_1m_or_none(
        {"input_per_1m": 3, "output_per_1k": 0.015}) == 18.0
    assert model_price_per_1m_or_none(
        {"input_per_1m": 3, "input_per_1k": 0.003}) == 3.0
    assert model_price_per_1m_or_none(
        {"per_1k": 0.002, "cost_per_1k": -1}) == 2.0
    # provider flat table stays local, mock known-free
    assert provider_flat_price_or_none("mock") == 0.0
    assert provider_flat_price_or_none("nope") is None


def test_bad_price_refuses(monkeypatch):
    _resident(monkeypatch)
    for bad in (NAN, INF, -1.0, True, "0.002", None,
                10 ** 400, [1]):
        assert token_price_or_none(bad) is None
    for bad in (None, [], {}, {"input_per_1m": -1},
                {"input_per_1m": 3, "input_per_1k": NAN},
                {"input_per_1k": 1e308},
                {"cost_per_1k": "x"}):
        assert model_price_per_1m_or_none(bad) is None


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert token_price_or_none(0.002) is None
    assert model_price_per_1m_or_none(
        {"input_per_1m": 3}) is None
