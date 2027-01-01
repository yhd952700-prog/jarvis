"""I/J v61: background/sync goal admission cap.

Probe before fix: 20 background goals all admitted, 20 non-daemon
threads running the full model/tool chain, zero rejection. Admission
now caps in-flight goals (JARVIS_GOAL_MAX_IN_FLIGHT, default 16),
full fails fast 503 goal_busy retryable before dispatch side effects,
slot released only when execution truly ends.
"""
import threading
import time

import pytest

from src.gateway import ai_management as am
from src.gateway.ai_management import AIStateManager, GoalWorkError


class _Emp:
    STATUS_RUNNING = "running"

    def __init__(self):
        self.submitted = []

    def stable_id(self):
        return "e1"

    def record_goal_submitted(self, goal_id):
        self.submitted.append(goal_id)

    def mark_agents_busy(self):
        pass

    def mark_agents_idle(self):
        pass

    def record_activity(self, *args):
        pass


def _manager():
    mgr = object.__new__(AIStateManager)
    mgr._goal_lock = threading.Lock()
    mgr._goals = {}
    mgr._goal_threads = {}
    mgr._active_goals = set()
    mgr._goal_admission = set()
    emp = _Emp()
    mgr._ensure_runtime = lambda: None
    mgr._goal_employee = lambda pinned=None: emp
    mgr._avatar_bot_id_for_goal = lambda *a: ""
    mgr._employee_takeover_gate = lambda *a, **k: None
    mgr._employee_budget_gate = lambda e: None
    mgr._task_budget_gate = lambda g, e: None
    mgr._employee_probation_gate = lambda e, approval_id=None: None
    mgr._claim_employee_goal = lambda *a, **k: None
    mgr.released_employee = []
    mgr._release_employee_goal = (
        lambda gid: mgr.released_employee.append(gid) or True)
    mgr._save_employee = lambda e: None
    mgr._save_goals = lambda: None
    mgr._stamp_owner = lambda e, o: None
    mgr._stamp_goal_completed_at = lambda e: None
    mgr._project_to_ledger = lambda e: None
    mgr._link_goal_to_project = lambda p, g: None
    mgr._employee_name_for_agent = lambda a: ""
    mgr._employee_id_for_agent = lambda a: ""
    return mgr, emp


def test_cap_rejects_fast_without_dispatch_side_effects(monkeypatch):
    monkeypatch.setenv("JARVIS_GOAL_MAX_IN_FLIGHT", "4")
    mgr, emp = _manager()
    release = threading.Event()
    mgr._run_bound_goal = lambda gid, *a, **k: release.wait(10) or {}
    for i in range(4):
        mgr.create_and_execute_goal(f"g{i}", background=True)
    with pytest.raises(GoalWorkError) as caught:
        mgr.create_and_execute_goal("overflow", background=True)
    assert caught.value.status_code == 503
    assert caught.value.code == "goal_busy"
    assert caught.value.extra.get("retryable") is True
    assert len(emp.submitted) == 4  # rejected goal never dispatched
    assert len(mgr._goal_threads) == 4
    assert len(mgr.released_employee) == 1  # employee claim rolled back
    release.set()


def test_slot_released_only_when_background_truly_ends(monkeypatch):
    monkeypatch.setenv("JARVIS_GOAL_MAX_IN_FLIGHT", "1")
    mgr, _emp = _manager()
    release = threading.Event()
    mgr._run_bound_goal = lambda gid, *a, **k: release.wait(10) or {}
    mgr.create_and_execute_goal("first", background=True)
    with pytest.raises(GoalWorkError):
        mgr.create_and_execute_goal("second", background=True)
    release.set()
    deadline = time.time() + 5
    while mgr._goal_admission and time.time() < deadline:
        time.sleep(0.02)
    assert not mgr._goal_admission
    mgr._run_bound_goal = lambda gid, *a, **k: {"goal_id": gid}
    entry = mgr.create_and_execute_goal("third", background=True)
    assert entry["state"] == "running"


def test_sync_goal_holds_claim_and_releases(monkeypatch):
    monkeypatch.setenv("JARVIS_GOAL_MAX_IN_FLIGHT", "1")
    mgr, _emp = _manager()
    mgr._run_bound_goal = lambda gid, *a, **k: {"goal_id": gid}
    entry = mgr.create_and_execute_goal("sync", background=False)
    assert entry["goal_id"]
    assert not mgr._goal_admission
    mgr._goal_admission.add("other")
    with pytest.raises(GoalWorkError) as caught:
        mgr.create_and_execute_goal("sync2", background=False)
    assert caught.value.code == "goal_busy"


def test_thread_start_failure_releases_everything(monkeypatch):
    monkeypatch.setenv("JARVIS_GOAL_MAX_IN_FLIGHT", "2")
    mgr, _emp = _manager()
    mgr._run_bound_goal = lambda gid, *a, **k: {}

    def boom(thread):
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr(am, "_start_goal_thread", boom)
    with pytest.raises(RuntimeError):
        mgr.create_and_execute_goal("nostart", background=True)
    assert not mgr._goal_admission
    assert not mgr._goal_threads
    assert not mgr._active_goals
    assert len(mgr.released_employee) == 1


def test_env_clamp_and_garbage_fallback(monkeypatch):
    monkeypatch.setenv("JARVIS_GOAL_MAX_IN_FLIGHT", "99999")
    assert am._goal_max_in_flight() == 256
    monkeypatch.setenv("JARVIS_GOAL_MAX_IN_FLIGHT", "0")
    assert am._goal_max_in_flight() == 1
    monkeypatch.setenv("JARVIS_GOAL_MAX_IN_FLIGHT", "junk")
    assert am._goal_max_in_flight() == 16
    monkeypatch.delenv("JARVIS_GOAL_MAX_IN_FLIGHT")
    assert am._goal_max_in_flight() == 16
