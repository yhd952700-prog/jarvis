"""Global legacy claim-window judgement TS sole authority (dual315 A)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

import src.dual_engine.global_legacy_judgement as contract
from src.common.global_legacy import (
    LEGACY_CLAIM_WINDOW_DAYS,
    legacy_deadline,
    legacy_sql_visible_clause,
    legacy_visible,
)

T0 = datetime(2026, 12, 18, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _resident_core(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_window_mirror_matches_core():
    verdict = contract.judge("window", contract.GLOBAL_SPACE, {})
    assert verdict["window_days"] == LEGACY_CLAIM_WINDOW_DAYS == 30


def test_deadline_visible_cutoff():
    assert legacy_deadline(T0) == T0 + timedelta(days=30)
    assert legacy_deadline(None) is None
    assert legacy_deadline("not-a-date") is None
    assert legacy_visible("", T0, now=T0 + timedelta(days=30)) is True
    assert legacy_visible(
        "", T0, now=T0 + timedelta(days=30, microseconds=1)) is False
    assert legacy_visible("space-x", T0, now=T0 + timedelta(days=365))
    assert legacy_visible(None, None, now=T0) is True
    clause, params = legacy_sql_visible_clause(
        "space_id", "legacy_registered_at", now=T0)
    assert "space_id <> ''" in clause
    assert params == ((T0 - timedelta(days=30)).isoformat(),)


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        legacy_visible("", T0, now=T0)
    with pytest.raises(RuntimeError):
        legacy_deadline(T0)
