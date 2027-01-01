"""I/J v56: a2b run_reliable_operation thread-abandonment cap.

Probe before the fix: every attempt spawned a fresh one-worker pool
and a timeout only abandoned the wait, so 6 timed-out calls against
a hung operation left 6 hung workers running, accumulating without
limit.  Admission is now a process-wide slot count
(``JARVIS_RELIABLE_OP_MAX_IN_FLIGHT``, default 32, clamp [1, 1024],
garbage falls back): full fails fast retryable ``reliable_op_busy``
without touching the operation, and a slot is released only when
the worker future truly ends, so timed-out attempts keep occupying
their slots until the operation actually returns.
"""
import threading
import time

from src.gateway import a2b


def _no_log(monkeypatch):
    monkeypatch.setattr(a2b, "_log_operation", lambda *a: None)


def _wait_slots_free(deadline=5.0):
    end = time.time() + deadline
    while time.time() < end:
        if a2b._reliable_op_inflight_count == 0:
            return True
        time.sleep(0.01)
    return a2b._reliable_op_inflight_count == 0


def test_timed_out_workers_hold_slots_until_they_truly_end(monkeypatch):
    _no_log(monkeypatch)
    monkeypatch.setenv("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT", "2")
    assert _wait_slots_free()
    release = threading.Event()
    calls = [0]
    lock = threading.Lock()

    def hung():
        with lock:
            calls[0] += 1
        release.wait(30)
        return 1

    try:
        for _ in range(2):
            out = a2b.run_reliable_operation(
                "probe", "hung", hung, max_attempts=1,
                timeout_seconds=0.05, backoff_base_seconds=0,
                sleep=lambda s: None)
            assert out["ok"] is False
            assert out["timed_out"] is True
        # Both slots are held by the still-running timed-out workers:
        # the next call fails fast and never touches the operation.
        out = a2b.run_reliable_operation(
            "probe", "hung", hung, max_attempts=1,
            timeout_seconds=0.05, backoff_base_seconds=0,
            sleep=lambda s: None)
        assert out["ok"] is False
        assert out["busy"] is True
        assert out["retryable"] is True
        assert out["code"] == "reliable_op_busy"
        assert out["attempts"] == 0
        assert out["timed_out"] is False
        with lock:
            assert calls[0] == 2
    finally:
        release.set()
    # Workers truly end -> slots free -> operations run again.
    assert _wait_slots_free()
    out = a2b.run_reliable_operation(
        "probe", "fast", lambda: 7, max_attempts=1,
        timeout_seconds=5, backoff_base_seconds=0,
        sleep=lambda s: None)
    assert out["ok"] is True
    assert out["result"] == 7
    assert _wait_slots_free()


def test_fast_failure_retries_release_slots_each_attempt(monkeypatch):
    _no_log(monkeypatch)
    monkeypatch.setenv("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT", "1")
    assert _wait_slots_free()
    calls = [0]

    def flaky():
        calls[0] += 1
        if calls[0] < 3:
            raise RuntimeError("boom")
        return "ok"

    out = a2b.run_reliable_operation(
        "probe", "flaky", flaky, max_attempts=3,
        timeout_seconds=5, backoff_base_seconds=0,
        sleep=lambda s: None)
    assert out["ok"] is True
    assert out["attempts"] == 3
    assert calls[0] == 3
    assert _wait_slots_free()


def test_retry_on_timeout_busy_keeps_timed_out_truth(monkeypatch):
    _no_log(monkeypatch)
    monkeypatch.setenv("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT", "1")
    assert _wait_slots_free()
    release = threading.Event()
    calls = [0]

    def hung():
        calls[0] += 1
        release.wait(30)
        return 1

    try:
        # Idempotent opt-in retry: attempt 1 times out and keeps its
        # slot, so attempt 2 is busy -- and the result must still
        # say the first attempt timed out (outcome unknown).
        out = a2b.run_reliable_operation(
            "probe", "hung", hung, max_attempts=3,
            timeout_seconds=0.05, backoff_base_seconds=0,
            retry_on_timeout=True, sleep=lambda s: None)
        assert out["ok"] is False
        assert out["busy"] is True
        assert out["timed_out"] is True
        assert out["attempts"] == 1
        assert calls[0] == 1
    finally:
        release.set()
    assert _wait_slots_free()


def test_cap_env_clamp_and_garbage_fallback(monkeypatch):
    monkeypatch.setenv("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT", "garbage")
    assert a2b._reliable_op_max_in_flight() == 32
    monkeypatch.setenv("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT", "0")
    assert a2b._reliable_op_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT", "99999")
    assert a2b._reliable_op_max_in_flight() == 1024
    monkeypatch.delenv("JARVIS_RELIABLE_OP_MAX_IN_FLIGHT")
    assert a2b._reliable_op_max_in_flight() == 32
