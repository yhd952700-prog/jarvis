"""I/J v51: reliable-operation timeout must not double-run side effects.

Probe before the fix: run_reliable_operation defaulted
retry_on_timeout=True. A timed-out attempt only abandons the wait --
the worker thread keeps running -- so the retry executed the same
operation concurrently (probe: 3 attempts, peak concurrency 3, side
effects tripled). Shell already opted out; computer actions
(open/close/click via backend.execute) did not. Timeout outcome is
unknown, so the default is now no-retry, the result is marked
timed_out, and the hint says check state before retrying. Fast
failures (worker truly finished) still retry; explicit
retry_on_timeout=True remains for provably idempotent callers.
"""
import threading
from pathlib import Path

from src.gateway import a2b


def _no_log(monkeypatch):
    monkeypatch.setattr(a2b, "_log_operation", lambda *a: None)


def test_default_timeout_does_not_retry_while_worker_still_running(monkeypatch):
    _no_log(monkeypatch)
    release = threading.Event()
    lock = threading.Lock()
    state = {"calls": 0, "cur": 0, "peak": 0, "done": []}

    def slow():
        with lock:
            state["calls"] += 1
            n = state["calls"]
            state["cur"] += 1
            state["peak"] = max(state["peak"], state["cur"])
        release.wait(30)
        with lock:
            state["cur"] -= 1
            state["done"].append(n)
        return n

    try:
        out = a2b.run_reliable_operation(
            "computer", "open app", slow, max_attempts=3,
            timeout_seconds=0.05, backoff_base_seconds=0,
            sleep=lambda s: None)
        assert out["ok"] is False
        assert out["attempts"] == 1
        assert out["timed_out"] is True
        assert "先检查目标状态" in out["hint"]
        with lock:
            assert state["calls"] == 1
            assert state["peak"] == 1
    finally:
        release.set()
    # The abandoned worker settles exactly once; no second run appears.
    for _ in range(200):
        with lock:
            if state["done"]:
                break
        threading.Event().wait(0.01)
    with lock:
        assert state["done"] == [1]
        assert state["calls"] == 1


def test_fast_failure_still_retries_then_succeeds(monkeypatch):
    _no_log(monkeypatch)
    calls = [0]

    def flaky():
        calls[0] += 1
        if calls[0] < 3:
            raise RuntimeError("boom")
        return "ok"

    out = a2b.run_reliable_operation(
        "computer", "open app", flaky, max_attempts=3,
        timeout_seconds=5, backoff_base_seconds=0,
        sleep=lambda s: None)
    assert out["ok"] is True
    assert out["attempts"] == 3
    assert out["result"] == "ok"
    assert calls[0] == 3


def test_explicit_retry_on_timeout_opt_in_for_idempotent(monkeypatch):
    _no_log(monkeypatch)
    calls = [0]
    lock = threading.Lock()

    def slow_then_fast():
        with lock:
            calls[0] += 1
            n = calls[0]
        if n == 1:
            threading.Event().wait(0.3)
        return n

    out = a2b.run_reliable_operation(
        "probe", "idempotent read", slow_then_fast, max_attempts=3,
        timeout_seconds=0.05, backoff_base_seconds=0,
        retry_on_timeout=True, sleep=lambda s: None)
    assert out["ok"] is True
    assert out["attempts"] == 2


def test_garbage_retry_flag_never_retries_timeout(monkeypatch):
    _no_log(monkeypatch)
    release = threading.Event()
    calls = [0]

    def slow():
        calls[0] += 1
        release.wait(30)
        return 1

    try:
        out = a2b.run_reliable_operation(
            "computer", "open app", slow, max_attempts=3,
            timeout_seconds=0.05, backoff_base_seconds=0,
            retry_on_timeout="true", sleep=lambda s: None)
        assert out["ok"] is False
        assert out["attempts"] == 1
        assert out["timed_out"] is True
        assert calls[0] == 1
    finally:
        release.set()


def test_computer_call_site_explicitly_disables_timeout_retry():
    src = Path("src/gateway/automation.py").read_text(encoding="utf-8")
    computer = src.split('"computer",', 1)[1][:600]
    assert "retry_on_timeout=False" in computer
    shell = src.split('"shell",', 1)[1].split("judged_shell_outcome", 1)[0]
    assert "retry_on_timeout=False" in shell
