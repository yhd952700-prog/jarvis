"""taskiq 退役第一步迁移测试（2026-12-17）。

覆盖：slot/日期 job_key、seed 幂等、space_id=NULL、自续排链实跑、
失败重试→死信→redrive 且不断链、legacy 开关不双投、审计
fail-closed、handler 去 taskiq Context、默认投递走 LocalScheduler
（子进程实证 scheduler 不再写 taskiq 队列）。
"""

from __future__ import annotations

import asyncio
import inspect
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.tasks import system_jobs
from src.tasks.local_scheduler import COMPLETED, DEAD, PENDING, LocalScheduler
from src.tasks.system_jobs import (
    AUDIT_RECONCILIATION_JOB,
    RECOVERY_SCAN_JOB,
    audit_reconciliation_job_key,
    next_audit_reconciliation_run,
    recovery_job_key,
    recovery_slot,
    register_system_jobs,
    seed_system_jobs,
    taskiq_legacy_enabled,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.current = start

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: float) -> None:
        self.current += timedelta(seconds=seconds)


def _scheduler(tmp_path, clock) -> LocalScheduler:
    return LocalScheduler(
        str(tmp_path / "sched.db"),
        now_fn=clock,
        tick_seconds=0.01,
        audit_sink=lambda action, outcome, details: None,
    )


async def _drive(scheduler, predicate, clock=None, timeout=5.0) -> bool:
    runner = asyncio.create_task(scheduler.run())
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            if clock is not None:
                clock.advance(1)
            await asyncio.sleep(0.01)
        return predicate()
    finally:
        scheduler.stop()
        await asyncio.wait_for(runner, timeout=2.0)


def _pending(scheduler, job_name):
    return [j for j in scheduler.list_jobs(PENDING, 50) if j["job_name"] == job_name]


# ------------------------------------------------------------------ 开关


def test_legacy_switch_default_local():
    assert taskiq_legacy_enabled({}) is False
    assert taskiq_legacy_enabled({"JARVIS_TASKIQ_LEGACY": "0"}) is False
    assert taskiq_legacy_enabled({"JARVIS_TASKIQ_LEGACY": ""}) is False
    assert taskiq_legacy_enabled({"JARVIS_TASKIQ_LEGACY": "1"}) is True
    assert taskiq_legacy_enabled({"JARVIS_TASKIQ_LEGACY": " true "}) is True


# ------------------------------------------------------------ key / 时刻


def test_recovery_slot_key_derivation():
    interval = 300
    t0 = datetime(2026, 12, 17, 12, 0, 0)  # naive = UTC（排程器时钟）
    slot = recovery_slot(t0, interval)
    # slot 内任意时刻同 slot（取 slot 起点验证），下一 slot 不同 key
    start = system_jobs.recovery_slot_start(slot, interval).replace(tzinfo=None)
    assert recovery_slot(start, interval) == slot
    assert recovery_slot(start + timedelta(seconds=interval - 1), interval) == slot
    assert recovery_slot(start + timedelta(seconds=interval), interval) == slot + 1
    assert recovery_job_key(slot) == f"jarvis.system.recovery_scan:{slot}"


def test_next_audit_run_is_0330_utc():
    before = datetime(2026, 12, 17, 3, 29, 59)
    assert next_audit_reconciliation_run(before) == datetime(
        2026, 12, 17, 3, 30, tzinfo=timezone.utc
    )
    exact = datetime(2026, 12, 17, 3, 30, 0)
    assert next_audit_reconciliation_run(exact) == datetime(
        2026, 12, 18, 3, 30, tzinfo=timezone.utc
    )
    after = datetime(2026, 12, 17, 23, 0, 0)
    assert next_audit_reconciliation_run(after).day == 18
    # 跨年 / 闰日边界
    assert next_audit_reconciliation_run(datetime(2026, 12, 31, 4, 0)) == datetime(
        2027, 1, 1, 3, 30, tzinfo=timezone.utc
    )
    assert next_audit_reconciliation_run(datetime(2028, 2, 28, 4, 0)) == datetime(
        2028, 2, 29, 3, 30, tzinfo=timezone.utc
    )
    # aware 非 UTC 输入先转 UTC：12:00+09:00 = 03:00 UTC，当天 03:30 UTC
    aware = datetime(2026, 12, 17, 12, 0, tzinfo=timezone(timedelta(hours=9)))
    assert next_audit_reconciliation_run(aware) == datetime(
        2026, 12, 17, 3, 30, tzinfo=timezone.utc
    )
    assert audit_reconciliation_job_key(
        datetime(2026, 12, 18, 3, 30, tzinfo=timezone.utc)
    ) == "jarvis.system.audit_reconciliation:2026-12-18"


# ------------------------------------------------------------------ seed


def test_seed_idempotent_system_space_null(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_TASKIQ_LEGACY", raising=False)
    monkeypatch.setenv("JARVIS_RECOVERY_SCAN_INTERVAL", "300")
    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    first = seed_system_jobs(sched)
    second = seed_system_jobs(sched)  # 重启重复 seed：同 slot/同日期同 id
    assert first == second
    assert len(first) == 2
    recovery = sched.get_job(first[0])
    audit = sched.get_job(first[1])
    assert recovery["job_name"] == RECOVERY_SCAN_JOB
    assert recovery["space_id"] is None
    assert recovery["job_key"] == recovery_job_key(recovery_slot(clock(), 300))
    assert recovery["run_at"] == clock().isoformat()  # 当前 slot 立即跑
    assert audit["job_name"] == AUDIT_RECONCILIATION_JOB
    assert audit["space_id"] is None
    assert audit["job_key"] == "jarvis.system.audit_reconciliation:2026-12-18"
    assert audit["run_at"] == "2026-12-18T03:30:00"
    # 系统作业对具体 Space 范围不可见
    assert sched.list_jobs(space_id="some-space") == []
    sched.close()


def test_seed_skipped_in_legacy_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TASKIQ_LEGACY", "1")
    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    assert seed_system_jobs(sched) == []
    assert sched.list_jobs() == []
    sched.close()


def test_register_local_jobs_includes_system_jobs(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_TASKIQ_LEGACY", raising=False)
    from src.tasks.local_handlers import register_local_jobs, seed_local_jobs

    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))
    sched = _scheduler(tmp_path, clock)
    registered = register_local_jobs(sched)
    assert RECOVERY_SCAN_JOB in registered
    assert AUDIT_RECONCILIATION_JOB in registered
    ids = seed_local_jobs(sched)
    names = {sched.get_job(i)["job_name"] for i in ids}
    assert RECOVERY_SCAN_JOB in names
    assert AUDIT_RECONCILIATION_JOB in names
    assert all(sched.get_job(i)["space_id"] is None for i in ids)
    sched.close()


# -------------------------------------------------------------- 链实跑


async def test_recovery_chain_self_continues_one_pending(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_TASKIQ_LEGACY", raising=False)
    monkeypatch.setenv("JARVIS_RECOVERY_SCAN_INTERVAL", "300")
    calls = []

    async def fake_scan(**kwargs):
        calls.append(kwargs)
        return {"count": 0}

    monkeypatch.setattr(system_jobs, "run_recovery_scan", fake_scan)
    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    seed_system_jobs(sched)

    assert await _drive(sched, lambda: len(calls) == 1)
    pending = _pending(sched, RECOVERY_SCAN_JOB)
    assert len(pending) == 1  # 恰好一条下一 slot 链行
    assert pending[0]["space_id"] is None

    clock.advance(301)
    assert await _drive(sched, lambda: len(calls) == 2)
    assert len(_pending(sched, RECOVERY_SCAN_JOB)) == 1
    sched.close()


async def test_audit_chain_runs_0330_utc_and_continues(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_TASKIQ_LEGACY", raising=False)
    calls = []

    async def fake_audit(**kwargs):
        calls.append(kwargs)
        return {"counts": {"total": 0}}

    monkeypatch.setattr(system_jobs, "run_audit_reconciliation", fake_audit)
    clock = FakeClock(datetime(2026, 12, 17, 3, 0, 0))  # UTC，03:30 前
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    seed_system_jobs(sched)
    audit_pending = _pending(sched, AUDIT_RECONCILIATION_JOB)
    assert audit_pending[0]["run_at"] == "2026-12-17T03:30:00"

    clock.advance(31 * 60)
    assert await _drive(sched, lambda: len(calls) == 1)
    pending = _pending(sched, AUDIT_RECONCILIATION_JOB)
    assert len(pending) == 1
    assert pending[0]["job_key"] == "jarvis.system.audit_reconciliation:2026-12-18"
    assert pending[0]["run_at"] == "2026-12-18T03:30:00"
    sched.close()


async def test_failure_retries_dead_letters_chain_survives_redrive(
    tmp_path, monkeypatch
):
    monkeypatch.delenv("JARVIS_TASKIQ_LEGACY", raising=False)
    attempts = []

    async def failing_scan(**kwargs):
        attempts.append(1)
        raise RuntimeError("audit store down")

    monkeypatch.setattr(system_jobs, "run_recovery_scan", failing_scan)
    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    slot = recovery_slot(clock(), 300)
    job_id = sched.enqueue(
        RECOVERY_SCAN_JOB,
        run_at=clock(),
        job_key=recovery_job_key(slot),
        payload={"interval_seconds": 300, "slot": slot},
        max_attempts=3,
        backoff_seconds=1.0,
        reentrant=True,
        space_id=None,
    )
    assert await _drive(
        sched, lambda: sched.get_job(job_id)["status"] == DEAD, clock=clock
    )
    job = sched.get_job(job_id)
    assert job["attempts"] == 3
    assert "audit store down" in (job["last_error"] or "")
    assert len(attempts) == 3
    assert [j["id"] for j in sched.list_dead_letters()] == [job_id]
    # 先排下一 slot 再干活：本行死信，链不断
    assert len(_pending(sched, RECOVERY_SCAN_JOB)) == 1

    # redrive 建新行保原死信；修好后新行完成
    async def ok_scan(**kwargs):
        return {"count": 0}

    monkeypatch.setattr(system_jobs, "run_recovery_scan", ok_scan)
    new_id = sched.redrive_dead_letter(job_id)
    assert new_id is not None and new_id != job_id
    assert await _drive(
        sched, lambda: sched.get_job(new_id)["status"] == COMPLETED, clock=clock
    )
    assert sched.get_job(job_id)["status"] == DEAD
    sched.close()


async def test_legacy_mode_local_chain_dormant_no_double(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TASKIQ_LEGACY", "1")
    calls = []

    async def fake_scan(**kwargs):
        calls.append(kwargs)
        return {"count": 0}

    monkeypatch.setattr(system_jobs, "run_recovery_scan", fake_scan)
    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    # legacy 前遗留的本地链行：只续排不执行，不与 taskiq 双跑
    slot = recovery_slot(clock(), 300)
    job_id = sched.enqueue(
        RECOVERY_SCAN_JOB,
        run_at=clock(),
        job_key=recovery_job_key(slot),
        payload={"interval_seconds": 300, "slot": slot},
        reentrant=True,
        space_id=None,
    )
    assert await _drive(
        sched, lambda: sched.get_job(job_id)["status"] == COMPLETED
    )
    assert calls == []
    assert sched.get_job(job_id)["result"]["status"] == "skipped_legacy"
    assert len(_pending(sched, RECOVERY_SCAN_JOB)) == 1  # 链保留，拨回即恢复
    sched.close()


# ------------------------------------------------------ 本体 / fail-closed


def test_system_jobs_module_has_no_taskiq_dependency():
    source = (REPO_ROOT / "src/tasks/system_jobs.py").read_text(encoding="utf-8")
    import_lines = [
        line for line in source.splitlines()
        if line.startswith(("import ", "from "))
    ]
    assert not any("taskiq" in line for line in import_lines)


def test_handlers_no_longer_take_taskiq_context():
    from src.tasks import handlers

    for fn in (handlers.recovery_scan, handlers.audit_reconciliation_nightly):
        assert "ctx" not in inspect.signature(fn).parameters


async def test_audit_failure_is_fail_closed(tmp_path, monkeypatch):
    def broken_log_event(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(system_jobs, "log_event", broken_log_event)
    # recovery：扫描后审计失败 → 作业失败（不悄悄跑完）
    with pytest.raises(RuntimeError, match="audit unavailable"):
        await system_jobs.run_recovery_scan(journal_path=str(tmp_path / "j.db"))
    # audit 对账：started 审计失败 → 本体不跑
    ran = []
    import src.workflow.audit_reconciliation as recon

    monkeypatch.setattr(recon, "run_nightly", lambda **kw: ran.append(kw))
    with pytest.raises(RuntimeError, match="audit unavailable"):
        await system_jobs.run_audit_reconciliation()
    assert ran == []


async def test_legacy_handler_entrypoints_still_work(tmp_path):
    # 存量 taskiq 行排空/legacy 投递走的薄封装：无 Context 也能跑
    from src.tasks import handlers

    result = await handlers.recovery_scan(journal_path=str(tmp_path / "j.db"))
    assert result["count"] == 0
    assert result["task_id"]


async def test_audit_early_execution_chain_survives(tmp_path, monkeypatch):
    # soak 2026-12-17 实证 bug：audit 行被提前执行（时钟回拨/人工提前
    # 触发）时，自续排按 now 派生与本行同 job_key 被去重，完成后零
    # pending、链静默死亡。修复：按本行 target_date 次日派生。
    monkeypatch.delenv("JARVIS_TASKIQ_LEGACY", raising=False)
    calls = []

    async def fake_audit(**kwargs):
        calls.append(kwargs)
        return {"counts": {"total": 0}}

    monkeypatch.setattr(system_jobs, "run_audit_reconciliation", fake_audit)
    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))  # UTC 中午
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    # 本行 target 是次日 03:30，却在今天中午被提前执行
    job_id = sched.enqueue(
        AUDIT_RECONCILIATION_JOB,
        run_at=clock(),
        job_key="jarvis.system.audit_reconciliation:2026-12-18",
        payload={"target_date": "2026-12-18"},
        reentrant=True,
        space_id=None,
    )
    assert await _drive(
        sched, lambda: sched.get_job(job_id)["status"] == COMPLETED
    )
    pending = _pending(sched, AUDIT_RECONCILIATION_JOB)
    assert len(pending) == 1  # 链存活，不是零 pending
    assert pending[0]["job_key"] == "jarvis.system.audit_reconciliation:2026-12-19"
    assert pending[0]["run_at"] == "2026-12-19T03:30:00"
    sched.close()


async def test_recovery_early_execution_chain_survives(tmp_path, monkeypatch):
    # 同类：recovery 行 slot 在未来却被提前执行，下一 slot 须按
    # 本行 slot+1 派生，不能与本行同 key 被去重致链死亡。
    monkeypatch.delenv("JARVIS_TASKIQ_LEGACY", raising=False)
    monkeypatch.setenv("JARVIS_RECOVERY_SCAN_INTERVAL", "300")
    calls = []

    async def fake_scan(**kwargs):
        calls.append(kwargs)
        return {"count": 0}

    monkeypatch.setattr(system_jobs, "run_recovery_scan", fake_scan)
    clock = FakeClock(datetime(2026, 12, 17, 12, 0, 0))
    sched = _scheduler(tmp_path, clock)
    register_system_jobs(sched)
    future_slot = recovery_slot(clock(), 300) + 10
    job_id = sched.enqueue(
        RECOVERY_SCAN_JOB,
        run_at=clock(),
        job_key=recovery_job_key(future_slot),
        payload={"interval_seconds": 300, "slot": future_slot},
        reentrant=True,
        space_id=None,
    )
    assert await _drive(
        sched, lambda: sched.get_job(job_id)["status"] == COMPLETED
    )
    pending = _pending(sched, RECOVERY_SCAN_JOB)
    assert len(pending) == 1
    assert pending[0]["job_key"] == recovery_job_key(future_slot + 1)
    sched.close()


# ------------------------------------------------- 子进程：默认不投 taskiq


def test_scheduler_default_delivers_local_not_taskiq(tmp_path):
    env = os.environ.copy()
    env.pop("JARVIS_TASKIQ_LEGACY", None)
    env["JARVIS_TASK_BROKER"] = "sqlite"
    env["JARVIS_TASK_DB"] = str(tmp_path / "queue.db")
    env["JARVIS_TASK_JOURNAL"] = str(tmp_path / "tasks.journal")
    env["JARVIS_WORKSPACE_ROOT"] = str(tmp_path / "workspace")
    env["AUDIT_DB_PATH"] = str(tmp_path / "audit.db")
    env["JARVIS_RECOVERY_SCAN_INTERVAL"] = "5"
    env["PYTHONPATH"] = str(REPO_ROOT)
    Path(env["JARVIS_WORKSPACE_ROOT"]).mkdir(parents=True, exist_ok=True)

    proc = subprocess.Popen(
        [sys.executable, "-m", "src.workers.scheduler", "--poll-interval", "0.2"],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        from src.kernels.audit import AuditStore

        store = AuditStore(env["AUDIT_DB_PATH"])
        actions = set()
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                stdout, stderr = proc.communicate()
                raise AssertionError(
                    f"scheduler exited early rc={proc.returncode}\n"
                    f"stdout={stdout}\nstderr={stderr}"
                )
            events = store.query_events(principal_id="jarvis-worker")
            actions = {
                (event.get("details") or {}).get("action")
                for event in events
                if isinstance(event.get("details"), dict)
            }
            if "recovery_scan.completed" in actions:
                break
            time.sleep(0.2)
        # 本地链真的跑了恢复扫描（网关/调度宿主形态不再断链）
        assert "recovery_scan.completed" in actions
        assert "scheduler.start" in actions
    finally:
        proc.terminate()
        try:
            proc.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()

    # taskiq 队列零新行：默认投递不双投
    from src.tasks.sqlite_broker import SqliteTaskBroker

    broker = SqliteTaskBroker(env["JARVIS_TASK_DB"])
    try:
        assert broker.pending_count() == 0
        assert broker.running_count() == 0
    finally:
        asyncio.run(broker.shutdown())
