"""I/J v49: team member timeout must not retry into a double run.

Probe before fix: _run_member join-timeout only abandoned the wait,
then set target.status=BUSY (overwriting RUNNING, which is exactly
the lifecycle gate in Agent.execute) and retried -- the same member
ran execute() twice concurrently (peak concurrency 2), side effects
doubled. Fix: timeout breaks without retry and without rewriting
status; the in-flight thread settles its own terminal status.
Fast retryable failures (thread truly finished) still retry once.
"""
from __future__ import annotations

import threading
import time

import pytest

from src.ai.employee import AgentStatus
from src.ai.team_service import Role, TeamService


class _Store:
    def __init__(self):
        self.messages = []

    def record_message(self, **kwargs):
        self.messages.append(kwargs)


def _service():
    svc = TeamService.__new__(TeamService)
    svc._explicit_store = _Store()
    svc._manager_id = "manager"
    return svc


class _Member:
    def __init__(self, behavior):
        self.id = "member-1"
        self.status = AgentStatus.BUSY
        self._behavior = behavior
        self.calls = 0
        self.peak = 0
        self._cur = 0
        self._lock = threading.Lock()

    def execute(self, task):
        with self._lock:
            self.calls += 1
            self._cur += 1
            self.peak = max(self.peak, self._cur)
            call = self.calls
        self.status = AgentStatus.RUNNING
        try:
            return self._behavior(call)
        finally:
            with self._lock:
                self._cur -= 1


def test_timeout_does_not_retry_or_double_run():
    def slow(call):
        time.sleep(0.8)
        return {"status": "completed", "result": "late"}

    member = _Member(slow)
    box = {}
    with pytest.raises(RuntimeError, match="已停止等待"):
        _service()._run_member(
            target=member, role=Role.RESEARCHER, task="t",
            correlation_id="c1", timeout=0.2, outcome_box=box)
    assert member.calls == 1
    assert member.peak == 1
    assert box["status"] == "failed"
    # Status not rewritten by the waiter: still the in-flight
    # thread's RUNNING, so _acquire_member cannot pick him again.
    assert member.status == AgentStatus.RUNNING
    time.sleep(0.9)
    assert member.calls == 1  # no late retry after thread ends


def test_fast_retryable_failure_still_retries_once():
    def flaky(call):
        if call == 1:
            return {"status": "failed", "error": "connection reset"}
        return {"status": "completed", "result": "ok"}

    member = _Member(flaky)
    box = {}
    result = _service()._run_member(
        target=member, role=Role.RESEARCHER, task="t",
        correlation_id="c2", timeout=5.0, outcome_box=box)
    assert result == "ok"
    assert member.calls == 2
    assert member.peak == 1


def test_non_retryable_failure_not_retried():
    member = _Member(
        lambda call: {"status": "failed", "error": "bad request"})
    with pytest.raises(RuntimeError, match="bad request"):
        _service()._run_member(
            target=member, role=Role.RESEARCHER, task="t",
            correlation_id="c3", timeout=5.0, outcome_box={})
    assert member.calls == 1


def test_success_single_call():
    member = _Member(
        lambda call: {"status": "completed", "result": "done"})
    box = {}
    assert _service()._run_member(
        target=member, role=Role.RESEARCHER, task="t",
        correlation_id="c4", timeout=5.0, outcome_box=box) == "done"
    assert member.calls == 1
    assert box["status"] == "completed"
