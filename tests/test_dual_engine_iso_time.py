"""ISO-time judgement sole authority is the TS core
(dual251 A): src/common/iso_time.py judges through
sidecar/src/iso-time-judgement.ts via the resident
test transport injected in conftest; only typed facts
cross IPC and a core outage fails closed.
"""
from __future__ import annotations

from datetime import UTC

import pytest

import src.dual_engine.iso_time_judgement as contract
from src.common.iso_time import (
    iso_order_key,
    parse_iso_datetime,
    parse_iso_or_none,
    parse_iso_utc_or_none,
)


def test_parse_accepts_and_rejects():
    parsed = parse_iso_datetime(" 2026-12-23T10:00:00Z ")
    assert parsed.tzinfo is not None
    assert parse_iso_datetime("2026-12-23T10:00:00").tzinfo is None
    with pytest.raises(TypeError):
        parse_iso_datetime(None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="empty"):
        parse_iso_datetime("   ")
    with pytest.raises(ValueError, match="."):
        parse_iso_datetime("2026/12/23")


def test_order_key_oldest_fallback():
    assert iso_order_key(None) == (0, 0.0)
    assert iso_order_key("") == (0, 0.0)
    assert iso_order_key("garbage") == (0, 0.0)
    naive = iso_order_key("2026-12-23T10:00:00")
    aware = iso_order_key("2026-12-23T10:00:00Z")
    assert naive == aware
    assert naive[0] == 1


def test_or_none_variants():
    assert parse_iso_or_none(None) is None
    assert parse_iso_or_none("") is None
    assert parse_iso_or_none("garbage") is None
    assert parse_iso_or_none("2026-12-23T10:00:00").tzinfo is None
    stamped = parse_iso_utc_or_none("2026-12-23T10:00:00")
    assert stamped.tzinfo is UTC
    assert parse_iso_utc_or_none(0) is None


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_iso_datetime("2026-12-23T10:00:00Z")
