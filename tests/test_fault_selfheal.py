"""故障自愈看护：真杀子进程 -> 有界自动拉起 -> 复探恢复。"""
from __future__ import annotations

import subprocess
import sys

from src.ai.ops_console import OpsStateStore
from src.reliability.self_heal import Component, SelfHealWatchdog


class _Child:
    def __init__(self):
        self.proc = None
        self.spawn()

    def spawn(self):
        self.proc = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"])
        return {"pid": self.proc.pid}

    def probe(self):
        alive = self.proc is not None and self.proc.poll() is None
        return {"state": "ok" if alive else "down",
                "detail": "alive" if alive else "dead",
                "pid": self.proc.pid if self.proc else None}

    def kill(self):
        self.proc.kill()
        self.proc.wait(timeout=10)

    def cleanup(self):
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=10)


def _watchdog(child, **kw):
    return SelfHealWatchdog(
        components=[Component("child", "child", child.probe,
                              restart=child.spawn)], **kw)


def test_real_kill_auto_restart_recovers(tmp_path):
    child = _Child()
    store = OpsStateStore(tmp_path / "ops.json")
    wd = _watchdog(child, record=store.record_self_heal)
    try:
        old_pid = child.proc.pid
        child.kill()
        comp = wd.check_once()["components"][0]
        assert comp["action"] == "restarted"
        assert comp["state"] == "ok"
        assert comp["pid"] != old_pid
        assert child.proc.poll() is None
        assert store.self_heal_count() == 1
        assert store.last_self_heal()["incidents"][0]["action"] == "restarted"
    finally:
        child.cleanup()


def test_estop_blocks_auto_restart():
    child = _Child()
    wd = _watchdog(child, estop_active=lambda: True)
    try:
        child.kill()
        comp = wd.check_once()["components"][0]
        assert comp["action"] == "blocked_estop"
        assert comp["state"] == "down"
    finally:
        child.cleanup()


def test_budget_exhausted_stops_restarting():
    child = _Child()
    now = [1000.0]
    wd = _watchdog(child, clock=lambda: now[0])
    try:
        for i in range(3):
            child.kill()
            comp = wd.check_once()["components"][0]
            assert comp["action"] == "restarted", i
            now[0] += 100.0
        child.kill()
        comp = wd.check_once()["components"][0]
        assert comp["action"] == "budget_exhausted"
        assert comp["state"] == "down"
    finally:
        child.cleanup()


def test_probe_failure_honest_unknown():
    def boom():
        raise RuntimeError("probe exploded")
    wd = SelfHealWatchdog(components=[Component("x", "X", boom)])
    report = wd.check_once()
    assert report["components"][0]["state"] == "unknown"
    assert report["overall"] == "degraded"


def test_healthy_no_incident_no_record(tmp_path):
    child = _Child()
    store = OpsStateStore(tmp_path / "ops.json")
    wd = _watchdog(child, record=store.record_self_heal)
    try:
        report = wd.check_once()
        assert report["overall"] == "ok"
        assert report["incidents"] == []
        assert store.self_heal_count() == 0
    finally:
        child.cleanup()
