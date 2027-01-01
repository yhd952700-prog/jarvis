"""v69 desktop retention janitor + preview watchdog single-instance.

Probe (pre-fix): concurrent _start_retention_janitor created 2 janitor
threads (handle overwritten, both sweeping); stop()+immediate restart
returned because the old thread was still alive, then the old thread
exited on the shared stop event and the janitor was lost for good.
Concurrent preview _ensure_watchdog likewise created 2 legacy watchdog
threads, and the legacy loop was unstoppable (while True), so toggling
the adaptive-poll flag back left both paths ticking. Concurrent
AdaptiveScheduler.schedule() left two pending timers = two tick chains.
"""
from __future__ import annotations

import threading
import time
import types

import src.ai.preview_server as pv
import src.desktop.service as svc
from src.integrations.openmausbot.adaptive_poll import AdaptiveScheduler


def _fake_threading(created, *, start_error=None, ctor_delay=0.05):
    class FakeThread:
        def __init__(self, target=None, name=None, daemon=None, args=(), kwargs=None):
            if ctor_delay:
                time.sleep(ctor_delay)
            self.target = target
            self._alive = False
            created.append(self)

        def start(self):
            if start_error is not None and len(created) == 1:
                raise start_error
            self._alive = True

        def is_alive(self):
            return self._alive

        def join(self, timeout=None):
            self._alive = False

    return types.SimpleNamespace(
        Thread=FakeThread, Event=threading.Event, Lock=threading.Lock,
        RLock=threading.RLock, current_thread=threading.current_thread)


def test_retention_concurrent_start_creates_one_janitor(monkeypatch):
    created = []
    monkeypatch.setattr(svc, "threading", _fake_threading(created))
    service = svc.GatewayService()
    starters = [threading.Thread(target=service._start_retention_janitor)
                for _ in range(10)]
    for t in starters:
        t.start()
    for t in starters:
        t.join(5)
    assert len(created) == 1
    assert service._retention_thread is created[0]


def test_retention_stop_restart_during_hung_sweep_resumes(monkeypatch):
    monkeypatch.setattr(svc, "RETENTION_SWEEP_INTERVAL", 0.02)
    service = svc.GatewayService()
    entered = threading.Event()
    release = threading.Event()
    sweeps = []

    def sweep():
        sweeps.append(threading.current_thread())
        entered.set()
        release.wait(5)

    service.sweep_log_retention = sweep
    service._start_retention_janitor()
    old = service._retention_thread
    assert entered.wait(5)
    service._stop_retention_janitor(join_timeout=0.1)
    assert old.is_alive()  # still hung in sweep, handle retained
    service._start_retention_janitor()  # restart while stopping: pending
    assert service._retention_thread is old  # no second janitor beside it
    release.set()
    deadline = time.time() + 5
    while time.time() < deadline:
        thread = service._retention_thread
        if thread is not None and thread is not old and len(sweeps) >= 2:
            break
        time.sleep(0.01)
    assert service._retention_thread is not old
    assert len(sweeps) >= 2  # new generation resumed sweeping
    service._stop_retention_janitor(join_timeout=2)
    thread = service._retention_thread
    assert thread is None or not thread.is_alive()


def test_retention_thread_start_failure_clears_handle(monkeypatch):
    created = []
    monkeypatch.setattr(
        svc, "threading",
        _fake_threading(created, start_error=RuntimeError("no thread"),
                        ctor_delay=0))
    service = svc.GatewayService()
    try:
        service._start_retention_janitor()
    except RuntimeError:
        pass
    else:  # pragma: no cover
        raise AssertionError("start failure must propagate")
    assert service._retention_thread is None
    service._start_retention_janitor()  # retry works
    assert service._retention_thread is created[1]
    assert created[1].is_alive()


def test_preview_concurrent_ensure_creates_one_watchdog(monkeypatch):
    monkeypatch.setenv("JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED", "0")
    created = []
    monkeypatch.setattr(pv, "threading", _fake_threading(created))
    manager = pv.PreviewServerManager()
    starters = [threading.Thread(target=manager._ensure_watchdog)
                for _ in range(10)]
    for t in starters:
        t.start()
    for t in starters:
        t.join(5)
    assert len(created) == 1
    assert manager._watchdog is created[0]


def test_preview_flag_toggle_stops_legacy_loop(monkeypatch):
    monkeypatch.setenv("JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED", "0")
    manager = pv.PreviewServerManager()
    manager._ensure_watchdog()
    legacy = manager._watchdog
    assert legacy is not None
    assert legacy.is_alive()
    assert manager._watchdog_scheduler is None
    monkeypatch.setenv("JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED", "1")
    manager._ensure_watchdog()
    assert manager._watchdog_scheduler is not None
    legacy.join(5)
    assert not legacy.is_alive()  # only the scheduler path remains
    manager._watchdog_scheduler.cancel()


def test_scheduler_concurrent_schedule_keeps_one_chain(monkeypatch):
    monkeypatch.setenv("JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED", "1")
    handles = []

    class Handle:
        def __init__(self, callback):
            self.callback = callback
            self.cancelled = False

        def cancel(self):
            self.cancelled = True

    def factory(delay_ms, callback):
        time.sleep(0.01)
        handle = Handle(callback)
        handles.append(handle)
        return handle

    runs = []
    scheduler = AdaptiveScheduler(
        lambda: 1000.0, lambda: runs.append(1), timer_factory=factory)
    starters = [threading.Thread(target=scheduler.schedule)
                for _ in range(10)]
    for t in starters:
        t.start()
    for t in starters:
        t.join(5)
    live = [h for h in handles if not h.cancelled]
    assert len(live) == 1
    for handle in handles:
        if handle is not live[0]:
            handle.callback()  # stale generation must not run
    assert runs == []
    live[0].callback()
    assert runs == [1]
    scheduler.cancel()
    live[0].callback()
    assert runs == [1]
