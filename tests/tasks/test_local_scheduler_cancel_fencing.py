"""P1 Q1/Q2 回归：lease fencing + cancel 真停。

Q1：LocalScheduler 终态/进度写带 lease token（attempt 代次）条件
更新——租约过期被回收、被新 attempt 重新 claim 后，旧 attempt 的
迟到 complete/fail/dead/release/heartbeat 一律被拒，不覆盖新 attempt。

Q2：cancel 不只改 DB——运行中 handler 收到取消信号真停（asyncio
task cancel 跨线程投递 + 协作式检查点），后续副作用步骤不执行，
终态保持 cancelled 不被 handler 完成写覆盖。to_thread 线程本身
杀不掉是已知边界：线程内同步副作用可能跑完，但 await 之后的
步骤不再执行、终态仍是 cancelled（本文件如实断言该边界）。
"""
from __future__ import annotations

import asyncio
import sqlite3
import time

import pytest

from src.tasks.local_scheduler import (
    CANCELLED,
    COMPLETED,
    RETRY_WAIT,
    RUNNING,
    JobCancelledError,
    LocalScheduler,
)


@pytest.fixture()
def sched(tmp_path):
    s = LocalScheduler(
        str(tmp_path / "sched.db"),
        tick_seconds=0.02,
        audit_sink=lambda *a: None,
    )
    yield s
    s.close()


def _lease_expires(sched, job_id):
    return sched._conn.execute(
        "SELECT lease_expires_at FROM local_jobs WHERE id = ?", (job_id,)
    ).fetchone()[0]


# -- Q1 fencing -----------------------------------------------------------


def test_stale_attempt_writes_rejected_after_reclaim(sched):
    async def handler():
        return "ok"

    sched.register("job", handler, reentrant=True)
    jid = sched.enqueue("job", job_key="fence-1", max_attempts=3)

    first = sched._claim_due(1)[0]
    assert first["attempts"] == 1 and first["lease_token"]

    # 租约过期 -> 回收 -> 新 attempt 重新 claim（新 token）。
    sched._conn.execute(
        "UPDATE local_jobs SET lease_expires_at = '2000-01-01' WHERE id = ?",
        (jid,),
    )
    assert sched.recover_expired_leases() == 1
    assert sched.get_job(jid)["status"] == RETRY_WAIT
    second = sched._claim_due(1)[0]
    assert second["attempts"] == 2
    assert second["lease_token"] != first["lease_token"]
    assert sched.get_job(jid)["status"] == RUNNING

    # 旧 attempt 迟到终态/进度写全部被拒，新 attempt 状态不动。
    assert sched._complete(jid, {"stale": True}, first["lease_token"]) is False
    assert sched.get_job(jid)["status"] == RUNNING
    sched._fail(first, "stale failure")
    assert sched.get_job(jid)["status"] == RUNNING
    sched._dead_letter(first, "stale dead", attempts=3)
    assert sched.get_job(jid)["status"] == RUNNING
    sched._release(jid, first["lease_token"])
    assert sched.get_job(jid)["status"] == RUNNING
    assert sched._mark_executing(jid, first["lease_token"]) is False

    # 旧 attempt heartbeat 续不了新 attempt 的租约；新 attempt 可以。
    sched._conn.execute(
        "UPDATE local_jobs SET lease_expires_at = '2999-01-01' WHERE id = ?",
        (jid,),
    )
    sched.heartbeat(jid, first["lease_token"])
    assert _lease_expires(sched, jid) == "2999-01-01"
    sched.heartbeat(jid, second["lease_token"])
    assert _lease_expires(sched, jid) != "2999-01-01"

    # 当前 attempt 的正常终态写不受影响。
    assert sched._complete(jid, {"ok": True}, second["lease_token"]) is True
    job = sched.get_job(jid)
    assert job["status"] == COMPLETED and job["result"] == {"ok": True}


def test_legacy_db_without_lease_token_column_upgrades(tmp_path):
    db = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE local_jobs (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " job_key TEXT NOT NULL, job_name TEXT NOT NULL, payload TEXT NOT NULL,"
        " status TEXT NOT NULL, run_at TEXT NOT NULL,"
        " attempts INTEGER NOT NULL DEFAULT 0,"
        " max_attempts INTEGER NOT NULL DEFAULT 3,"
        " backoff_seconds REAL NOT NULL DEFAULT 2.0,"
        " backoff_multiplier REAL NOT NULL DEFAULT 2.0,"
        " max_backoff_seconds REAL NOT NULL DEFAULT 300.0,"
        " last_error TEXT, result TEXT, lease_owner TEXT,"
        " lease_expires_at TEXT, created_at TEXT NOT NULL,"
        " updated_at TEXT NOT NULL, completed_at TEXT, dead_lettered_at TEXT)"
    )
    conn.commit()
    conn.close()
    s = LocalScheduler(db, audit_sink=lambda *a: None)
    try:
        cols = {row[1] for row in s._conn.execute("PRAGMA table_info(local_jobs)")}
        assert "lease_token" in cols
        jid = s.enqueue("job", job_key="legacy-1")
        claimed = s._claim_due(1)[0]
        assert claimed["id"] == jid and claimed["lease_token"]
        assert s._complete(jid, {"ok": True}, claimed["lease_token"]) is True
        assert s.get_job(jid)["status"] == COMPLETED
    finally:
        s.close()


# -- Q2 cancel 真停 --------------------------------------------------------


async def test_cancel_running_handler_stops_and_never_completes(sched):
    started = asyncio.Event()
    trace: list[str] = []

    async def block():
        started.set()
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            trace.append("cancelled-in-handler")
            raise
        trace.append("after-sleep")  # 取消后绝不能执行到这里
        return "done"

    sched.register("block", block, reentrant=True)
    jid = sched.enqueue("block", job_key="cancel-run-1")
    runner = asyncio.create_task(sched.run())
    try:
        await asyncio.wait_for(started.wait(), timeout=2.0)
        assert sched.get_job(jid)["status"] == RUNNING
        # 网关同步端点在线程池调 cancel_job：跨线程投递必须生效。
        res = await asyncio.to_thread(sched.cancel_job, jid)
        assert res["status"] == CANCELLED and res["cancelled"] is True
        assert res["signal_delivered"] is True
        for _ in range(100):
            if trace:
                break
            await asyncio.sleep(0.02)
        assert trace == ["cancelled-in-handler"]
        await asyncio.sleep(0.1)
        assert sched.get_job(jid)["status"] == CANCELLED
    finally:
        sched.stop()
        await asyncio.wait_for(runner, timeout=3.0)
    assert sched.get_job(jid)["status"] == CANCELLED
    assert "after-sleep" not in trace


async def test_cancel_prefix_stops_running_handler(sched):
    started = asyncio.Event()
    trace: list[str] = []

    async def block():
        started.set()
        await asyncio.sleep(30)
        trace.append("after-sleep")

    sched.register("block", block, reentrant=True)
    jid = sched.enqueue("block", job_key="rem:1:fire")
    runner = asyncio.create_task(sched.run())
    try:
        await asyncio.wait_for(started.wait(), timeout=2.0)
        assert sched.cancel_jobs_by_prefix("rem:1:") == 1
        await asyncio.sleep(0.2)
        assert sched.get_job(jid)["status"] == CANCELLED
        assert trace == []
    finally:
        sched.stop()
        await asyncio.wait_for(runner, timeout=3.0)
    assert sched.get_job(jid)["status"] == CANCELLED


async def test_handler_swallowing_cancel_still_cannot_complete(sched):
    started = asyncio.Event()
    trace: list[str] = []

    async def stubborn():
        started.set()
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            trace.append("swallowed")
        return "done"  # 吞取消后正常返回：终态写必须被 fencing 拒

    sched.register("stubborn", stubborn, reentrant=True)
    jid = sched.enqueue("stubborn", job_key="cancel-swallow-1")
    runner = asyncio.create_task(sched.run())
    try:
        await asyncio.wait_for(started.wait(), timeout=2.0)
        res = sched.cancel_job(jid)
        assert res["signal_delivered"] is True
        await asyncio.sleep(0.3)
        assert trace == ["swallowed"]
        assert sched.get_job(jid)["status"] == CANCELLED
    finally:
        sched.stop()
        await asyncio.wait_for(runner, timeout=3.0)
    assert sched.get_job(jid)["status"] == CANCELLED


async def test_cancel_to_thread_boundary_no_further_steps(sched):
    """to_thread 线程杀不掉（如实边界），但后续步骤停、终态 cancelled。"""
    started = asyncio.Event()
    trace: list[str] = []

    def blocking_work():
        time.sleep(0.3)
        trace.append("thread-done")  # 已在线程内的同步副作用可能跑完

    async def handler():
        started.set()
        await asyncio.to_thread(blocking_work)
        trace.append("after-thread")  # 取消后绝不能执行到这里
        return "done"

    sched.register("threaded", handler, reentrant=True)
    jid = sched.enqueue("threaded", job_key="cancel-thread-1")
    runner = asyncio.create_task(sched.run())
    try:
        await asyncio.wait_for(started.wait(), timeout=2.0)
        res = sched.cancel_job(jid)
        assert res["status"] == CANCELLED and res["signal_delivered"] is True
        await asyncio.sleep(0.7)  # 等线程跑完
        assert "after-thread" not in trace
        assert sched.get_job(jid)["status"] == CANCELLED
    finally:
        sched.stop()
        await asyncio.wait_for(runner, timeout=3.0)
    assert sched.get_job(jid)["status"] == CANCELLED


async def test_cancel_before_handler_start_never_runs_handler(sched):
    trace: list[str] = []

    async def handler():
        trace.append("ran")

    sched.register("job", handler, reentrant=True)
    jid = sched.enqueue("job", job_key="cancel-early-1")
    claimed = sched._claim_due(1)[0]
    res = sched.cancel_job(jid)
    assert res["status"] == CANCELLED
    # claim 与 _execute 启动之间被 cancel：handler 一步都不跑。
    with pytest.raises(asyncio.CancelledError):
        await sched._execute(claimed)
    assert trace == []
    assert sched.get_job(jid)["status"] == CANCELLED


async def test_cooperative_checkpoint_and_normal_completion(sched):
    seen: list[bool] = []

    async def handler():
        seen.append(sched.is_cancel_requested())
        sched.raise_if_cancel_requested()  # 未取消：不抛
        return {"ok": True}

    sched.register("job", handler)
    jid = sched.enqueue("job", job_key="normal-1")
    runner = asyncio.create_task(sched.run())
    try:
        for _ in range(100):
            if sched.get_job(jid)["status"] == COMPLETED:
                break
            await asyncio.sleep(0.02)
    finally:
        sched.stop()
        await asyncio.wait_for(runner, timeout=3.0)
    job = sched.get_job(jid)
    assert job["status"] == COMPLETED and job["result"] == {"ok": True}
    assert seen == [False]
    # 终态后 cancel 不覆盖、不投递信号。
    res = sched.cancel_job(jid)
    assert res["status"] == COMPLETED and res["already_terminal"] is True
    assert res["signal_delivered"] is False


def test_job_cancelled_error_is_cancellederror():
    assert issubclass(JobCancelledError, asyncio.CancelledError)
