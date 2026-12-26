"""Paperclip C：drain 闸 lifespan 接线负测。

shutdown 关闸后新 claim 拒且不启动、已认领 heartbeat/settle
不受影响、重开可认领；守卫钉 main.py 挂点顺序（open 在 yield
前、close 在 scheduler stop 前）。
"""

from pathlib import Path

import pytest

from src.integrations.paperclip.task_dispatch import (
    TaskDispatchStore,
    close_process_run_admission,
    is_process_run_admission_closed,
    open_process_run_admission,
)


@pytest.fixture(autouse=True)
def _admission_open():
    open_process_run_admission()
    yield
    open_process_run_admission()


def _wake(store, task="t1"):
    return store.request_wake(
        task_id=task, space_id="space-1", agent_id="bot-a",
        source="test", idempotency_key=f"k-{task}")


def test_shutdown_close_refuses_new_claim_no_run(tmp_path):
    store = TaskDispatchStore(str(tmp_path / "d.db"))
    wake = _wake(store)
    close_process_run_admission()
    result = store.claim_dispatch(
        task_id="t1", space_id="space-1", wake_id=wake["wake_id"])
    assert result["claimed"] is False
    assert result["reason"] == "admission_closed"
    status = store.status(task_id="t1", space_id="space-1")
    assert status["live_claim"] is None
    assert status["active_wakes"][0]["status"] == "queued"


def test_claimed_survives_close_heartbeat_settle(tmp_path):
    store = TaskDispatchStore(str(tmp_path / "d.db"))
    wake = _wake(store)
    claimed = store.claim_dispatch(
        task_id="t1", space_id="space-1", wake_id=wake["wake_id"])
    assert claimed["claimed"] is True
    run_id = claimed["claim"]["run_id"]
    close_process_run_admission()
    # 已认领不杀：续租与结算照常
    store.heartbeat(run_id=run_id, space_id="space-1")
    settled = store.settle(
        run_id=run_id, space_id="space-1", outcome="completed")
    assert settled["outcome"] == "completed"


def test_reopen_allows_claim_again(tmp_path):
    store = TaskDispatchStore(str(tmp_path / "d.db"))
    wake = _wake(store)
    close_process_run_admission()
    assert is_process_run_admission_closed() is True
    open_process_run_admission()
    assert is_process_run_admission_closed() is False
    assert store.claim_dispatch(
        task_id="t1", space_id="space-1",
        wake_id=wake["wake_id"])["claimed"] is True


def test_lifespan_wiring_order_guard():
    main = (Path(__file__).resolve().parents[1]
            / "src" / "gateway" / "main.py").read_text(
                encoding="utf-8")
    lifespan = main[main.index("async def lifespan"):]
    open_at = lifespan.index("open_process_run_admission()")
    yield_at = lifespan.index("yield  # App runs here")
    close_at = lifespan.index("close_process_run_admission()")
    scheduler_stop = lifespan.index("await _hosted_scheduler.stop()")
    assert open_at < yield_at < close_at < scheduler_stop
