"""patrol-check-b 20261228: notification failure never blocks restart,
tried_reports bounded, shadow bot ids deduped, evil pumps map safe."""
import asyncio

from src.ai.bot_patrol import run_patrol_once


class _Pump:
    space_id = None
    owner_account_id = None

    def __init__(self, tried=None):
        self.tried_reports = tried or []
        self.restarted = 0

    def status(self):
        return {"bot_id": "b1", "state": "stopped"}


class _Client:
    def call(self, method, space, params):
        if method == "assess_pump":
            return {"bot_id": "b1", "verdict": "stalled",
                    "reason": "loop_dead", "snapshot": "s",
                    "snapshot_since": 1000}
        if method == "goal_watch":
            return {"verdict": "overdue", "reason": "due"}
        return {"action": "restart", "recent_restarts": []}


def _run(tmp_path, name, **kw):
    async def restarter(pump):
        pump.restarted += 1

    base = dict(queue=object(), estop_fn=lambda: False,
                restarter=restarter, notifier=lambda *a, **k: {},
                anomaly_notifier=lambda *a, **k: {},
                probation_lookup=lambda b: "promoted", now=1000.0,
                state_path=tmp_path / name, client=_Client(), goals=[],
                radar_scan=lambda **k: {}, rss_poll=lambda **k: {},
                external_poll=lambda **k: {}, contract_poll=lambda **k: {})
    base.update(kw)
    return asyncio.run(run_patrol_once(**base))


def _boom(*a, **k):
    raise RuntimeError("notify down")


def test_anomaly_notify_failure_never_blocks_restart(tmp_path):
    pump = _Pump(tried=[{"item_id": "i1", "tried": ["a"]}])
    report = _run(tmp_path, "a.json", pumps={"b1": pump},
                  anomaly_notifier=_boom)
    assert pump.restarted == 1
    assert report["bots"][0]["action"] == "restarted"
    assert report["restarted"] == 1


def test_restart_notify_failure_keeps_restarted_verdict(tmp_path):
    pump = _Pump()
    report = _run(tmp_path, "b.json", pumps={"b1": pump}, notifier=_boom)
    assert pump.restarted == 1
    assert report["bots"][0]["verdict"] == "stalled"
    assert report["bots"][0]["action"] == "restarted"
    assert report["restarted"] == 1


def test_goal_notify_failure_keeps_flagged_verdict(tmp_path):
    report = _run(tmp_path, "c.json", pumps={}, notifier=_boom,
                  goals=[{"goal_id": "g1"}])
    assert report["goals"][0]["verdict"] == "overdue"
    assert report["goals"][0]["action"] == "notified"
    assert report["goals_flagged"] == 1


def test_tried_reports_bounded(tmp_path):
    calls = []
    pump = _Pump(tried=[{"item_id": f"i{i}", "tried": ["x" * 5000]}
                        for i in range(5000)])
    _run(tmp_path, "d.json", pumps={"b1": pump},
         anomaly_notifier=lambda *a, **k: calls.append(1))
    assert 0 < len(calls) <= 100


def test_shadow_duplicate_bot_ids_restart_once(tmp_path):
    first, second = _Pump(), _Pump()
    report = _run(tmp_path, "e.json",
                  pumps={"b1": first, "ｂ1": second})
    assert first.restarted + second.restarted == 1
    assert len(report["bots"]) == 1


def test_evil_pumps_map_never_crashes_round(tmp_path):
    class EvilDict(dict):
        def items(self):
            raise RuntimeError("evil items")

    report = _run(tmp_path, "f.json", pumps=EvilDict(b1=_Pump()))
    assert report["bots"] == []
    assert report["restarted"] == 0
