"""Callback value judgement TS sole authority (dual337 A)."""
from __future__ import annotations

import src.dual_engine.callback_value_judgement as contract
from src.common.callback_value import (
    epoch_or_zero, http_status_or_none, is_delivered_status)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_callback_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert epoch_or_zero(1700000000.5) == 1700000000.5
    assert epoch_or_zero(0) == 0.0
    assert epoch_or_zero(4102444800) == 4102444800.0
    assert http_status_or_none(200) == 200
    assert http_status_or_none(599) == 599
    assert is_delivered_status(204) is True
    assert is_delivered_status(299) is True


def test_bad_callback_refuses(monkeypatch):
    _resident(monkeypatch)
    for bad in (NAN, INF, -1.0, True, "123", None,
                4102444801, 10 ** 400, [1]):
        assert epoch_or_zero(bad) == 0.0
    for bad in (99, 600, True, 200.0, "200", None, 10 ** 30):
        assert http_status_or_none(bad) is None
    for bad in (100, 301, 302, 404, True, "200", None):
        assert is_delivered_status(bad) is False


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert epoch_or_zero(1700000000) == 0.0
    assert http_status_or_none(200) is None
    assert is_delivered_status(200) is False
