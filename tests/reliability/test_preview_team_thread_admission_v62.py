"""I/J v62: preview_server / team_service bare-thread admission.

Probe before fix: 20 preview starts all admitted (20 server threads +
ports, ThreadingHTTPServer one thread per connection unbounded).
Team delegations were bounded only indirectly by member caps, and a
thread-start failure left the member BUSY forever with the task stuck.
Now: preview cap JARVIS_PREVIEW_MAX_IN_FLIGHT (default 8) and request
thread cap (default 32) fail fast preview_busy/503; team in-flight cap
JARVIS_TEAM_MAX_IN_FLIGHT (default 12) fails fast team_busy before
registration/record/thread; slots release only when work truly ends;
start failures release slot + member and fail the task loud.
"""
from __future__ import annotations

import http.client
import socket
import threading
import time

import pytest

from src.ai import team_service as ts
from src.ai.employee import AgentStatus
from src.ai.preview_server import PreviewServerManager, _max_previews
from src.ai.team_service import Role, TeamService


def _root(tmp_path):
    (tmp_path / "index.html").write_text("<title>x</title>hi")
    return str(tmp_path)


def test_preview_cap_busy_then_recovers_after_stop(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_PREVIEW_MAX_IN_FLIGHT", "2")
    mgr = PreviewServerManager()
    try:
        first = mgr.start(_root(tmp_path))
        second = mgr.start(_root(tmp_path))
        assert first["success"]
        assert second["success"]
        third = mgr.start(_root(tmp_path))
        assert third["success"] is False
        assert third["status"] == "busy"
        assert third["code"] == "preview_busy"
        assert third["retryable"] is True
        assert len(mgr.active()) == 2
        mgr.stop(first["preview_id"])
        assert mgr.start(_root(tmp_path))["success"]
    finally:
        mgr.stop(None)


def test_preview_cap_env_clamp_and_garbage(monkeypatch):
    monkeypatch.setenv("JARVIS_PREVIEW_MAX_IN_FLIGHT", "0")
    assert _max_previews() == 1
    monkeypatch.setenv("JARVIS_PREVIEW_MAX_IN_FLIGHT", "999")
    assert _max_previews() == 64
    monkeypatch.setenv("JARVIS_PREVIEW_MAX_IN_FLIGHT", "junk")
    assert _max_previews() == 8


def test_preview_request_thread_cap_503(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_PREVIEW_MAX_REQUEST_THREADS", "1")
    mgr = PreviewServerManager()
    slow = None
    try:
        started = mgr.start(_root(tmp_path))
        assert started["success"]
        slow = socket.create_connection(("127.0.0.1", started["port"]), 5)
        slow.sendall(b"GET / HTTP/1.1\r\n")  # incomplete: holds thread
        deadline = time.time() + 5
        while mgr._request_threads < 1 and time.time() < deadline:
            time.sleep(0.02)
        assert mgr._request_threads == 1
        conn = http.client.HTTPConnection("127.0.0.1", started["port"], 5)
        conn.request("GET", "/")
        assert conn.getresponse().status == 503
        conn.close()
    finally:
        if slow is not None:
            slow.close()
        mgr.stop(None)


class _Member:
    def __init__(self, behavior=None):
        self.id = "member-1"
        self.status = AgentStatus.BUSY
        self._behavior = behavior or (
            lambda task: {"status": "completed", "result": "done"})

    def execute(self, task):
        self.status = AgentStatus.RUNNING
        result = self._behavior(task)
        self.status = AgentStatus.COMPLETED
        return result


class _Store:
    def __init__(self):
        self.failed = []
        self.messages = []

    def ensure_member(self, *args, **kwargs):
        pass

    def record_message(self, **kwargs):
        self.messages.append(kwargs)

    def fail_task(self, task_id, error):
        self.failed.append((task_id, error))
        return {"task_id": task_id, "status": "failed"}


def _service(store=None):
    svc = TeamService.__new__(TeamService)
    svc._explicit_store = store
    svc._manager_id = "manager"
    svc._final_tasks = set()
    svc._final_lock = threading.Lock()
    svc._in_flight = 0
    svc._in_flight_lock = threading.Lock()
    return svc


def test_team_cap_busy_before_record_or_thread(monkeypatch):
    monkeypatch.setenv("JARVIS_TEAM_MAX_IN_FLIGHT", "1")
    svc = _service(_Store())
    svc._in_flight = 1
    member = _Member()
    created = []
    result = svc._start_orchestrated(
        role=Role.RESEARCHER, target=member, task="t",
        correlation_id="c-cap", timeout=5.0, space_id="",
        child_space_id=None,
        create_record=lambda: created.append(1) or {"task_id": "x"})
    assert result["status"] == "failed"
    assert result["code"] == "team_busy"
    assert result["retryable"] is True
    assert created == []
    assert member.status == AgentStatus.IDLE
    assert svc._in_flight == 1


_RealThread = threading.Thread


class _BoomThread:
    """Only the delegate/worker thread fails; registry threads stay real."""

    def __init__(self, *args, **kwargs):
        self._real = _RealThread(*args, **kwargs)
        self._boom = str(kwargs.get("name") or "").startswith(
            "team-delegate-") or not kwargs.get("name")

    def start(self):
        if self._boom:
            raise RuntimeError("cannot start thread")
        self._real.start()

    def join(self, timeout=None):
        self._real.join(timeout)

    def is_alive(self):
        return self._real.is_alive()


def test_team_delegate_thread_start_failure_releases(monkeypatch):
    monkeypatch.setattr(ts.threading, "Thread", _BoomThread)
    store = _Store()
    svc = _service(store)
    member = _Member()
    result = svc._start_orchestrated(
        role=Role.RESEARCHER, target=member, task="t",
        correlation_id="c-boom", timeout=5.0, space_id="",
        child_space_id=None,
        create_record=lambda: {"task_id": "task-boom"})
    assert result["status"] == "failed"
    assert result["code"] == "team_thread_start_failed"
    assert svc._in_flight == 0
    assert member.status == AgentStatus.IDLE
    assert store.failed
    assert store.failed[0][0] == "task-boom"


def test_team_worker_thread_start_failure_not_stuck_busy(monkeypatch):
    monkeypatch.setattr(ts.threading, "Thread", _BoomThread)
    svc = _service(_Store())
    member = _Member()
    box = {}
    with pytest.raises(RuntimeError, match="执行线程启动失败"):
        svc._run_member(
            target=member, role=Role.RESEARCHER, task="t",
            correlation_id="c-worker", timeout=5.0, outcome_box=box)
    assert member.status == AgentStatus.IDLE
    assert box["status"] == "failed"


def test_team_slot_released_when_delegation_truly_ends():
    svc = _service(None)
    member = _Member()
    result = svc._start_orchestrated(
        role=Role.RESEARCHER, target=member, task="t",
        correlation_id="c-ok", timeout=5.0, space_id="",
        child_space_id=None, create_record=lambda: None)
    assert result["status"] == "accepted"
    deadline = time.time() + 10
    while svc._in_flight and time.time() < deadline:
        time.sleep(0.02)
    assert svc._in_flight == 0
