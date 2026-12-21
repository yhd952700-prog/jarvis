"""Dual-engine ops activity core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.ops_activity import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.ops_activity as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


EVENTS = [
    {"principal_id": "bot-a", "actor": "other", "event_type": "task_done",
     "outcome": "success", "timestamp": 30, "correlation_id": "task-1"},
    {"principal_id": "", "actor": "bot-a", "event_type": "task_started",
     "outcome": "success", "timestamp": 10, "correlation_id": "task-2"},
    {"principal_id": None, "actor": None, "event_type": "state_change",
     "outcome": "success", "timestamp": 20, "correlation_id": "task-1"},
    {"principal_id": "bot-b", "actor": "bot-a", "event_type": "task_done",
     "outcome": "success", "timestamp": 5, "correlation_id": "task-1"},
]


def test_observe_judge_through_ts_core(ts_core, tmp_path):
    from src.ai import ops_console as ops

    store = ops.OpsStateStore(tmp_path / "ops.json")
    view = ops.observe_bot(
        "bot-a", pump_status={"pumps": {"bot-a": {"state": "running"}}},
        audit_events=EVENTS, store=store)
    assert view["state"] == "running"
    # bot-a principal + actor fallback; state_change and the
    # bot-b-principal event (actor shadowed) are excluded.
    assert [e["timestamp"] for e in view["recent_activity"]] == [30, 10]


def test_replay_judge_through_ts_core(ts_core):
    from src.ai import ops_console as ops

    view = ops.replay_task("task-1", audit_events=EVENTS)
    assert view["count"] == 3
    # Sorted by timestamp (5, 10, 20, 30); task-2 filtered after
    # the sort, so step numbers keep sorted positions 1, 3, 4.
    assert [s["step"] for s in view["steps"]] == [1, 3, 4]
    assert [s["timestamp"] for s in view["steps"]] == [5, 20, 30]


def test_replay_conversion_error_propagates(ts_core):
    from src.ai import ops_console as ops

    bad = [dict(EVENTS[0], timestamp="nope")]
    with pytest.raises(ValueError, match="conversion failed"):
        ops.replay_task("task-1", audit_events=bad)
    # Falsy timestamps never convert and sort as 0.
    ok = ops.replay_task(
        "task-1", audit_events=[dict(EVENTS[0], timestamp=None)])
    assert ok["count"] == 1


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.ops_activity import OpsActivityRefusalError

    with pytest.raises(OpsActivityRefusalError):
        ts_core.call("observe", "global_legacy",
                     {"space_id": "other-space", "events": []})


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.ops_activity as contract
    from src.ai import ops_console as ops

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    store = ops.OpsStateStore(tmp_path / "ops.json")
    with pytest.raises(RuntimeError):
        ops.observe_bot("bot-a", pump_status={"pumps": {}},
                        audit_events=EVENTS, store=store)
    with pytest.raises(RuntimeError):
        ops.replay_task("task-1", audit_events=EVENTS)
