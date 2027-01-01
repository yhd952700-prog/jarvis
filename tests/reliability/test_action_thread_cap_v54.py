"""I/J v54: ActionExecutor worker threads are bounded.

Each action ran on a fresh one-worker pool and timeout only
abandoned the wait, so repeated timeouts accumulated hung
threads without limit (probe: 6 timed-out actions = 6 hung
threads).  Admission is now a process-wide slot count: full
fails fast retryable before the idempotency claim (busy never
burns the claim) and the slot frees only when the worker
thread truly ends.
"""
import os
import threading
import time
import uuid

import pytest

from src.kernels import execution as ex_mod
from src.kernels.execution import Action, ActionExecutor, ExecutionJournal


@pytest.fixture(autouse=True)
def _audit_path(tmp_path, monkeypatch):
    if not os.environ.get("AUDIT_DB_PATH"):
        monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))


def _action(action_id, capability_id="python_compute", **kw):
    return Action(
        id=action_id,
        task_id="t-v54",
        capability_id=capability_id,
        capability_namespace="kernel",
        inputs={},
        correlation_id=str(uuid.uuid4()),
        scope="L1",
        timeout_seconds=kw.pop("timeout_seconds", 1),
        **kw,
    )


def _wait_slots_free(deadline=5.0):
    end = time.monotonic() + deadline
    while time.monotonic() < end:
        if ex_mod._ACTION_INFLIGHT == 0:
            return
        time.sleep(0.02)
    raise AssertionError(f"slots never freed: {ex_mod._ACTION_INFLIGHT}")


def test_timed_out_actions_cannot_accumulate_past_cap(monkeypatch):
    monkeypatch.setenv("JARVIS_ACTION_MAX_IN_FLIGHT", "2")
    gate = threading.Event()
    started = []

    def hang(cap, inputs, aid=None):
        started.append(aid)
        gate.wait(10)
        return {"success": True}

    executor = ActionExecutor(capability_executor=hang)
    try:
        for i in range(2):
            result = executor.execute(_action(f"hang-{i}"))
            assert result.timed_out is True
        assert len(started) == 2
        busy = executor.execute(_action("hang-2"))
        assert busy.success is False
        assert busy.error_code == "action_busy"
        assert busy.retryable is True
        assert busy.output["executed"] is False
        assert len(started) == 2  # busy never touched the work
    finally:
        gate.set()
    _wait_slots_free()
    assert executor.execute(_action("after")).success is True
    _wait_slots_free()


def test_busy_does_not_burn_idempotency_claim(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACTION_MAX_IN_FLIGHT", "1")
    gate = threading.Event()
    calls = []

    def work(cap, inputs, aid=None):
        calls.append(cap)
        if cap == "python_compute":
            gate.wait(10)
        return {"success": True}

    executor = ActionExecutor(
        capability_executor=work,
        journal=ExecutionJournal(str(tmp_path / "j.db")),
    )
    try:
        assert executor.execute(_action("filler")).timed_out is True
        send = _action(
            "send-once", capability_id="network_bus",
            execution_id="goal-v54", timeout_seconds=10)
        busy = executor.execute(send)
        assert busy.error_code == "action_busy"
        assert calls == ["python_compute"]
    finally:
        gate.set()
    _wait_slots_free()
    # Same action retries and really executes exactly once.
    assert executor.execute(send).success is True
    assert calls == ["python_compute", "network_bus"]
    _wait_slots_free()


def test_fast_success_and_exception_release_slot(monkeypatch):
    monkeypatch.setenv("JARVIS_ACTION_MAX_IN_FLIGHT", "1")
    state = {"n": 0}

    def work(cap, inputs, aid=None):
        state["n"] += 1
        if state["n"] == 1:
            raise RuntimeError("boom")
        return {"success": True}

    executor = ActionExecutor(capability_executor=work)
    assert executor.execute(_action("boom")).success is False
    _wait_slots_free()
    assert executor.execute(_action("ok-1")).success is True
    assert executor.execute(_action("ok-2")).success is True
    _wait_slots_free()


def test_env_cap_clamped_and_garbage_falls_back(monkeypatch):
    monkeypatch.setenv("JARVIS_ACTION_MAX_IN_FLIGHT", "0")
    assert ex_mod._action_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_ACTION_MAX_IN_FLIGHT", "99999")
    assert ex_mod._action_max_in_flight() == 1024
    monkeypatch.setenv("JARVIS_ACTION_MAX_IN_FLIGHT", "garbage")
    assert ex_mod._action_max_in_flight() == 64
    monkeypatch.delenv("JARVIS_ACTION_MAX_IN_FLIGHT")
    assert ex_mod._action_max_in_flight() == 64
