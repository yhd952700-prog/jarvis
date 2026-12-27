"""Monitor-check 续批 c guards: bot-patrol monitoring residual.

Assess/goal verdict shapes, goal-watch counts, tampered patrol
state and the run report must fail closed: garbage never rides
repr/secret, never crashes the round, never fakes a verdict.
"""
import asyncio
import json

import pytest

from src.ai import bot_patrol as bp

SECRET = {"api_key": "SECRET123"}


class Fake:
    def __init__(self, out):
        self.out = out
        self.calls = []

    def call(self, method, space, params):
        self.calls.append((method, space, params))
        return self.out(method) if callable(self.out) else self.out


def test_assess_pump_garbage_in_and_out():
    fake = Fake({"bot_id": SECRET, "verdict": SECRET, "reason": SECRET,
                 "snapshot": SECRET, "snapshot_since": "x"})
    bot_state = {}
    out = bp.assess_pump({}, {}, estop_active="false", bot_state=bot_state,
                         now=100, client=fake)
    assert out == {"bot_id": "", "verdict": "", "reason": ""}
    assert bot_state == {}
    # "false" is not an estop; garbage never reaches the core as True
    assert fake.calls[0][2]["estop_active"] is False
    for kw in ({"now": float("nan")}, {"now": "x"}, {"now": True},
               {"now": 1, "stall_seconds": float("inf")},
               {"now": 1, "stall_seconds": "x"}):
        with pytest.raises((ValueError, bp.BotPatrolUnavailable)):
            bp.assess_pump({}, {}, estop_active=False, bot_state={},
                           client=Fake({"verdict": "ok"}), **kw)
    with pytest.raises((ValueError, bp.BotPatrolUnavailable)):
        bp.assess_pump({}, {}, estop_active=False, bot_state=[],
                       now=1, client=Fake({"verdict": "ok"}))
    # legitimate verdict/snapshot still pass through judged
    bot_state = {}
    out = bp.assess_pump({}, {}, estop_active=True, bot_state=bot_state,
                         now=100, client=Fake(
                             {"bot_id": "b1", "verdict": "stalled",
                              "reason": "no_progress", "snapshot": "abc123",
                              "snapshot_since": 90.0}))
    assert out["verdict"] == "stalled" and bot_state["snapshot"] == "abc123"
    assert bot_state["snapshot_since"] == 90.0


def test_assess_goal_garbage():
    fake = Fake({"verdict": SECRET, "reason": SECRET})
    out = bp.assess_goal({"id": SECRET, "state": SECRET, "due_at": True,
                          "created_at": float("inf")}, now=10, client=fake)
    assert out == {"goal_id": "", "verdict": "", "reason": ""}
    params = fake.calls[0][2]
    assert params["state"] == "" and params["due_at"] is None
    assert params["created_at"] is None
    with pytest.raises((ValueError, bp.BotPatrolUnavailable)):
        bp.assess_goal("abc", now=10, client=Fake({"verdict": "ok"}))
    out = bp.assess_goal({"id": "g1", "state": "active", "due_at": 5},
                         now=10, client=Fake({"verdict": "overdue",
                                              "reason": "due"}))
    assert out == {"goal_id": "g1", "verdict": "overdue", "reason": "due"}


def test_goal_watch_counts_garbage_containers():
    fake = Fake({"verdict": "ok"})
    assert bp.goal_watch_counts("abc", now=10, client=fake)["total"] == 0
    counts = bp.goal_watch_counts({"a": {"id": "a"}, "b": "junk"},
                                  now=10, client=fake)
    assert counts["total"] == 1 and counts["ok"] == 1


def test_patrol_state_tampered_rows_cleaned(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"bots": [1, 2], "x": SECRET}))
    assert bp.patrol_state(path) == {"bots": {}}
    path.write_text(json.dumps({"bots": {
        "b1": "junk",
        "b2": {"snapshot": SECRET, "snapshot_since": "x",
               "restarts": "x", "escalated_window": SECRET,
               "extra": SECRET},
        "b3": {"snapshot": "abc", "snapshot_since": 5,
               "restarts": [1, "x", True], "escalated_window": 7},
    }}))
    state = bp.patrol_state(path)
    assert "SECRET123" not in json.dumps(state)
    assert state["bots"]["b1"] == {}
    assert state["bots"]["b3"]["snapshot"] == "abc"
    assert state["bots"]["b3"]["restarts"] == [1.0]


def test_core_exception_text_never_rides():
    from src.dual_engine.computer import ComputerContractError

    class Bad:
        def call(self, method, space, params):
            raise ComputerContractError("boom SECRET123")

    with pytest.raises(bp.BotPatrolUnavailable) as exc:
        bp.assess_pump({}, {}, estop_active=False, bot_state={}, now=1,
                       client=Bad())
    assert "SECRET123" not in str(exc.value)


def test_run_patrol_tampered_state_and_reports(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"bots": [1]}))
    notes = []

    class Pump:
        space_id = None
        owner_account_id = SECRET
        tried_reports = "junk"

        def status(self):
            return {"state": "running"}

    def fake_out(method):
        if method == "assess_pump":
            return {"bot_id": "b1", "verdict": "stalled", "reason": "x"}
        return {"action": SECRET}

    report = asyncio.run(bp.run_patrol_once(
        pumps={"b1": Pump()}, queue=object(), estop_fn=lambda: False,
        restarter=lambda p: None,
        notifier=lambda *a, **k: notes.append((a, k)),
        anomaly_notifier=lambda *a, **k: notes.append((a, k)),
        probation_lookup=lambda b: SECRET, now=100, state_path=path,
        client=Fake(fake_out),
        goals=[{"id": SECRET, "owner": SECRET}],
        radar_scan=lambda **k: {}, rss_poll=lambda **k: {},
        external_poll=lambda **k: {}, contract_poll=lambda **k: {}))
    # tampered state no longer errors every bot; unknown guard
    # action is an error entry without the secret repr
    assert report["bots"][0]["verdict"] == "error"
    assert "SECRET123" not in json.dumps(report)
    assert "SECRET123" not in json.dumps(notes)
    assert report["goals"][0]["goal_id"] == ""
