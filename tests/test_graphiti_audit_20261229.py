"""Graphiti audit guard: bi-temporal fact window judgement."""
from datetime import datetime, timedelta, timezone

from src.common.memory_temporal_value import (
    fact_may_inject_current,
    judged_temporal_fact,
)

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
D = timedelta(days=1)


def test_current_fact_true_and_believed():
    out = judged_temporal_fact(T0, None, T0 + D, None, T0 + 2 * D)
    assert out == {"true_at_moment": True, "believed_at_moment": True,
                   "current": True}
    assert fact_may_inject_current(T0, None, T0 + D, None, T0 + 2 * D)


def test_invalidated_fact_historical_not_current():
    # Fact stopped being true day 10, system learned/retired day 12:
    # invalidate-not-delete keeps history, never injects as current.
    out = judged_temporal_fact(T0, T0 + 10 * D, T0, T0 + 12 * D,
                               T0 + 20 * D)
    assert out["true_at_moment"] is False
    assert out["believed_at_moment"] is False
    assert out["current"] is False
    assert not fact_may_inject_current(
        T0, T0 + 10 * D, T0, T0 + 12 * D, T0 + 20 * D)
    # As-of day 5 it was both true and believed.
    past = judged_temporal_fact(T0, T0 + 10 * D, T0, T0 + 12 * D,
                                T0 + 5 * D)
    assert past["current"] is True


def test_two_clocks_differ():
    # True in world from day 0, only learned day 12 (backfill):
    # at day 5 true but not yet believed; never current then.
    out = judged_temporal_fact(T0, None, T0 + 12 * D, None, T0 + 5 * D)
    assert out["true_at_moment"] is True
    assert out["believed_at_moment"] is False
    assert out["current"] is False


def test_garbage_and_inverted_windows_never_current():
    assert judged_temporal_fact("2026-01-01", None, T0, None, T0) is None
    assert judged_temporal_fact(T0, None, T0, None, "now") is None
    assert judged_temporal_fact(T0, T0, T0, None, T0) is None
    assert judged_temporal_fact(T0, T0 - D, T0, None, T0) is None
    assert judged_temporal_fact(T0, None, T0, T0 - D, T0) is None
    assert judged_temporal_fact(None, None, T0, None, T0) is None
    assert judged_temporal_fact(T0, "never", T0, None, T0) is None
    assert not fact_may_inject_current(True, None, T0, None, T0)
