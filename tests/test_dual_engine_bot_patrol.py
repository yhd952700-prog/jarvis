"""Dual-engine bot patrol core: TS sole authority, fail closed."""
from __future__ import annotations

import asyncio
import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.bot_patrol import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def _status(**over):
    base = {
        "bot_id": "bot-1",
        "state": "running",
        "stop_reason": None,
        "resident": True,
        "started_at": 100.0,
        "tracked_goals": {"g1": "running"},
        "monthly_tokens_used": 10,
        "current_item_id": "i1",
        "deferred": 0,
    }
    base.update(over)
    return base


_QUEUE = {"queued": 0, "running": 1}


def test_assess_via_ts_core():
    from src.ai.bot_patrol import assess_pump

    client = _oneshot()
    dead = assess_pump(
        _status(state="idle", resident=False), _QUEUE,
        estop_active=False, bot_state={}, now=1000.0, client=client)
    assert dead == {"bot_id": "bot-1", "verdict": "stalled",
                    "reason": "loop_dead"}
    protected = assess_pump(
        _status(state="suspended"), _QUEUE,
        estop_active=False, bot_state={}, now=1000.0, client=client)
    assert protected["verdict"] == "protected"
    # Snapshot observation is written back to the Python-owned state
    # and the no-progress clock runs off it.
    bot_state: dict = {}
    first = assess_pump(
        _status(), _QUEUE, estop_active=False, bot_state=bot_state,
        now=1000.0, client=client)
    assert first["verdict"] == "ok"
    assert bot_state["snapshot_since"] == 1000.0
    assert len(bot_state["snapshot"]) == 16
    stalled = assess_pump(
        _status(), _QUEUE, estop_active=False, bot_state=bot_state,
        now=1901.0, client=client)
    assert stalled["reason"] == "no_progress"


def test_cross_space_claim_refused():
    from src.dual_engine.bot_patrol import BotPatrolRefusalError

    client = _oneshot()
    with pytest.raises(BotPatrolRefusalError) as caught:
        client.call(
            "assess_pump", "space-a",
            {"pump_status": _status(), "queue_status": _QUEUE,
             "estop_active": False, "bot_state": {}, "now": 1000.0,
             "stall_seconds": 900.0, "bot_space_id": "space-b"})
    assert caught.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed_no_restart(tmp_path):
    from src.ai.bot_patrol import BotPatrolUnavailable, assess_pump, run_patrol_once
    from src.dual_engine.bot_patrol import BotPatrolClient
    from src.dual_engine.computer import SidecarUnavailableError
    from src.gateway.a2a import DispatchQueue

    def dead(request):
        raise SidecarUnavailableError("sidecar down")

    client = BotPatrolClient(dead)
    with pytest.raises(BotPatrolUnavailable) as caught:
        assess_pump(
            _status(state="idle", resident=False), _QUEUE,
            estop_active=False, bot_state={}, now=1000.0, client=client)
    assert caught.value.code == "bot_patrol_unavailable"
    assert caught.value.status_code == 503

    restarted = []

    class FakePump:
        bot_id = "bot-1"
        tried_reports: list = []

        def status(self):
            return _status(state="idle", resident=False)

    async def restarter(pump):
        restarted.append(pump.bot_id)

    report = asyncio.run(run_patrol_once(
        pumps={"bot-1": FakePump()}, queue=DispatchQueue(),
        estop_fn=lambda: False, restarter=restarter,
        probation_lookup=lambda bot_id: "promoted",
        state_path=tmp_path / "patrol_state.json",
        notifier=lambda *a, **k: {"status": "sent"},
        anomaly_notifier=lambda *a, **k: {"status": "sent"},
        now=10000.0, client=client))
    # Fail closed: error entry, nothing restarted, no fabricated verdict.
    assert restarted == []
    assert report["restarted"] == 0
    assert report["bots"][0]["verdict"] == "error"
    assert report["bots"][0]["action"] == "none"


def test_python_judgement_deleted():
    text = (ROOT / "src/ai/bot_patrol.py").read_text(encoding="utf-8")
    for gone in ("def _has_pending_work", "def _progress_snapshot",
                 "def _recent_restarts", "TERMINAL_STOP_REASONS",
                 "TERMINAL_GOALS"):
        assert gone not in text
    assert "bot-patrol.ts" in text


def test_goal_watch_via_ts_core():
    from src.ai.bot_patrol import assess_goal

    client = _oneshot()
    now = 1_000_000.0
    assert assess_goal({"goal_id": "g1", "state": "completed", "due_at": 1.0},
                       now=now, client=client)["verdict"] == "terminal"
    assert assess_goal({"goal_id": "g2", "state": "running", "due_at": now - 5},
                       now=now, client=client)["verdict"] == "overdue"
    assert assess_goal({"goal_id": "g3", "state": "running",
                        "last_progress_at": now - 90000},
                       now=now, client=client)["verdict"] == "stalled"
    assert assess_goal({"goal_id": "g4", "state": "running",
                        "last_progress_at": now - 60},
                       now=now, client=client)["verdict"] == "ok"


def test_goal_watch_cross_space_refused():
    from src.dual_engine.bot_patrol import BotPatrolRefusalError

    client = _oneshot()
    with pytest.raises(BotPatrolRefusalError):
        client.call("goal_watch", "space-a",
                    {"state": "running", "now": 1.0, "space_id": "space-b"})
