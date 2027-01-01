"""v70: claim sweeper stop/start must never sweep twice at once.

Probe before fix: a sweep blocked past stop()'s join, the handle
was cleared and start() cleared the shared stop event, so a second
sweeper swept the same DB beside the first (peak concurrent 2).
"""
import threading
import time

from src.permission_center import claim_sweeper as cs
from src.permission_center.claim_sweeper import ClaimSweeper


class _Store:
    def __init__(self, db_path="db-a"):
        self.db_path = db_path

    def count_expired_finalized(self):
        return 0


class _Svc:
    def __init__(self, db_path="db-a", block_first=True):
        self.store = _Store(db_path)
        self.entered = threading.Event()
        self.release = threading.Event()
        self.lock = threading.Lock()
        self.cur = 0
        self.peak = 0
        self.calls = 0
        self.block_first = block_first

    def reconcile_expired_claims(self, limit):
        with self.lock:
            self.calls += 1
            first = self.calls == 1
            self.cur += 1
            self.peak = max(self.peak, self.cur)
        self.entered.set()
        if first and self.block_first:
            self.release.wait(10)
        with self.lock:
            self.cur -= 1
        return []

    def purge_terminal_claims(self, **kw):
        return []

    def purge_audit_events(self, **kw):
        return {"purged": [], "over_cap": 0}


def _wait(pred, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(0.01)
    return pred()


def test_restart_while_stopping_never_double_sweeps():
    svc = _Svc()
    sw = ClaimSweeper(svc, interval_seconds=0.05)
    assert sw.start() is True
    assert svc.entered.wait(3)
    sw.stop(timeout=0.1)
    assert sw.running is False
    assert sw.thread_alive is True
    assert sw.start() is False  # pending, not a second sweeper
    time.sleep(0.2)
    assert svc.peak == 1
    svc.release.set()
    assert _wait(lambda: sw.running)
    assert svc.peak == 1
    sw.stop(timeout=3)


def test_concurrent_start_single_sweeper():
    svc = _Svc(block_first=False)
    sw = ClaimSweeper(svc, interval_seconds=0.05)
    results = []
    threads = [threading.Thread(target=lambda: results.append(sw.start()))
               for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(3)
    assert results.count(True) == 1
    assert svc.entered.wait(3)
    sw.stop(timeout=3)
    assert sw.thread_alive is False


def test_stop_cancels_pending_restart():
    svc = _Svc()
    sw = ClaimSweeper(svc, interval_seconds=0.05)
    assert sw.start() is True
    assert svc.entered.wait(3)
    sw.stop(timeout=0.1)
    assert sw.start() is False
    sw.stop(timeout=0.1)  # cancels the pending restart
    svc.release.set()
    assert _wait(lambda: not sw.thread_alive)
    time.sleep(0.2)
    assert sw.running is False
    assert svc.calls == 1


def test_thread_start_failure_retryable(monkeypatch):
    svc = _Svc(block_first=False)
    sw = ClaimSweeper(svc, interval_seconds=0.05)
    real_thread = threading.Thread

    class Boom:
        def __init__(self, *a, **kw):
            pass

        def start(self):
            raise RuntimeError("no threads")

        def is_alive(self):
            return False

    monkeypatch.setattr(cs.threading, "Thread", Boom)
    assert sw.start() is False
    assert sw.thread_alive is False
    monkeypatch.setattr(cs.threading, "Thread", real_thread)
    assert sw.start() is True
    assert svc.entered.wait(3)
    sw.stop(timeout=3)


def test_global_stop_hung_then_start_same_db_no_second():
    cs.stop_claim_sweeper()
    svc = _Svc("db-a")
    try:
        first = cs.start_claim_sweeper(svc)
        assert first is not None
        assert svc.entered.wait(3)
        cs.stop_claim_sweeper()
        assert first.thread_alive is True
        again = cs.start_claim_sweeper(svc)
        assert again is first
        time.sleep(0.2)
        assert svc.peak == 1
        svc.release.set()
        assert _wait(lambda: first.running)
        assert svc.peak == 1
    finally:
        svc.release.set()
        cs.stop_claim_sweeper()


def test_global_path_change_hung_waits_then_replaces():
    cs.stop_claim_sweeper()
    old = _Svc("db-old")
    new = _Svc("db-new", block_first=False)
    try:
        first = cs.start_claim_sweeper(old)
        assert first is not None
        assert old.entered.wait(3)
        # Old sweep hung: replacement must wait, never double-sweep.
        assert cs.start_claim_sweeper(new) is None
        assert new.calls == 0
        old.release.set()
        assert new.entered.wait(3)
        assert cs._sweeper is not None
        assert cs._sweeper is not first
        assert old.peak == 1
    finally:
        old.release.set()
        cs.stop_claim_sweeper()
