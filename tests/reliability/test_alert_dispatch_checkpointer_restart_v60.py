"""I/J v60: alert_push bare dispatch threads + checkpointer restart
spawning a second verifier while the old tick is hung.

Probe before fix: stop(timeout) on a hung tick cleared the thread
handle (running=False), restart spawned a rival, concurrent tick
peak = 2 on the same store. alert_push circuit dispatch created one
bare daemon thread per event with no admission cap.
"""
import threading
import time

from src.reliability import checkpointer as cp
from src.tasks import alert_push


class _HungStore:
    def __init__(self):
        self.release = threading.Event()
        self.lock = threading.Lock()
        self.conc = 0
        self.peak = 0
        self.entered = 0

    def verify_incremental(self, max_events=None):
        with self.lock:
            self.conc += 1
            self.peak = max(self.peak, self.conc)
            self.entered += 1
        self.release.wait(10)
        with self.lock:
            self.conc -= 1
        return {"segment_verified": True, "events_checked": 0}

    def verification_coverage(self):
        return {"uncovered_events": 0, "invalid_checkpoint_count": 0,
                "rooted_at_genesis": True, "checkpoint_count": 1}


def _wait(pred, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.01)
    return pred()


def test_restart_while_tick_hung_never_double_verifier():
    store = _HungStore()
    v = cp.BackgroundVerifier(lambda: store, incremental_interval_sec=0.05)
    assert v.start() is True
    assert _wait(lambda: store.entered == 1)
    v.stop(timeout=0.2)  # tick hung: stop times out
    assert v.running is True  # handle kept, not fake-stopped
    assert v.start() is False  # restart cancels stop, no rival
    time.sleep(0.3)
    assert store.entered == 1
    assert store.peak == 1
    store.release.set()
    assert _wait(lambda: store.entered >= 2)  # same verifier resumed
    assert store.peak == 1
    v.stop(timeout=5)
    assert v.running is False


def test_global_restart_after_hung_stop_single_worker():
    store = _HungStore()
    w1 = cp.start_background_verifier(
        lambda: store, incremental_interval_sec=0.05)
    try:
        assert _wait(lambda: store.entered == 1)
        cp.stop_background_verifier(timeout=0.2)
        assert cp.get_background_verifier() is w1  # handle retained
        w2 = cp.start_background_verifier(
            lambda: store, incremental_interval_sec=0.05)
        assert w2 is w1
        time.sleep(0.3)
        assert store.entered == 1
        assert store.peak == 1
    finally:
        store.release.set()
        cp.stop_background_verifier(timeout=5)
    assert cp.get_background_verifier() is None


def test_alert_dispatch_bounded_and_slot_released(monkeypatch):
    monkeypatch.setenv("JARVIS_ALERT_PUSH_MAX_IN_FLIGHT", "2")
    gate = threading.Event()
    ran = []
    assert alert_push._dispatch_alert(lambda: (gate.wait(10), ran.append(1)))
    assert alert_push._dispatch_alert(lambda: (gate.wait(10), ran.append(2)))
    assert _wait(lambda: alert_push._DISPATCH_IN_FLIGHT == 2)
    assert alert_push._dispatch_alert(lambda: ran.append(3)) is False
    gate.set()
    assert _wait(lambda: alert_push._DISPATCH_IN_FLIGHT == 0)
    assert sorted(ran) == [1, 2]  # dropped fn never ran
    assert alert_push._dispatch_alert(lambda: ran.append(4)) is True
    assert _wait(lambda: 4 in ran)


def test_alert_dispatch_env_clamp_and_garbage(monkeypatch):
    monkeypatch.setenv("JARVIS_ALERT_PUSH_MAX_IN_FLIGHT", "garbage")
    assert alert_push._alert_dispatch_max_in_flight() == 8
    monkeypatch.setenv("JARVIS_ALERT_PUSH_MAX_IN_FLIGHT", "99999")
    assert alert_push._alert_dispatch_max_in_flight() == 256
    monkeypatch.setenv("JARVIS_ALERT_PUSH_MAX_IN_FLIGHT", "0")
    assert alert_push._alert_dispatch_max_in_flight() == 1
