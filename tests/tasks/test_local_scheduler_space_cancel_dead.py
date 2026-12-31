"""正式包门 1：队列 Space 归属 / cancel 幂等终态 / 死信重投负向测试。"""
from __future__ import annotations

import asyncio
import sqlite3

import pytest

from src.tasks.local_scheduler import (
    CANCELLED, COMPLETED, DEAD, PENDING, JobKeyConflictError, LocalScheduler,
)


@pytest.fixture()
def sched(tmp_path):
    s = LocalScheduler(str(tmp_path / "sched.db"), audit_sink=lambda *a: None)
    yield s
    s.close()


def _dead(sched, space_id="space-a", key="k-dead"):
    async def boom():
        raise RuntimeError("nope")
    sched.register("boom", boom)
    jid = sched.enqueue("boom", job_key=key, max_attempts=1, space_id=space_id)
    sched._acquire_host_lease()  # _tick 须持宿主租约（B-10）
    async def drive():
        await sched._tick()
        while sched._active:
            await asyncio.gather(*list(sched._active), return_exceptions=True)
    asyncio.run(drive())
    assert sched.get_job(jid)["status"] == DEAD
    return jid


# -- Space 归属 ---------------------------------------------------------

def test_space_job_invisible_cross_space(sched):
    a = sched.enqueue("j", job_key="a1", space_id="space-a")
    g = sched.enqueue("j", job_key="g1")
    assert sched.get_job(a, space_id="space-a")["space_id"] == "space-a"
    assert sched.get_job(a, space_id="space-b") is None
    assert sched.get_job(a, space_id=None) is None  # 全局范围看不到 Space job
    assert sched.get_job(g, space_id="space-a") is None  # 系统 job 不进 Space 视图
    assert sched.get_job(g, space_id=None)["id"] == g
    assert [j["id"] for j in sched.list_jobs(space_id="space-a")] == [a]
    assert sched.stats(space_id="space-b") == {}
    assert sched.stats(space_id="space-a") == {PENDING: 1}


def test_enqueue_payload_space_mismatch_rejected(sched):
    with pytest.raises(ValueError):
        sched.enqueue("j", payload={"space_id": "space-b"}, space_id="space-a")
    with pytest.raises(ValueError):  # payload 自报归属不算服务端校验
        sched.enqueue("j", payload={"space_id": "space-b"})
    with pytest.raises(ValueError):
        sched.enqueue("j", space_id="  ")


def test_idempotent_enqueue_cross_space_conflict_no_leak(sched):
    a = sched.enqueue("j", job_key="same", space_id="space-a")
    assert sched.enqueue("j", job_key="same", space_id="space-a") == a
    with pytest.raises(JobKeyConflictError):
        sched.enqueue("j", job_key="same", space_id="space-b")
    with pytest.raises(JobKeyConflictError):
        sched.enqueue("j", job_key="same")  # 全局也不能劫持 Space 的 key


def test_legacy_db_without_space_column_upgrades(tmp_path):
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
    conn.execute(
        "INSERT INTO local_jobs (job_key, job_name, payload, status, run_at,"
        " created_at, updated_at) VALUES ('old','j','{}','pending',"
        " '2999-01-01','2026-01-01','2026-01-01')"
    )
    conn.commit(); conn.close()
    s = LocalScheduler(db, audit_sink=lambda *a: None)
    try:
        job = s.get_job(1)
        assert job["space_id"] is None and job["status"] == PENDING
        assert s.enqueue("j", job_key="new", space_id="space-a") == 2
    finally:
        s.close()


# -- cancel -------------------------------------------------------------

def test_cancel_idempotent_and_terminal_not_overwritten(sched):
    jid = sched.enqueue("j", job_key="c1", space_id="space-a")
    first = sched.cancel_job(jid, space_id="space-a")
    assert first["status"] == CANCELLED and first["cancelled"] is True
    again = sched.cancel_job(jid, space_id="space-a")
    assert again["status"] == CANCELLED and again["cancelled"] is True

    done = sched.enqueue("j", job_key="c2", space_id="space-a")
    sched._conn.execute(
        "UPDATE local_jobs SET status='running' WHERE id=?", (done,))
    sched._complete(done, {"ok": True})
    assert sched.get_job(done)["status"] == COMPLETED
    res = sched.cancel_job(done, space_id="space-a")
    assert res["status"] == COMPLETED and res["already_terminal"] is True
    assert sched.get_job(done)["status"] == COMPLETED


def test_cancel_cross_space_invisible_and_ineffective(sched):
    jid = sched.enqueue("j", job_key="c3", space_id="space-a")
    assert sched.cancel_job(jid, space_id="space-b") is None
    assert sched.cancel_job(jid, space_id=None) is None
    assert sched.get_job(jid)["status"] == PENDING
    assert sched.cancel_jobs_by_prefix("c3", space_id="space-b") == 0
    assert sched.get_job(jid)["status"] == PENDING


def test_cancel_prefix_like_wildcards_escaped(sched):
    keep = sched.enqueue("j", job_key="rem_1:fire", space_id="space-a")
    target = sched.enqueue("j", job_key="remX1:fire", space_id="space-a")
    # prefix 里的 _ 若未转义会同时匹配 rem_1 与 remX1
    assert sched.cancel_jobs_by_prefix("rem_1:", space_id="space-a") == 1
    assert sched.get_job(keep)["status"] == CANCELLED
    assert sched.get_job(target)["status"] == PENDING
    pct = sched.enqueue("j", job_key="100%:x", space_id="space-a")
    other = sched.enqueue("j", job_key="1000:x", space_id="space-a")
    assert sched.cancel_jobs_by_prefix("100%:", space_id="space-a") == 1
    assert sched.get_job(pct)["status"] == CANCELLED
    assert sched.get_job(other)["status"] == PENDING


def test_late_completion_failure_dead_do_not_overwrite_cancelled(sched):
    jid = sched.enqueue("j", job_key="c4", space_id="space-a")
    sched._conn.execute(
        "UPDATE local_jobs SET status='running', attempts=1 WHERE id=?", (jid,))
    sched.cancel_job(jid, space_id="space-a")
    sched._complete(jid, {"late": True})
    assert sched.get_job(jid)["status"] == CANCELLED
    job = {"id": jid, "job_key": "c4", "job_name": "j", "payload": {},
           "attempts": 1, "max_attempts": 1, "space_id": "space-a"}
    sched._fail(job, "late failure")
    assert sched.get_job(jid)["status"] == CANCELLED
    sched._dead_letter(job, "late", attempts=1)
    assert sched.get_job(jid)["status"] == CANCELLED


# -- 死信 ---------------------------------------------------------------

def test_dead_letter_scoped_and_redrive_keeps_original(sched):
    jid = _dead(sched)
    assert [j["id"] for j in sched.list_dead_letters(space_id="space-a")] == [jid]
    assert sched.list_dead_letters(space_id="space-b") == []
    assert sched.dead_letter_count(space_id="space-b") == 0
    assert sched.redrive_dead_letter(jid, space_id="space-b") is None
    new_id = sched.redrive_dead_letter(jid, space_id="space-a")
    assert new_id and new_id != jid
    new_job = sched.get_job(new_id, space_id="space-a")
    assert new_job["status"] == PENDING and new_job["attempts"] == 0
    assert new_job["space_id"] == "space-a"
    assert sched.get_job(jid)["status"] == DEAD  # 原死信保留可查


def test_redrive_rejects_cancelled_and_pending(sched):
    jid = sched.enqueue("j", job_key="r1", space_id="space-a")
    with pytest.raises(ValueError):
        sched.redrive_dead_letter(jid, space_id="space-a")
    sched.cancel_job(jid, space_id="space-a")
    with pytest.raises(ValueError):  # cancelled 不借重投复活
        sched.redrive_dead_letter(jid, space_id="space-a")
    assert sched.get_job(jid)["status"] == CANCELLED


def test_recovery_dead_letter_fires_hook_with_space(sched):
    seen = []
    sched.on_dead_letter(seen.append)
    jid = sched.enqueue("j", job_key="rec1", space_id="space-a", max_attempts=1)
    sched._conn.execute(
        "UPDATE local_jobs SET status='running', attempts=1,"
        " exec_started_at='2026-01-01' WHERE id=?", (jid,))
    assert sched.recover_expired_leases(force=True) == 1
    assert sched.get_job(jid)["status"] == DEAD
    assert seen and seen[0]["id"] == jid and seen[0]["space_id"] == "space-a"
