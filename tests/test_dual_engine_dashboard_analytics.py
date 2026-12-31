"""Dual-engine dashboard analytics core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.dashboard_analytics import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.dashboard_analytics as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_clamp_and_breakdown_through_ts_core(ts_core):
    from src.dual_engine.dashboard_analytics import (
        judge_breakdown,
        judge_clamp_days,
        judge_timeseries,
    )

    assert judge_clamp_days(14) == 14
    assert judge_clamp_days(0) == 1
    assert judge_clamp_days(999) == 90
    assert judge_clamp_days("30") == 30
    with pytest.raises(ValueError, match="invalid literal"):
        judge_clamp_days("x")
    verdict = judge_timeseries(
        2,
        [
            {"bucket": 0, "event_type": "state_change", "outcome": "allow"},
            {"bucket": 0, "event_type": "login", "outcome": "allow"},
            {"bucket": 1, "event_type": "login", "outcome": "deny"},
        ],
        3,
        5,
    )
    assert verdict["buckets"][0] == {
        "total": 1, "allowed": 1, "denied": 0, "noise": 1}
    assert verdict["truncated"] is True
    breakdown = judge_breakdown(
        [("state_change:allow", 100), ("login:allow", 3.9),
         ("login:deny", "3"), ("logout", None)],
        106.7,
    )
    assert breakdown["items"][0] == {
        "type": "login", "outcome": "allow", "count": 3}
    assert breakdown["excluded_noise_events"] == 100
    assert breakdown["total_events"] == 106


def test_dashboard_adapter_uses_ts_core(ts_core, monkeypatch):
    import src.gateway.dashboard as dashboard
    import src.kernels.audit as audit

    monkeypatch.setattr(
        audit, "audit_stats",
        lambda: {"breakdown": {"state_change:allow": 9, "login:deny": 2},
                 "total_events": 11, "db_path": "/secret/path"})
    out = dashboard.event_breakdown()
    assert out["available"] is True
    assert out["items"] == [{"type": "login", "outcome": "deny", "count": 2}]
    assert out["excluded_noise_events"] == 9
    assert out["total_events"] == 11


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.dashboard_analytics as contract

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Boom())
    with pytest.raises(RuntimeError, match="sidecar down"):
        contract.judge_clamp_days(14)
