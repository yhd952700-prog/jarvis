"""Delivery value judgement TS sole authority (dual335 A)."""
from __future__ import annotations

import src.dual_engine.delivery_value_judgement as contract
from src.common.delivery_value import (
    dedupe_channels, delivery_timeout_or_default,
    provider_receipt_ok, severity_name)

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_delivery_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert delivery_timeout_or_default(10) == 10.0
    assert delivery_timeout_or_default("30") == 30.0
    assert delivery_timeout_or_default(1e308) == 60.0
    assert severity_name(" high ") == "HIGH"
    assert severity_name("junk") == "UNKNOWN"
    assert provider_receipt_ok(
        {"sid": "SM1", "status": "sent"}) is True
    assert provider_receipt_ok(
        {"sid": "", "status": "sent"}) is False
    assert provider_receipt_ok(
        {"sid": "SM1", "status": "failed"}) is False
    assert dedupe_channels(["a", "b", "a"]) == ["a", "b"]


def test_bad_delivery_refuses(monkeypatch):
    _resident(monkeypatch)
    for bad in (NAN, INF, -1.0, 0, True, "junk", None):
        assert delivery_timeout_or_default(bad) == 5.0
    assert provider_receipt_ok(None) is False
    assert provider_receipt_ok({"status": "sent"}) is False


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert delivery_timeout_or_default(10) == 5.0
    assert severity_name("HIGH") == "UNKNOWN"
    assert provider_receipt_ok(
        {"sid": "SM1", "status": "sent"}) is False
    assert dedupe_channels(["a", "a"]) == ["a", "a"]
