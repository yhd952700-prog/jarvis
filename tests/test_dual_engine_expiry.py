"""Expiry judgement TS sole authority (dual323 A)."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import src.dual_engine.expiry_judgement as contract
from src.common.expiry import (
    epoch_expired,
    epoch_not_yet_valid,
    finite_epoch,
    finite_ttl,
    iso_expired,
)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_epoch_expired_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert epoch_expired(None) is False
    assert epoch_expired(100, now=100) is True
    assert epoch_expired(100.5, now=100) is False
    assert epoch_expired("100", now=200) is True
    assert epoch_expired(float("nan"), now=0) is True
    assert epoch_expired(float("inf"), now=0) is True
    assert epoch_expired(True, now=0) is True
    assert epoch_expired("bad", now=0) is True
    assert epoch_expired(0, now=100) is True


def test_not_yet_and_finite(monkeypatch):
    _resident(monkeypatch)
    assert epoch_not_yet_valid(None) is False
    assert epoch_not_yet_valid(0, now=100) is False
    assert epoch_not_yet_valid(False, now=100) is False
    assert epoch_not_yet_valid(110, now=100, leeway=5) is True
    assert epoch_not_yet_valid(105, now=100, leeway=5) is False
    assert epoch_not_yet_valid("bad", now=100) is True
    assert finite_epoch("1700000000.5") == 1700000000.5
    assert finite_epoch(float("nan")) is None
    assert finite_epoch(True) is None
    assert finite_ttl(60) == 60.0
    assert finite_ttl(math.inf) is None


def test_iso_expired_verdicts(monkeypatch):
    _resident(monkeypatch)
    now = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)
    assert iso_expired(None, now=now) is False
    assert iso_expired("  ", now=now) is False
    assert iso_expired("bad", now=now) is True
    assert iso_expired("2026-12-26T11:00:00", now=now) is True
    assert iso_expired("2026-12-26T11:00:00Z", now=now) is True
    # +08:00 wall 19:00 is 11:00 UTC: already expired.
    assert iso_expired("2026-12-26T19:00:00+08:00", now=now) is True
    assert iso_expired("2026-12-26T21:00:00+08:00", now=now) is False
    later = (now + timedelta(microseconds=1)).isoformat()
    assert iso_expired(later, now=now) is False
    assert iso_expired(123, now=now) is True


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never read as unexpired / valid without the core.
    assert epoch_expired(None) is True
    assert epoch_expired(9999999999, now=0) is True
    assert epoch_not_yet_valid(0, now=100) is True
    assert iso_expired(None) is True
    assert finite_epoch(100) is None
