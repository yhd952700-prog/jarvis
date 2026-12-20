"""Dual-engine daily summary core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
from datetime import datetime, timezone

import pytest


def _oneshot():
    from src.dual_engine.daily_summary import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.daily_summary as contract
    import src.dual_engine.ops_overview as overview

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    # build_daily_summary also reads pending through the ops
    # overview inbox core; inject its one-shot transport too.
    monkeypatch.setattr(
        overview, "default_client", lambda: overview.oneshot_client())
    return client


def test_daily_summary_judges_through_ts_core(ts_core):
    from src.tasks.daily_summary import build_daily_summary

    ts = datetime(2026, 11, 22, 12, tzinfo=timezone.utc).timestamp()
    payload = build_daily_summary(
        "owner", day="2026-11-22",
        usage_rows=[
            {"actor": "bot-b", "created_at": "2026-11-22T09:00:00+00:00",
             "total_tokens": 300},
            {"actor": "bot-a", "created_at": "2026-11-22T10:00:00+00:00",
             "tokens_in": 100, "tokens_out": 50},
            {"actor": "bot-c", "created_at": "2026-11-21T10:00:00+00:00",
             "total_tokens": 999},
        ],
        audit_events=[
            {"timestamp": ts, "outcome": "success",
             "event_type": "access_allowed"},
            {"timestamp": ts, "outcome": "deny",
             "event_type": "access_denied"},
            {"timestamp": ts, "outcome": "success",
             "event_type": "state_change"},
        ],
        pending={"workflow": [{"id": "w1", "title": "W", "bot_id": "b"}],
                 "gate": [], "probation": []},
        blocked_events=[])
    assert payload["worked_bots"] == ["bot-a", "bot-b"]
    assert payload["jobs_done"] == ["access_allowed"]
    assert payload["outputs"] == 2
    assert payload["tokens_used"] == 450
    assert payload["blocked_or_tripped"] == ["access_denied"]
    assert payload["pending_count"] == 1
    assert "用量：450 个令牌" in payload["text"]
    assert "access_allowed" not in payload["text"]


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.daily_summary import DailySummaryRefusalError

    with pytest.raises(DailySummaryRefusalError):
        ts_core.call("build", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.daily_summary as contract
    from src.tasks.daily_summary import build_daily_summary

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        build_daily_summary(
            "owner", day="2026-11-22", usage_rows=[], audit_events=[],
            pending={}, blocked_events=[])
