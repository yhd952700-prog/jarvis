"""I/J v77: preview watchdog reschedule failure killed idle reaping.

Probe before the fix: a timer-start failure in the tick's
self-reschedule propagated out of the timer thread, the dead
scheduler stayed set with nothing pending, and the legacy loop
never started -- idle reaping died silently until a new preview
started. The tick now drops the dead scheduler and re-ensures,
which retries once then falls back to the legacy loop.
"""
import threading
from unittest import mock


def _manager():
    from src.ai.preview_server import PreviewServerManager

    manager = PreviewServerManager.__new__(PreviewServerManager)
    manager._lock = threading.RLock()
    manager._servers = {}
    manager._watchdog_lock = threading.RLock()
    manager._watchdog = None
    manager._watchdog_stop = None
    manager._watchdog_scheduler = None
    return manager


def test_reschedule_failure_clears_scheduler_and_reensures():
    manager = _manager()
    scheduler = mock.MagicMock()
    scheduler.cancelled = False
    scheduler.schedule.side_effect = RuntimeError(
        "can't start new thread")
    manager._watchdog_scheduler = scheduler
    manager._ensure_watchdog = mock.MagicMock()

    manager._watchdog_tick()  # must not raise

    scheduler.cancel.assert_called_once()
    assert manager._watchdog_scheduler is None
    manager._ensure_watchdog.assert_called_once()


def test_healthy_reschedule_does_not_reensure():
    manager = _manager()
    scheduler = mock.MagicMock()
    scheduler.cancelled = False
    manager._watchdog_scheduler = scheduler
    manager._ensure_watchdog = mock.MagicMock()

    manager._watchdog_tick()

    scheduler.schedule.assert_called_once()
    manager._ensure_watchdog.assert_not_called()
    assert manager._watchdog_scheduler is scheduler


def test_cancelled_scheduler_not_rescheduled():
    manager = _manager()
    scheduler = mock.MagicMock()
    scheduler.cancelled = True
    manager._watchdog_scheduler = scheduler
    manager._ensure_watchdog = mock.MagicMock()

    manager._watchdog_tick()

    scheduler.schedule.assert_not_called()
    manager._ensure_watchdog.assert_not_called()


def test_reschedule_failure_falls_back_to_legacy_loop(monkeypatch):
    monkeypatch.setenv(
        "JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED", "0")
    manager = _manager()
    scheduler = mock.MagicMock()
    scheduler.cancelled = False
    scheduler.schedule.side_effect = RuntimeError(
        "can't start new thread")
    manager._watchdog_scheduler = scheduler
    try:
        manager._watchdog_tick()  # real ensure -> legacy loop
        assert manager._watchdog_scheduler is None
        assert manager._watchdog is not None
        assert manager._watchdog.is_alive()
    finally:
        if manager._watchdog_stop is not None:
            manager._watchdog_stop.set()
        if manager._watchdog is not None:
            manager._watchdog.join(timeout=5)
