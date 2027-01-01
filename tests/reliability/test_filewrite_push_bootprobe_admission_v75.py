"""I/J v75: file-write waiters / PushHub subscribers / boot probes.

Probe (pre-fix): 20 file-write waiters admitted on one held file,
200 PushHub subscribers admitted, 20 hung boot probes left 20
abandoned threads. Admission is now bounded on all three faces;
slots free only on true completion / unsubscribe.
"""
import threading
import time

import pytest

from src.gateway.a2a import (
    FileWriteQueue,
    PushHub,
    PushHubBusyError,
    _file_write_max_waiters,
    _push_max_subscribers,
)
from src.observability import boot_report as br


class _Bus:
    def __init__(self, fail=False):
        self.handlers = {}
        self.fail = fail
        self._n = 0

    def subscribe(self, _topic, handler):
        if self.fail:
            raise RuntimeError("bus down")
        self._n += 1
        sub_id = f"sub-{self._n}"
        self.handlers[sub_id] = handler
        return sub_id

    def unsubscribe(self, sub_id):
        self.handlers.pop(sub_id, None)

    def pinned_events(self):
        return []


def _held_file_queue(monkeypatch, cap="4"):
    monkeypatch.setenv("JARVIS_FILE_WRITE_MAX_WAITERS", cap)
    q = FileWriteQueue(timeout_seconds=5)
    started, release = threading.Event(), threading.Event()
    holder = threading.Thread(
        target=lambda: q.write_queued(
            "/tmp/v75.txt",
            lambda: (started.set(), release.wait(5), 1)[2]),
        daemon=True)
    holder.start()
    assert started.wait(2)
    return q, release, holder


def test_file_write_waiters_capped_refused_writer_never_runs(monkeypatch):
    q, release, holder = _held_file_queue(monkeypatch)
    ran = []
    results = []
    waiters = [
        threading.Thread(
            target=lambda: results.append(
                q.write_queued("/tmp/v75.txt", lambda: ran.append(1))),
            daemon=True)
        for _ in range(10)]
    for w in waiters:
        w.start()
    deadline = time.monotonic() + 3
    while len(results) < 7 and time.monotonic() < deadline:
        time.sleep(0.01)
    # holder + 3 waiters fill cap=4; the other 7 fail fast.
    assert q.waiting_count("/tmp/v75.txt") == 3
    busy = [r for r in results if r.get("code") == "file_write_busy"]
    assert len(busy) == 7
    assert all(r["ok"] is False and r["retryable"] is True for r in busy)
    assert ran == []
    release.set()
    holder.join(5)
    for w in waiters:
        w.join(5)
    assert len(ran) == 3


def test_file_write_slot_frees_after_completion(monkeypatch):
    q, release, holder = _held_file_queue(monkeypatch, cap="1")
    refused = q.write_queued("/tmp/other.txt", lambda: 9)
    assert refused["code"] == "file_write_busy"
    release.set()
    holder.join(5)
    ok = q.write_queued("/tmp/other.txt", lambda: 9)
    assert ok["ok"] is True
    assert ok["result"] == 9


def test_push_subscribers_capped_bus_untouched_unsubscribe_frees(
        monkeypatch):
    monkeypatch.setenv("JARVIS_PUSH_MAX_SUBSCRIBERS", "3")
    bus = _Bus()
    hub = PushHub(bus=bus)
    queues = [hub.subscribe() for _ in range(3)]
    with pytest.raises(PushHubBusyError) as exc:
        hub.subscribe()
    assert exc.value.retryable is True
    assert len(bus.handlers) == 3
    hub.unsubscribe(queues[0])
    assert len(bus.handlers) == 2
    hub.subscribe()
    assert len(bus.handlers) == 3


def test_push_subscribe_failure_rolls_back_reservation(monkeypatch):
    monkeypatch.setenv("JARVIS_PUSH_MAX_SUBSCRIBERS", "1")
    hub = PushHub(bus=_Bus(fail=True))
    with pytest.raises(RuntimeError, match="bus down"):
        hub.subscribe()
    assert hub._subs == {}


def test_boot_probes_capped_hung_keeps_slot_release_frees(monkeypatch):
    monkeypatch.setenv("JARVIS_BOOT_PROBE_MAX_IN_FLIGHT", "2")
    release = threading.Event()

    def hung():
        release.wait(5)
        return 1

    for _ in range(2):
        with pytest.raises(TimeoutError):
            br._bounded(hung, seconds=0.05)
    before = threading.active_count()
    with pytest.raises(TimeoutError, match="boot probe busy"):
        br._bounded(hung, seconds=0.05)
    assert threading.active_count() == before
    release.set()
    deadline = time.monotonic() + 3
    while br._PROBE_IN_FLIGHT and time.monotonic() < deadline:
        time.sleep(0.01)
    assert br._PROBE_IN_FLIGHT == 0
    assert br._bounded(lambda: 42, seconds=1) == 42


def test_admission_env_garbage_fallback_and_clamp(monkeypatch):
    monkeypatch.setenv("JARVIS_FILE_WRITE_MAX_WAITERS", "junk")
    monkeypatch.setenv("JARVIS_PUSH_MAX_SUBSCRIBERS", "999999")
    monkeypatch.setenv("JARVIS_BOOT_PROBE_MAX_IN_FLIGHT", "0")
    assert _file_write_max_waiters() == 64
    assert _push_max_subscribers() == 8192
    assert br._probe_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_FILE_WRITE_MAX_WAITERS", "-5")
    monkeypatch.setenv("JARVIS_PUSH_MAX_SUBSCRIBERS", "")
    monkeypatch.setenv("JARVIS_BOOT_PROBE_MAX_IN_FLIGHT", "junk")
    assert _file_write_max_waiters() == 1
    assert _push_max_subscribers() == 256
    assert br._probe_max_in_flight() == 8
