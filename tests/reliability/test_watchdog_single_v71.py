"""I/J v71: memory_watchdog / disk_pressure single-instance.

Probe-measured before the fix: 20 concurrent MemoryWatchdog.start()
calls ran two check_once bodies concurrently (peak 2); a probe hung
past the stop join made start() vanish (no respawn after release);
a fresh DiskPressureMonitor started beside the hung old singleton
(peak 2). Root cause: check-then-act spawn on a shared stop event
with no lifecycle lock and no cross-instance registry.
"""
import threading
import time

import pytest


def _wait(pred, timeout=3.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.01)
    return pred()


class _Peak:
    def __init__(self):
        self.lock = threading.Lock()
        self.cur = 0
        self.peak = 0
        self.calls = 0
        self.gate = threading.Event()
        self.gate.set()

    def run(self):
        with self.lock:
            self.cur += 1
            self.peak = max(self.peak, self.cur)
            self.calls += 1
        self.gate.wait(5)
        with self.lock:
            self.cur -= 1


def _memory(peak):
    from src.gateway.memory_watchdog import MemoryWatchdog

    def rss():
        peak.run()
        return 0

    return MemoryWatchdog(interval_s=0.1, rss_fn=rss)


def test_memory_concurrent_start_single():
    peak = _Peak()
    peak.gate.clear()
    w = _memory(peak)
    threads = [threading.Thread(target=w.start) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    try:
        assert _wait(lambda: peak.calls >= 1)
        time.sleep(0.3)
        assert peak.peak == 1
    finally:
        peak.gate.set()
        w.stop()


def test_memory_hung_stop_start_pending_respawn():
    peak = _Peak()
    peak.gate.clear()
    w = _memory(peak)
    w.start()
    assert _wait(lambda: peak.calls == 1)
    w.stop()  # join times out, probe still hung
    assert w._thread.is_alive()
    w.start()  # pending, must not double-run
    time.sleep(0.2)
    assert peak.peak == 1
    assert peak.calls == 1
    peak.gate.set()
    try:
        assert _wait(lambda: peak.calls >= 2), "pending restart lost"
        assert peak.peak == 1
    finally:
        w.stop()


def test_memory_stop_cancels_pending():
    peak = _Peak()
    peak.gate.clear()
    w = _memory(peak)
    w.start()
    assert _wait(lambda: peak.calls == 1)
    w.stop()
    w.start()  # pending
    w.stop()  # cancels pending
    peak.gate.set()
    time.sleep(0.4)
    assert peak.calls == 1
    assert not w._thread.is_alive()


def test_disk_replacement_waits_for_hung_old():
    from src.common import disk_pressure as dp

    peak = _Peak()
    peak.gate.clear()
    old = dp.DiskPressureMonitor(interval_s=0.1, probe_fn=peak.run)
    dp.set_disk_monitor(old)
    old.start()
    assert _wait(lambda: peak.calls == 1)
    new = dp.DiskPressureMonitor(interval_s=0.1, probe_fn=peak.run)
    try:
        new.start()  # old still running: refused, not double
        time.sleep(0.2)
        assert peak.calls == 1
        assert peak.peak == 1
        dp.set_disk_monitor(new)  # stops old (join times out, hung)
        new.start()  # pending until old truly exits
        time.sleep(0.2)
        assert peak.calls == 1
        assert peak.peak == 1
        peak.gate.set()
        assert _wait(lambda: peak.calls >= 2), "replacement never ran"
        assert peak.peak == 1
    finally:
        peak.gate.set()
        dp.reset_disk_monitor()


def test_thread_start_failure_clears_handle(monkeypatch):
    peak = _Peak()
    w = _memory(peak)
    real_start = threading.Thread.start
    state = {"fail": True}

    def flaky(self):
        if state["fail"] and self.name == "memory-watchdog":
            state["fail"] = False
            raise RuntimeError("cannot start thread")
        return real_start(self)

    monkeypatch.setattr(threading.Thread, "start", flaky)
    with pytest.raises(RuntimeError):
        w.start()
    assert w._thread is None
    w.start()  # retry from clean registry
    try:
        assert _wait(lambda: peak.calls >= 1)
    finally:
        w.stop()


def test_tray_hung_stop_start_single():
    from src.desktop.tray_state import TrayStatePoller

    peak = _Peak()
    peak.gate.clear()
    poller = TrayStatePoller(
        base_url=lambda: "", token=lambda: "",
        on_snapshot=lambda snap: None, interval=0.5)
    poller.poll_once = lambda: peak.run() or {}
    poller.start()
    assert _wait(lambda: peak.calls == 1)
    poller.stop()  # hung poll, join bound 2s in mixin (1+1)
    poller.start()  # pending, no second poller
    time.sleep(0.2)
    assert peak.peak == 1
    assert peak.calls == 1
    peak.gate.set()
    try:
        assert _wait(lambda: peak.calls >= 2), "tray pending restart lost"
        assert peak.peak == 1
    finally:
        poller.stop()
