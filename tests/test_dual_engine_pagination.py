"""Pagination judgement TS sole authority (dual324 A)."""
from __future__ import annotations

import math

import pytest

import src.dual_engine.pagination_judgement as contract
from src.common.pagination import (
    clamp_limit,
    clamp_offset,
    clamp_page,
    paginate,
)


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_clamp_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert clamp_page(9999, -5) == (500, 0)
    assert clamp_page(None, "x") == (50, 0)
    assert clamp_page(True, True) == (50, 0)
    assert clamp_page(math.inf, math.nan) == (50, 0)
    assert clamp_page(10, 10**30) == (10, 1_000_000)
    assert clamp_page(-5, -1) == (1, 0)
    assert clamp_limit("10", max_limit=8) == 8
    assert clamp_limit(3.7) == 3
    assert clamp_offset(" 10 ") == 10


def test_paginate_verdicts(monkeypatch):
    _resident(monkeypatch)
    r = paginate(list(range(120)), limit=50, offset=100)
    assert len(r["items"]) == 20 and not r["has_more"]
    assert r["next_offset"] is None and not r["truncated"]
    r = paginate([], limit=10, offset=0, total=100)
    assert r["has_more"] and r["next_offset"] == 10
    r = paginate([1, 2], limit=10, offset=0, total=-5)
    assert r["total"] == 2 and not r["has_more"]
    r = paginate(list(range(50)), limit=50, offset=50, total=120)
    assert r["has_more"] and r["next_offset"] == 100


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never an unbounded page without the core.
    assert clamp_limit(9999) == 1
    assert clamp_offset(9999) == 0
    assert clamp_page(9999, 9999) == (1, 0)
    with pytest.raises(RuntimeError):
        paginate([1, 2, 3], limit=2)
