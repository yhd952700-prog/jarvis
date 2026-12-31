"""Paperclip A：dispatch claim 后台续租接线负测。

续租后 watchdog 不回收；结算后/跨 Space 续租失败停续租不杀执行；
tasks_api retry 路径必须挂 renewer 且 settle 前 stop（守卫）。
"""

import time
from pathlib import Path

import pytest

from src.gateway.tasks_api import _DispatchLeaseRenewer
from src.integrations.paperclip.task_dispatch import (
    DispatchError,
    TaskDispatchStore,
)


def _claimed(tmp_path):
    store = TaskDispatchStore(str(tmp_path / "dispatch.db"))
    wake = store.request_wake(
        task_id="t1", space_id="s1", agent_id="a1", source="test",
        idempotency_key="k1")
    claimed = store.claim_dispatch(
        task_id="t1", space_id="s1", agent_id="a1",
        wake_id=wake["wake_id"], lease_seconds=0.2)
    assert claimed["claimed"]
    return store, claimed["claim"]["run_id"]


def test_renewer_keeps_lease_alive_past_watchdog(tmp_path, monkeypatch):
    store, run_id = _claimed(tmp_path)
    monkeypatch.setattr(
        "src.integrations.paperclip.task_dispatch.get_dispatch_store",
        lambda: store)
    renewer = _DispatchLeaseRenewer(run_id, "s1", interval=0.05).start()
    try:
        time.sleep(0.45)  # 超过原始 0.2s 租约
        assert store.watchdog_scan()["expired_count"] == 0
    finally:
        renewer.stop()
    store.settle(run_id=run_id, space_id="s1", outcome="completed")


def test_heartbeat_after_settle_and_cross_space_rejected(tmp_path):
    store, run_id = _claimed(tmp_path)
    with pytest.raises(DispatchError):
        store.heartbeat(run_id=run_id, space_id="other-space")
    store.settle(run_id=run_id, space_id="s1", outcome="completed")
    with pytest.raises(DispatchError):
        store.heartbeat(run_id=run_id, space_id="s1")


def test_renewer_stops_on_failure_without_raising(tmp_path, monkeypatch):
    store, run_id = _claimed(tmp_path)
    monkeypatch.setattr(
        "src.integrations.paperclip.task_dispatch.get_dispatch_store",
        lambda: store)
    renewer = _DispatchLeaseRenewer(
        run_id, "wrong-space", interval=0.02).start()
    time.sleep(0.15)
    assert renewer._thread is not None
    assert not renewer._thread.is_alive()  # 失败自停，不抛错杀执行
    renewer.stop()
    store.settle(run_id=run_id, space_id="s1", outcome="failed")


def test_retry_path_wires_renewer_and_stops_before_settle():
    src = Path("src/gateway/tasks_api.py").read_text(encoding="utf-8")
    assert "_DispatchLeaseRenewer(" in src
    assert src.count("renewer.stop()") >= 3
    # 终态 settle 前必须先 stop，防结算后心跳竞态
    assert src.index("renewer.stop()") < src.rindex(
        "_settle_retry_claim(")
