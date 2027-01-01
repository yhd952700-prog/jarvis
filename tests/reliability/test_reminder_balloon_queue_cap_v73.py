"""I/J v73: reminder balloon pending queue admission bound.

Probe before the fix: with the drain worker blocked in the
PowerShell call, 2000 queued balloons were all admitted (1990
still pending) -- unbounded title/body accumulation; and a
thread-start failure raised out of notify() leaving the item
queued behind a dead worker handle.  Admission is now capped
(JARVIS_REMINDER_MAX_PENDING_BALLOONS, default 256), full fails
fast retryable without appending, and start failure rolls back
the item and the handle so a retry can spawn the worker.  The
outbox remains the durable record either way.
"""

from __future__ import annotations

import threading
import time
from unittest import mock

from src.tasks.reminder_notify import WindowsBalloonNotifier


def _notifier(monkeypatch, cap="4", merge=0.3):
    monkeypatch.setenv("JARVIS_REMINDER_MAX_PENDING_BALLOONS", cap)
    notifier = WindowsBalloonNotifier()
    notifier.MERGE_WINDOW_SECONDS = merge
    shown = []
    notifier._notify_now = lambda title, body: shown.append((title, body))
    return notifier, shown


def _wait_until(predicate, timeout=3.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


def test_full_queue_fails_fast_without_appending(monkeypatch):
    notifier, shown = _notifier(monkeypatch, cap="4")
    for i in range(4):
        result = notifier.notify(f"t{i}", "b", idempotency_key=f"k{i}")
        assert result[0].ok, result
    result = notifier.notify("overflow", "b", idempotency_key="k9")
    assert not result[0].ok
    assert "retryable" in result[0].detail
    assert len(notifier._pending) == 4
    assert shown == []
    assert _wait_until(lambda: len(shown) == 1)
    assert "4" in shown[0][0]  # merged summary of exactly the admitted 4


def test_env_cap_garbage_fallback_and_clamp(monkeypatch):
    monkeypatch.setenv("JARVIS_REMINDER_MAX_PENDING_BALLOONS", "garbage")
    assert WindowsBalloonNotifier._max_pending() == 256
    monkeypatch.setenv("JARVIS_REMINDER_MAX_PENDING_BALLOONS", "0")
    assert WindowsBalloonNotifier._max_pending() == 1
    monkeypatch.setenv("JARVIS_REMINDER_MAX_PENDING_BALLOONS", "99999")
    assert WindowsBalloonNotifier._max_pending() == 4096
    monkeypatch.delenv("JARVIS_REMINDER_MAX_PENDING_BALLOONS")
    assert WindowsBalloonNotifier._max_pending() == 256


def test_thread_start_failure_rolls_back_and_retry_works(monkeypatch):
    notifier, shown = _notifier(monkeypatch, merge=0.01)

    class Boom(threading.Thread):
        def start(self):
            raise RuntimeError("cannot start thread")

    with mock.patch("src.tasks.reminder_notify.threading.Thread", Boom):
        result = notifier.notify("t", "b", idempotency_key="k")
    assert not result[0].ok
    assert "retryable" in result[0].detail
    assert notifier._pending == []
    assert notifier._worker is None
    result = notifier.notify("t2", "b", idempotency_key="k2")
    assert result[0].ok
    assert _wait_until(lambda: shown == [("t2", "b")])


def test_concurrent_queue_admits_exactly_cap(monkeypatch):
    notifier, _shown = _notifier(monkeypatch, cap="16", merge=2.0)
    results = []
    lock = threading.Lock()

    def queue(i):
        result = notifier.notify(f"t{i}", "b", idempotency_key=f"k{i}")
        with lock:
            results.append(result[0].ok)

    threads = [threading.Thread(target=queue, args=(i,)) for i in range(40)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results.count(True) == 16
    assert results.count(False) == 24
    assert len(notifier._pending) == 16


def test_drain_frees_slots_and_requeue_respawns(monkeypatch):
    notifier, shown = _notifier(monkeypatch, cap="2", merge=0.02)
    assert notifier.notify("a", "b", idempotency_key="k1")[0].ok
    assert notifier.notify("c", "b", idempotency_key="k2")[0].ok
    assert _wait_until(lambda: len(shown) == 1)
    assert _wait_until(lambda: notifier._worker is None)
    assert notifier.notify("d", "b", idempotency_key="k3")[0].ok
    assert _wait_until(lambda: len(shown) == 2)
    assert shown[1] == ("d", "b")


def test_full_queue_leaves_admitted_order_untouched(monkeypatch):
    notifier, shown = _notifier(monkeypatch, cap="3", merge=0.05)
    for title in ("first", "second", "third"):
        assert notifier.notify(title, "b", idempotency_key=title)[0].ok
    assert not notifier.notify("late", "b", idempotency_key="late")[0].ok
    assert _wait_until(lambda: len(shown) == 1)
    assert "first" in shown[0][1]
    assert "second" in shown[0][1]
    assert "third" in shown[0][1]
    assert "late" not in shown[0][1]
