"""Task priority judgement sole authority is TS core (179A)."""
from __future__ import annotations

import math

import pytest

from src.common.task_priority import (
    effective_priority,
    normalize_priority,
    priority_sort_key,
)
from src.dual_engine import task_priority_judgement as contract

NOW = 1_800_000_000.0


def test_normalize_tiers_aliases_and_strict():
    assert normalize_priority("critical") == "critical"
    assert normalize_priority(" Urgent ") == "critical"
    assert normalize_priority("normal") == "medium"
    assert normalize_priority(None) is None
    assert normalize_priority(True) is None
    assert normalize_priority("bogus") is None
    assert normalize_priority(10) == "critical"
    assert normalize_priority(7) == "high"
    assert normalize_priority(5) == "medium"
    assert normalize_priority(0) == "low"
    assert normalize_priority(float("nan")) == "low"
    with pytest.raises(ValueError, match="别名 urgent/normal"):
        normalize_priority("bogus", strict=True)
    with pytest.raises(ValueError, match="未知优先级") as exc:
        normalize_priority(None, strict=True)
    assert "别名" not in str(exc.value)


def test_effective_aging():
    assert effective_priority("low", NOW, now=NOW) == "low"
    assert effective_priority("low", NOW - 14400, now=NOW) == "medium"
    assert effective_priority("low", NOW - 14399, now=NOW) == "low"
    assert effective_priority("low", NOW - 14400 * 30, now=NOW) == "critical"
    assert effective_priority("bogus", None, now=NOW) == "medium"
    assert effective_priority("high", 0, now=NOW) == "high"
    assert effective_priority("high", NOW + 9999, now=NOW) == "high"
    with pytest.raises(ValueError, match="cannot convert float NaN"):
        effective_priority("low", NOW, now=float("inf"))


def test_sort_key_shape():
    assert priority_sort_key("high", NOW, "b", now=NOW) == (-2, NOW, "b")
    key = priority_sort_key("low", None, "", now=NOW)
    assert key[0] == 0
    assert math.isinf(key[1])
    assert key[2] == ""
    assert priority_sort_key("urgent", NOW - 14400, "a", now=NOW)[0] == -3


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError):
        normalize_priority("low")
    with pytest.raises(RuntimeError):
        effective_priority("low", NOW, now=NOW)
    with pytest.raises(RuntimeError):
        priority_sort_key("low", NOW, "x", now=NOW)
