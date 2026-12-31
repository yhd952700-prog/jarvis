"""V10 G7 (A8 + 303): endpoints the new LiveComputer component and the
OpsPage takeover buttons call — observe / replay payloads plus the
takeover/release state transitions behind the UI.

Backend behaviour itself is covered in tests/test_s34_ops_console.py;
these tests pin the exact shapes the frontend renders (observe fields,
fleet taken_over flag, replay read-only ordering) and the gateway
takeover -> observe -> release round trip the smoke test repeats live.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import ops_console as ops
from src.ai.ops_console import OpsStateStore


@pytest.fixture()
def store(tmp_path):
    return OpsStateStore(tmp_path / "ops.json")


def _client(store, root=True):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.ops_console import build_router

    viewer = (GoalViewer(principal="root", subtree=("root",), is_root=True) if root
              else GoalViewer(principal="bob", subtree=("bob",)))
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer, store=store))
    return TestClient(app, raise_server_exceptions=False)


def _events():
    ts = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc).timestamp()
    return [
        {"event_type": "task.start", "outcome": "started", "timestamp": ts,
         "correlation_id": "task-9", "principal_id": "bot-a"},
        {"event_type": "tool.call", "outcome": "success", "timestamp": ts + 2,
         "correlation_id": "task-9", "principal_id": "bot-a"},
        {"event_type": "task.done", "outcome": "success", "timestamp": ts + 5,
         "correlation_id": "task-9", "principal_id": "bot-a"},
    ]


# observe: the payload LiveComputer renders -----------------------------------

def test_observe_idle_bot_shape(store, monkeypatch):
    """Idle bot: observe reports live mode, no current item, not taken over,
    dispatch not blocked — the component renders '当前没有正在执行的任务'."""
    monkeypatch.setattr(ops, "_default_pump_status", lambda: {"pumps": {}, "counts": {"running": 0}})
    monkeypatch.setattr(ops, "_default_audit_events", lambda limit=200: [])
    client = _client(store)
    resp = client.get("/v1/ops/bots/bot-a/observe")
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "live" and body["bot_id"] == "bot-a"
    assert body["taken_over"] is False and body["dispatch_blocked"] is False
    assert body["current_item_id"] is None
    assert body["recent_activity"] == []


def test_observe_running_bot_carries_steps_and_current_item(store, monkeypatch):
    """Running bot: observe carries state, current item and recent activity
    steps — the rows the terminal view renders, newest first by audit order."""
    monkeypatch.setattr(
        ops, "_default_pump_status",
        lambda: {"pumps": {"bot-a": {"state": "running", "current_item_id": "task-9"}},
                 "counts": {"running": 1}})
    monkeypatch.setattr(ops, "_default_audit_events", lambda limit=200: _events())
    client = _client(store)
    body = client.get("/v1/ops/bots/bot-a/observe").json()
    assert body["state"] == "running"
    assert body["current_item_id"] == "task-9"
    assert [a["event_type"] for a in body["recent_activity"]] == [
        "task.start", "tool.call", "task.done"]
    assert body["recent_activity"][0]["correlation_id"] == "task-9"


# takeover / release round trip (303 UI) --------------------------------------

def test_takeover_observe_release_round_trip(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    monkeypatch.setattr(ops, "_default_bots", lambda: [{"bot_id": "bot-a", "name": "Bot A"}])
    client = _client(store)
    assert client.post("/v1/ops/bots/bot-a/takeover").status_code == 200
    observed = client.get("/v1/ops/bots/bot-a/observe").json()
    assert observed["taken_over"] is True and observed["dispatch_blocked"] is True
    fleet = client.get("/v1/ops/fleet").json()
    row = [b for b in fleet["bots"] if b["bot_id"] == "bot-a"]
    assert row and row[0]["taken_over"] is True
    assert client.post("/v1/ops/bots/bot-a/release").status_code == 200
    observed = client.get("/v1/ops/bots/bot-a/observe").json()
    assert observed["taken_over"] is False and observed["dispatch_blocked"] is False
    fleet = client.get("/v1/ops/fleet").json()
    row = [b for b in fleet["bots"] if b["bot_id"] == "bot-a"]
    assert row and row[0]["taken_over"] is False


def test_takeover_is_owner_only(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    assert _client(store, root=False).post("/v1/ops/bots/bot-a/takeover").status_code == 403
    assert _client(store, root=False).post("/v1/ops/bots/bot-a/release").status_code == 403
    assert _client(store, root=False).get("/v1/ops/bots/bot-a/observe").status_code == 403


def test_takeover_blocks_dispatch_at_store_level(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    ops.takeover_bot("bot-a", store=store)
    assert store.is_dispatch_blocked("bot-a") is True
    ops.release_bot("bot-a", store=store)
    assert store.is_dispatch_blocked("bot-a") is False


# replay: the read-only view the 回放 link points at ---------------------------

def test_replay_readonly_ordered_steps():
    view = ops.replay_task("task-9", audit_events=list(reversed(_events())))
    assert view["mode"] == "replay" and view["read_only"] is True
    assert view["task_id"] == "task-9"
    assert [s["step"] for s in view["steps"]] == [1, 2, 3]
    assert [s["event_type"] for s in view["steps"]] == [
        "task.start", "tool.call", "task.done"]


def test_replay_gateway_returns_steps(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    client = _client(store)
    resp = client.get("/v1/ops/replay/task-9")
    assert resp.status_code == 200
    assert resp.json()["read_only"] is True
