"""CSV-guard judgement sole authority is the TS core
(dual202 A): src/common/csv_guard.py judges through
sidecar/src/csv-guard-judgement.ts via the resident
test transport injected in conftest; only typed facts
(value kind, leading code point) cross IPC -- cell text
never does -- and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.csv_guard_judgement as contract
from src.common.csv_guard import csv_safe_cell


def test_dangerous_prefixes_neutralised():
    for value in ("=2+2", "+cmd", "-cmd", "@SUM(A1)", "\t=x", "\r=x"):
        assert csv_safe_cell(value) == "'" + value


def test_safe_values_pass_through():
    for value in ("", "hello", " =x", "'=x", "/x", ":x", "值", "\n=x"):
        assert csv_safe_cell(value) == value
    for value in (None, 0, 1, -1, 1.5, True, b"=x", ["=x"]):
        assert csv_safe_cell(value) is value


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        csv_safe_cell("hello")
