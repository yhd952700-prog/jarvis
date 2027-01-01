"""v68: workflow scheduler stop/start must never run two loops.

Probe before fix: tick blocked past stop()'s 2s join, handle was
cleared, start() cleared the shared stop event and a second loop
ticked beside the revived first (2 distinct ticking threads).
"""
import threading
import time

import pytest

from src.workflow import scheduler as scheduler_module
from src.workflow.scheduler import WorkflowScheduler


def _make(tick):
    s = WorkflowScheduler.__new__(WorkflowScheduler)
    s.store = None
    s.runtime = None
    s.interval_seconds = 0.02
    s._stop = threading.Event()
    s._thread = None
    s._stopping = False
    s._lifecycle_lock = threading.Lock()
    s._subscribed = set()
    s._subscribe_lock = threading.Lock()
    s._tick_lock = threading.Lock()
    s.tick = tick
    return s


def _blocking():
    entered = threading.Event()
    release = threading.Event()
    idents = []
    lock = threading.Lock()

    def tick():
        with lock:
            idents.append(threading.get_ident())
        entered.set()
        release.wait(10)

    return tick, entered, release, idents


def test_start_refuses_while_previous_loop_stopping():
    tick, entered, release, _ = _blocking()
    s = _make(tick)
    s.start()
    assert entered.wait(3)
    s.stop()  # join times out, handle retained stopping
    assert s._thread is not None
    assert s._thread.is_alive()
    with pytest.raises(RuntimeError, match="still stopping"):
        s.start()
    release.set()
    s._thread.join(3)
    s.stop()
    assert s._thread is None


def test_restart_after_true_exit_single_loop():
    tick, entered, release, idents = _blocking()
    s = _make(tick)
    s.start()
    assert entered.wait(3)
    s.stop()
    release.set()
    s._thread.join(3)
    s.stop()
    entered.clear()
    first_ticks = len(idents)
    s.start()
    assert entered.wait(3)
    time.sleep(0.2)
    s.stop()
    # Thread idents may be reused after exit; generations are proven
    # by tick resumption only after the first handle truly exited.
    assert len(idents) > first_ticks
    alive = [t for t in threading.enumerate()
              if t.name == "workflow-scheduler" and t.is_alive()]
    assert alive == []


def test_concurrent_start_one_loop():
    idents = []
    lock = threading.Lock()

    def tick():
        with lock:
            idents.append(threading.get_ident())

    s = _make(tick)
    threads = [threading.Thread(target=s.start) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(3)
    time.sleep(1.4)  # first-tick delay is 1s
    s.stop()
    assert idents
    assert len(set(idents)) == 1


def test_thread_start_failure_clears_handle(monkeypatch):
    class BadThread(threading.Thread):
        def start(self):
            raise RuntimeError("cannot start thread")

    s = _make(lambda: None)
    monkeypatch.setattr(scheduler_module.threading, "Thread", BadThread)
    with pytest.raises(RuntimeError, match="cannot start"):
        s.start()
    assert s._thread is None
    assert s._stopping is False


def test_no_tick_after_stop():
    count = []
    s = _make(lambda: count.append(1))
    s.start()
    time.sleep(1.3)
    s.stop()
    settled = len(count)
    assert settled >= 1
    time.sleep(0.2)
    assert len(count) == settled


def test_reset_retains_global_while_stopping():
    tick, entered, release, _ = _blocking()
    s = _make(tick)
    s.start()
    assert entered.wait(3)
    old = scheduler_module._scheduler
    scheduler_module._scheduler = s
    try:
        scheduler_module.reset_workflow_scheduler()
        assert scheduler_module._scheduler is s  # no second instance
        release.set()
        s._thread.join(3)
        scheduler_module.reset_workflow_scheduler()
        assert scheduler_module._scheduler is None
    finally:
        release.set()
        scheduler_module._scheduler = old
