"""Date-shape judgement sole authority is the TS core
(dual204 A): src/common/date_parse.py judges through
sidecar/src/date-shape-judgement.ts via the resident
test transport injected in conftest; only typed facts
(value kind, character-class skeleton of the stripped
text) cross IPC -- the date text itself never does --
and a core outage fails closed. dateutil parsing and
UTC conversion stay local.
"""
from __future__ import annotations

from datetime import datetime

import pytest

import src.dual_engine.date_shape_judgement as contract
from src.common.date_parse import parse_date_string


def test_yearfirst_and_dayfirst_shapes():
    assert parse_date_string("2026-01-02") == datetime(2026, 1, 2)
    assert parse_date_string("20260102") == datetime(2026, 1, 2)
    assert parse_date_string("January 2, 2026") == datetime(2026, 1, 2)
    assert parse_date_string("2nd January 2026") == datetime(2026, 1, 2)
    # Legacy slash contract: d/m/Y first.
    assert parse_date_string("01/02/2026") == datetime(2026, 2, 1)
    assert parse_date_string(" 2026-01-02T10:30:00Z ") == datetime(
        2026, 1, 2, 10, 30)
    assert parse_date_string(
        "2026-01-02 10:30 +05:30") == datetime(2026, 1, 2, 5, 0)


def test_incomplete_or_garbage_refused_verbatim():
    for bad in ("", "2026", "2026-01", "01/02/26", "tomorrow",
                "2026-01-02x", None, 42):
        with pytest.raises(ValueError, match="Could not parse date"):
            parse_date_string(bad)  # type: ignore[arg-type]


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_date_string("2026-01-02")
