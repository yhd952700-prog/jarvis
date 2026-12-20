"""Dual-engine ops overview core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
from datetime import date, datetime, timezone

import pytest


def _oneshot():
    from src.dual_engine.ops_overview import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.ops_overview as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_layer0_and_inbox_judge_through_ts_core(ts_core):
    from src.ai import ops_console as ops

    ts = datetime(2026, 11, 22, 12, tzinfo=timezone.utc).timestamp()
    payload = ops.layer0(
        pump_status={"counts": {"running": 3}},
        usage_rows=[
            {"created_at": "2026-11-22T09:00:00+00:00", "total_tokens": 300},
            {"created_at": "2026-11-22T09:00:00+00:00", "tokens_in": 100, "tokens_out": 50},
            {"created_at": "2026-11-21T09:00:00+00:00", "total_tokens": 999},
        ],
        pending={"workflow": [{}], "gate": [{}], "probation": [{}, {}]},
        audit_events=[
            {"timestamp": ts, "outcome": "success", "event_type": "task"},
            {"timestamp": ts, "outcome": "success",
             "event_type": "state_change"},
        ],
        day=date(2026, 11, 22))
    assert payload == {"running_bots": 3, "today_outputs": 1,
                       "today_tokens": 450, "pending_approvals": 2}

    view = ops.inbox_view(pending={
        "workflow": [{"id": "w1", "title": "W", "bot_id": "b1"},
                     {"id": "w1", "title": "dup", "bot_id": "b1"}],
        "gate": [{"id": "g1", "title": "G", "bot_id": "b2"}],
        "probation": [{"id": "g1", "title": "P", "bot_id": "b2"},
                      {"id": "p1", "title": "P1", "bot_id": "b3"}],
    })
    assert [i["id"] for i in view["items"]] == ["w1", "g1", "p1"]
    assert view["count"] == 3 and view["read_only"] is True


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.ops_overview import OpsOverviewRefusalError

    with pytest.raises(OpsOverviewRefusalError):
        ts_core.call("layer0", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.ops_overview as contract
    from src.ai import ops_console as ops

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        ops.inbox_view(pending={"workflow": [], "gate": [], "probation": []})
