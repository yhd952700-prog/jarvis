"""I/J v63: approval_required held-task creation admission cap.

Probe before fix: 60/60 create_held_task calls admitted, zero
rejection -- a looping dispatcher could flood the approval queue and
ledger with persistent awaiting_approval records without bound, while
stop_all/recover only scan the first 200. Now the store enforces
JARVIS_TEAM_MAX_HELD_TASKS (default 32, clamp [1,256], garbage
fallback) atomically (count persisted awaiting rows + create under
the store lock, so restart/concurrency cannot reset or race past the
budget); full fails fast team_held_busy retryable before any record,
message, or avatar event; approve/reject/cancel frees a slot.
"""
from __future__ import annotations

import threading

import pytest

from src.ai.employee import AgentStatus
from src.ai.team_service import Role, TeamService
from src.ai.team_store import HeldTaskLimitError, TeamStore, _team_max_held_tasks


def _store(tmp_path):
    return TeamStore(str(tmp_path / "team.db"))


def _awaiting(store):
    return [t for t in store.list_all_tasks()
            if t.get("status") == "awaiting_approval"]


def test_held_cap_full_rejects_without_record(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "3")
    store = _store(tmp_path)
    for i in range(3):
        store.create_held_task(role="researcher", title=f"danger {i}")
    with pytest.raises(HeldTaskLimitError, match="team_held_busy"):
        store.create_held_task(role="researcher", title="one too many")
    assert len(_awaiting(store)) == 3
    assert len(store.list_all_tasks()) == 3


def test_held_cap_concurrent_creators_cannot_race_past(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "4")
    store = _store(tmp_path)
    outcomes = []

    def create(i):
        try:
            store.create_held_task(role="coder", title=f"danger {i}")
            outcomes.append("created")
        except HeldTaskLimitError:
            outcomes.append("busy")

    threads = [threading.Thread(target=create, args=(i,))
               for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert outcomes.count("created") == 4
    assert outcomes.count("busy") == 16
    assert len(_awaiting(store)) == 4


def test_held_slot_freed_by_reject_and_cancel(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "2")
    store = _store(tmp_path)
    first = store.create_held_task(role="analyst", title="a")
    second = store.create_held_task(role="analyst", title="b")
    with pytest.raises(HeldTaskLimitError):
        store.create_held_task(role="analyst", title="c")
    store.reject_task(first["task_id"], "no")
    third = store.create_held_task(role="analyst", title="c")
    assert third["status"] == "awaiting_approval"
    with pytest.raises(HeldTaskLimitError):
        store.create_held_task(role="analyst", title="d")
    store.cancel_task(second["task_id"], "stop")
    assert store.create_held_task(
        role="analyst", title="d")["status"] == "awaiting_approval"
    assert len(_awaiting(store)) == 2


def test_held_cap_counts_persisted_rows_across_instances(
        tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "2")
    store = _store(tmp_path)
    store.create_held_task(role="reminder", title="a")
    store.create_held_task(role="reminder", title="b")
    reopened = _store(tmp_path)
    with pytest.raises(HeldTaskLimitError):
        reopened.create_held_task(role="reminder", title="c")


def test_held_cap_env_clamp_and_garbage(monkeypatch):
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "0")
    assert _team_max_held_tasks() == 1
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "9999")
    assert _team_max_held_tasks() == 256
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "junk")
    assert _team_max_held_tasks() == 32
    monkeypatch.delenv("JARVIS_TEAM_MAX_HELD_TASKS")
    assert _team_max_held_tasks() == 32


class _Member:
    id = "member-1"
    status = AgentStatus.IDLE


def test_service_held_busy_no_side_effects(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TEAM_MAX_HELD_TASKS", "1")
    store = _store(tmp_path)
    store.create_held_task(role="researcher", title="already held")
    svc = TeamService.__new__(TeamService)
    svc._explicit_store = store
    svc._manager_id = "manager"
    svc._acquire_member = lambda role, reserve=True: _Member()
    result = svc._delegate_async(
        Role.RESEARCHER, "danger", plan_id="", step_total=1,
        timeout=5.0, approval_required=True, danger_kind="",
        space_id="", child_space_id=None)
    assert result["status"] == "failed"
    assert result["code"] == "team_held_busy"
    assert result["retryable"] is True
    assert len(_awaiting(store)) == 1
    assert _Member.status == AgentStatus.IDLE
