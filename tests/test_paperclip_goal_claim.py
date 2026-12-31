"""Paperclip D: goal retry/replan 直达路径 dispatch 认领/结算负测。"""
from pathlib import Path
import pytest
from src.gateway.ai_management import AIStateManager, GoalWorkError
from src.integrations.paperclip.task_dispatch import TaskDispatchStore

def _mgr(store, monkeypatch, task=None):
    monkeypatch.setattr(
        "src.integrations.paperclip.task_dispatch.get_dispatch_store",
        lambda: store)
    mgr = object.__new__(AIStateManager)  # bypass SingletonMixin: shard-order singleton carries _goals, precheck then 404s stub goal
    import threading
    mgr._goal_lock = threading.Lock()
    mgr._goal_run_claims = set()
    mgr.task_ledger = lambda: type("L", (), {
        "get_task": lambda self, gid: task or {
            "space_id": "s1", "assignee": {"id": "a1"},
            "human_hold": False}})()
    return mgr

def test_goal_retry_claims_and_settles_terminal(tmp_path, monkeypatch):
    store = TaskDispatchStore(str(tmp_path / "d.db"))
    mgr = _mgr(store, monkeypatch)
    mgr._retry_task_claimed = lambda *a, **k: {"state": "completed"}
    assert mgr.retry_task("g1", "t1")["state"] == "completed"
    assert store.settled_claim_count(task_id="g1", space_id="s1") == 1
    # 结算后可再认领（新世代）
    assert mgr.retry_task("g1", "t1")["state"] == "completed"
    assert store.settled_claim_count(task_id="g1", space_id="s1") == 2

def test_goal_vs_retry_concurrent_only_one_wins(tmp_path, monkeypatch):
    store = TaskDispatchStore(str(tmp_path / "d.db"))
    wake = store.request_wake(task_id="g1", space_id="s1", agent_id="a1",
                              source="task_retry", idempotency_key="r1")
    assert store.claim_dispatch(task_id="g1", space_id="s1",
                                wake_id=wake["wake_id"])["claimed"]
    mgr = _mgr(store, monkeypatch)
    mgr._retry_task_claimed = lambda *a, **k: {"state": "completed"}
    with pytest.raises(GoalWorkError) as e:
        mgr.retry_task("g1", "t1")
    assert e.value.status_code == 409

def test_goal_exception_settles_and_human_hold_blocked(tmp_path, monkeypatch):
    store = TaskDispatchStore(str(tmp_path / "d.db"))
    mgr = _mgr(store, monkeypatch)
    def boom(*a, **k): raise RuntimeError("x")
    mgr._replan_goal_claimed = boom
    with pytest.raises(RuntimeError):
        mgr.replan_goal("g1")
    assert store.settled_claim_count(task_id="g1", space_id="s1") == 1
    mgr2 = _mgr(store, monkeypatch, task={
        "space_id": "s1", "assignee": {"id": "a1"}, "human_hold": True})
    mgr2._retry_task_claimed = lambda *a, **k: {"state": "completed"}
    with pytest.raises(GoalWorkError):
        mgr2.retry_task("g1", "t1")

def test_dispatch_claimed_flag_skips_double_claim():
    src = Path("src/gateway/tasks_api.py").read_text(encoding="utf-8")
    assert "dispatch_claimed=bool(dispatch_run_id)" in src
    src2 = Path("src/gateway/ai_management.py").read_text(encoding="utf-8")
    assert src2.count("_goal_dispatch_claim(") >= 3
