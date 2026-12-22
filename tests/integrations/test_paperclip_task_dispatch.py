"""Paperclip 唤醒/原子执行认领移植（tier1-C）负测：防双跑为核心。

- 并发认领（多 store 实例同库）只有一个 claimed；
- 重复唤醒合并、幂等键重放不产生第二次执行，task-retry 键结算后
  仍唯一；force_fresh 才开新边界；
- 前任仍在跑时顺延（wake 留队），结算后 attempt+1 可再认领；
- 跨 Space 唤醒/认领/结算/心跳中性不存在，合并与幂等不跨 Space；
- 审批未批/human_hold 认领拒绝不绕过；准入关闭不派发；
- 看门狗只回收过期无心跳认领并重排唤醒，不抢新鲜运行；
- 端点：双 retry 第二次 409，wake/dispatch/status 真接。
"""
from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

from src.integrations.paperclip.task_dispatch import (
    DispatchError,
    PaperclipDispatchDisabled,
    TaskDispatchStore,
    _reset_dispatch_store_for_tests,
    close_process_run_admission,
    open_process_run_admission,
)


@pytest.fixture
def store(tmp_path):
    return TaskDispatchStore(str(tmp_path / "dispatch.db"))


@pytest.fixture(autouse=True)
def _admission_open():
    open_process_run_admission()
    yield
    open_process_run_admission()


def _wake(store, **kw):
    kw.setdefault("task_id", "t1")
    kw.setdefault("space_id", "space-1")
    kw.setdefault("agent_id", "bot-a")
    return store.request_wake(**kw)


# ── 唤醒合并 / 幂等 ─────────────────────────────────────────

def test_repeat_wake_coalesces(store):
    first = _wake(store, source="assigned")
    again = _wake(store, source="comment")
    assert again["wake_id"] == first["wake_id"]
    assert again["coalesced"] is True
    assert again["coalesced_count"] == 1
    assert len(store.status(task_id="t1", space_id="space-1")
               ["active_wakes"]) == 1


def test_force_fresh_opens_new_boundary(store):
    first = _wake(store)
    fresh = _wake(store, force_fresh=True)
    assert fresh["wake_id"] != first["wake_id"]
    assert fresh["coalesced"] is False


def test_idempotency_replay_returns_original(store):
    first = _wake(store, idempotency_key="wake:1")
    replay = _wake(store, idempotency_key="wake:1", agent_id="bot-b")
    assert replay["wake_id"] == first["wake_id"]
    assert replay["duplicate"] is True


def test_task_retry_key_unique_after_settlement(store):
    wake = _wake(store, idempotency_key="task-retry:t1:s1:0")
    claimed = store.claim_dispatch(
        task_id="t1", space_id="space-1", wake_id=wake["wake_id"])
    assert claimed["claimed"] is True
    store.settle(run_id=claimed["claim"]["run_id"], space_id="space-1",
                 outcome="failed")
    replay = _wake(store, idempotency_key="task-retry:t1:s1:0")
    assert replay["wake_id"] == wake["wake_id"]
    assert replay["duplicate"] is True
    # 真新重试带新 attempt 键，可正常派发
    wake2 = _wake(store, idempotency_key="task-retry:t1:s1:1")
    assert wake2["wake_id"] != wake["wake_id"]


# ── 原子认领防双跑 ──────────────────────────────────────────

def test_concurrent_claims_only_one_wins(tmp_path):
    path = str(tmp_path / "dispatch.db")
    TaskDispatchStore(path).request_wake(
        task_id="t1", space_id="space-1", agent_id="bot-a")
    results, lock = [], threading.Lock()

    def claim(i):
        result = TaskDispatchStore(path).claim_dispatch(
            task_id="t1", space_id="space-1", agent_id=f"bot-{i}",
            run_id=f"run-{i}")
        with lock:
            results.append(result)

    threads = [threading.Thread(target=claim, args=(i,))
               for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    winners = [r for r in results if r["claimed"]]
    losers = [r for r in results if not r["claimed"]]
    assert len(winners) == 1
    assert all(r["reason"] == "predecessor_still_executing"
               for r in losers)


def test_predecessor_defers_then_settle_allows_next_attempt(store):
    _wake(store)
    first = store.claim_dispatch(task_id="t1", space_id="space-1",
                                 agent_id="bot-a")
    assert first["claimed"] and first["claim"]["attempt"] == 1
    second_wake = _wake(store, agent_id="bot-b", force_fresh=True)
    second = store.claim_dispatch(task_id="t1", space_id="space-1",
                                  agent_id="bot-b",
                                  wake_id=second_wake["wake_id"])
    assert second["claimed"] is False
    assert second["reason"] == "predecessor_still_executing"
    assert second["predecessor_run_id"] == first["claim"]["run_id"]
    # 顺延不丢唤醒
    assert store.status(task_id="t1", space_id="space-1")[
        "active_wakes"]
    store.settle(run_id=first["claim"]["run_id"], space_id="space-1",
                 outcome="completed")
    third = store.claim_dispatch(task_id="t1", space_id="space-1",
                                 agent_id="bot-b",
                                 wake_id=second_wake["wake_id"])
    assert third["claimed"] is True
    assert third["claim"]["attempt"] == 2


def test_same_run_reclaim_is_idempotent(store):
    _wake(store)
    first = store.claim_dispatch(task_id="t1", space_id="space-1",
                                 run_id="run-x")
    again = store.claim_dispatch(task_id="t1", space_id="space-1",
                                 run_id="run-x")
    assert again["claimed"] is True
    assert again["claim"]["claim_id"] == first["claim"]["claim_id"]


# ── Space / 审批 / 准入负测 ─────────────────────────────────

def test_cross_space_is_neutral_not_found(store):
    wake = _wake(store)
    with pytest.raises(DispatchError) as exc:
        store.claim_dispatch(task_id="t1", space_id="space-2",
                             wake_id=wake["wake_id"])
    assert exc.value.status_code == 404
    claimed = store.claim_dispatch(task_id="t1", space_id="space-1",
                                   wake_id=wake["wake_id"])
    run_id = claimed["claim"]["run_id"]
    with pytest.raises(DispatchError):
        store.settle(run_id=run_id, space_id="space-2",
                     outcome="completed")
    with pytest.raises(DispatchError):
        store.heartbeat(run_id=run_id, space_id="space-2")
    # 另一 Space 同任务可独立唤醒/认领，互不合并
    other = store.request_wake(task_id="t1", space_id="space-2",
                               agent_id="bot-a")
    assert other["wake_id"] != wake["wake_id"]
    assert store.status(task_id="t1", space_id="space-2")[
        "live_claim"] is None


@pytest.mark.parametrize("state", ["pending", "human_hold", "rejected"])
def test_approval_gate_refuses_claim(store, state):
    wake = _wake(store)
    result = store.claim_dispatch(task_id="t1", space_id="space-1",
                                  wake_id=wake["wake_id"],
                                  approval_state=state)
    assert result["claimed"] is False
    assert result["reason"] == state
    status = store.status(task_id="t1", space_id="space-1")
    assert status["live_claim"] is None
    assert status["active_wakes"][0]["status"] == "queued"


def test_admission_closed_refuses_claim(store):
    wake = _wake(store)
    close_process_run_admission()
    result = store.claim_dispatch(task_id="t1", space_id="space-1",
                                  wake_id=wake["wake_id"])
    assert result["claimed"] is False
    assert result["reason"] == "admission_closed"
    open_process_run_admission()
    assert store.claim_dispatch(
        task_id="t1", space_id="space-1",
        wake_id=wake["wake_id"])["claimed"] is True


def test_disabled_flag_raises(store, monkeypatch):
    monkeypatch.setenv("JARVIS_PAPERCLIP_DISPATCH_ENABLED", "0")
    with pytest.raises(PaperclipDispatchDisabled):
        _wake(store)
    with pytest.raises(PaperclipDispatchDisabled):
        store.claim_dispatch(task_id="t1", space_id="space-1")


# ── 看门狗 ──────────────────────────────────────────────────

def test_watchdog_reclaims_only_stale(store):
    wake = _wake(store, now=1000.0)
    claimed = store.claim_dispatch(task_id="t1", space_id="space-1",
                                   wake_id=wake["wake_id"],
                                   lease_seconds=60, now=1000.0)
    run_id = claimed["claim"]["run_id"]
    # 新鲜运行不抢
    assert store.watchdog_scan(now=1030.0)["expired_count"] == 0
    # 心跳续租后仍不抢
    store.heartbeat(run_id=run_id, space_id="space-1",
                    lease_seconds=60, now=1050.0)
    assert store.watchdog_scan(now=1090.0)["expired_count"] == 0
    # 过期无心跳：回收 + 唤醒重排，可再派发
    scan = store.watchdog_scan(now=1200.0)
    assert scan["expired_count"] == 1
    assert scan["expired"][0]["wake_requeued"] is True
    status = store.status(task_id="t1", space_id="space-1")
    assert status["live_claim"] is None
    assert status["active_wakes"][0]["status"] == "queued"
    assert store.claim_dispatch(task_id="t1", space_id="space-1",
                                now=1201.0)["claimed"] is True


def test_watchdog_space_scoped(store):
    _wake(store, now=1000.0)
    store.claim_dispatch(task_id="t1", space_id="space-1",
                         lease_seconds=10, now=1000.0)
    assert store.watchdog_scan(space_id="space-2",
                               now=2000.0)["expired_count"] == 0
    assert store.watchdog_scan(space_id="space-1",
                               now=2000.0)["expired_count"] == 1


# ── 端点真接 ────────────────────────────────────────────────

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_TASK_DISPATCH_DB",
                       str(tmp_path / "dispatch.db"))
    monkeypatch.delenv("JARVIS_TASK_LEDGER_DB", raising=False)
    monkeypatch.delenv("JARVIS_DEFAULT_ACCOUNT_ID", raising=False)
    from src.gateway.ai_management import AIStateManager
    from src.gateway.task_ledger import reset_task_ledger_instances
    AIStateManager._instance = None
    reset_task_ledger_instances()
    _reset_dispatch_store_for_tests()
    from src.kernels.identity import get_identity_manager
    manager = get_identity_manager()
    manager.register_root_account("boss")
    manager.create_member_account(actor="boss", principal="alice")
    from src.gateway.main import get_app
    yield TestClient(get_app())
    reset_task_ledger_instances()
    _reset_dispatch_store_for_tests()
    AIStateManager._instance = None


def _headers(subject="alice"):
    from src.security import get_jwt_handler
    token, _ = get_jwt_handler().create_token(
        subject=subject, metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


def _seed_failed(client):
    from src.gateway.ai_management import AIStateManager
    manager = AIStateManager()
    entry = {
        "goal_id": "G-RETRY", "state": "failed",
        "natural_language": "目标 G-RETRY", "scope": "L1",
        "created_at": 1000.0, "artifacts": [],
        "owner_account_id": "alice",
        "tasks": [{"id": "t1", "name": "写报告", "status": "failed"}],
    }
    with manager._goal_lock:
        manager._goals["G-RETRY"] = entry
    manager._save_goals()
    manager._project_to_ledger(entry)
    return manager


def test_retry_double_submit_second_is_409(client, monkeypatch):
    from src.gateway.ai_management import AIStateManager
    _seed_failed(client)
    calls = []

    def fake_retry(self, **kwargs):
        calls.append(kwargs)
        return {"state": "running"}

    monkeypatch.setattr(AIStateManager, "retry_task", fake_retry)
    alice = _headers()
    first = client.post("/v1/tasks/G-RETRY/retry", headers=alice)
    assert first.status_code == 200, first.text
    second = client.post("/v1/tasks/G-RETRY/retry", headers=alice)
    assert second.status_code == 409, second.text
    assert second.json()["code"] == "task_retry_already_dispatched"
    assert len(calls) == 1  # 只执行一次，防双跑


def test_wake_dispatch_status_endpoints(client):
    _seed_failed(client)
    alice = _headers()
    wake = client.post("/v1/tasks/G-RETRY/wake", headers=alice,
                       json={"agent_id": "bot-a", "source": "manual"})
    assert wake.status_code == 200, wake.text
    again = client.post("/v1/tasks/G-RETRY/wake", headers=alice,
                        json={"agent_id": "bot-a", "source": "manual"})
    assert again.json()["wake"]["wake_id"] == \
        wake.json()["wake"]["wake_id"]
    assert again.json()["wake"]["coalesced"] is True
    dispatched = client.post("/v1/tasks/G-RETRY/dispatch",
                             headers=alice, json={"agent_id": "bot-a"})
    assert dispatched.status_code == 200, dispatched.text
    assert dispatched.json()["claimed"] is True
    blocked = client.post("/v1/tasks/G-RETRY/dispatch",
                          headers=alice, json={"agent_id": "bot-b"})
    assert blocked.json()["claimed"] is False
    assert blocked.json()["reason"] == "predecessor_still_executing"
    status = client.get("/v1/tasks/G-RETRY/dispatch", headers=alice)
    assert status.json()["live_claim"]["agent_id"] == "bot-a"
    # 审批未批不绕过（新任务无活认领时也拒绝）
    pending = client.post(
        "/v1/tasks/G-RETRY/dispatch", headers=alice,
        json={"agent_id": "bot-c", "approval_state": "pending"})
    assert pending.json()["claimed"] is False
    assert pending.json()["reason"] == "pending"
