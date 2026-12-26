"""三条间隔链收敛回归测试（2026-12-17）。

旧毛病：email_poll / routine_triggers / bot_patrol 的 seed 与 handler
自续排 key 都是 ``<prefix>:<now+interval iso>`` 时刻派生，每次重启
seed 时刻不同即播一条新链、旧链自续排不死，链数随重启累积
（heartbeat 同类毛病已先修，见 test_heartbeat_converge.py）。

覆盖（每条链参数化）：多次 seed/跨 slot 重启只剩一条链、并发 seed
原子性、存量 legacy 多链启动收敛（保留一条、其余 cancelled 且行
不删、Space 行不触碰）、stale running、间隔配置变更/远未来残留
重播、seed key 撞车回滚、handler 续链转 slot key、非整数间隔
边界；外加 seed_local_jobs 全链只剩一条的集成断言。
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.tasks.local_handlers import (
    BOT_PATROL_JOB,
    BOT_PATROL_KEY_PREFIX,
    EMAIL_POLL_JOB,
    EMAIL_POLL_KEY_PREFIX,
    ROUTINE_TRIGGERS_JOB,
    ROUTINE_TRIGGERS_KEY_PREFIX,
    bot_patrol,
    email_poll,
    interval_job_key,
    interval_slot,
    interval_slot_start,
    routine_triggers_poll,
    seed_bot_patrol,
    seed_email_poll,
    seed_local_jobs,
    seed_routine_triggers,
)
from src.tasks.local_scheduler import (
    ACTIVE_STATUSES,
    CANCELLED,
    PENDING,
    RUNNING,
    JobKeyConflictError,
    LocalScheduler,
)

START = datetime(2026, 12, 17, 12, 0, 0)  # naive UTC，900/300s slot 对齐


class FakeClock:
    def __init__(self, start: datetime = START) -> None:
        self.current = start

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: float) -> None:
        self.current += timedelta(seconds=seconds)


CHAINS = [
    pytest.param(
        SimpleNamespace(
            job=EMAIL_POLL_JOB,
            prefix=EMAIL_POLL_KEY_PREFIX,
            seed=seed_email_poll,
            handler=email_poll,
            env="JARVIS_EMAIL_POLL_INTERVAL",
            interval=900.0,
            audit="local_scheduler.email_poll_converged",
            fractional=61.7,
        ),
        id="email_poll",
    ),
    pytest.param(
        SimpleNamespace(
            job=ROUTINE_TRIGGERS_JOB,
            prefix=ROUTINE_TRIGGERS_KEY_PREFIX,
            seed=seed_routine_triggers,
            handler=routine_triggers_poll,
            env="JARVIS_ROUTINE_TRIGGERS_INTERVAL",
            interval=300.0,
            audit="local_scheduler.routine_triggers_converged",
            fractional=33.3,
        ),
        id="routine_triggers",
    ),
    pytest.param(
        SimpleNamespace(
            job=BOT_PATROL_JOB,
            prefix=BOT_PATROL_KEY_PREFIX,
            seed=seed_bot_patrol,
            handler=bot_patrol,
            env="JARVIS_BOT_PATROL_INTERVAL",
            interval=300.0,
            audit="local_scheduler.bot_patrol_converged",
            fractional=33.3,
        ),
        id="bot_patrol",
    ),
]


@pytest.fixture(autouse=True)
def _default_intervals(monkeypatch):
    for env in (
        "JARVIS_EMAIL_POLL_INTERVAL",
        "JARVIS_ROUTINE_TRIGGERS_INTERVAL",
        "JARVIS_BOT_PATROL_INTERVAL",
        "JARVIS_LOCAL_HEARTBEAT_INTERVAL",
    ):
        monkeypatch.delenv(env, raising=False)


@pytest.fixture(autouse=True)
def _stub_chain_work(monkeypatch):
    """handler 的真实工作全部打桩：本文件只测链的续排/收敛。"""
    monkeypatch.setattr(
        "src.ai.email_rules.poll_gmail_once",
        lambda: {"ran": False, "reason": "off", "matched": 0},
    )

    async def _patrol():
        return {"bots": [], "restarted": 0, "escalated": 0, "estop_active": False}

    monkeypatch.setattr("src.ai.bot_patrol.run_patrol_once", _patrol)
    monkeypatch.setattr("src.tasks.routines.get_routine_store", lambda: object())
    monkeypatch.setattr("src.tasks.routines.RoutineRunner", lambda store: object())
    monkeypatch.setattr(
        "src.tasks.routines.poll_email_triggers",
        lambda store, runner: {"ran": False, "reason": "off", "fired": []},
    )
    monkeypatch.setattr(
        "src.tasks.routines.poll_calendar_triggers",
        lambda store, runner: {"fired": []},
    )


def _scheduler(tmp_path: Path, clock: FakeClock, events=None, **kwargs) -> LocalScheduler:
    kwargs.setdefault("tick_seconds", 0.01)
    if events is not None:
        kwargs.setdefault(
            "audit_sink",
            lambda action, outcome, details: events.append((action, outcome, details)),
        )
    else:
        kwargs.setdefault("audit_sink", lambda action, outcome, details: None)
    return LocalScheduler(str(tmp_path / "sched.db"), now_fn=clock, **kwargs)


def _active(sched: LocalScheduler, job_name: str, *, space_id=None) -> list[dict]:
    return [
        job
        for job in sched.list_jobs(None, 500)
        if job["job_name"] == job_name
        and job["status"] in ACTIVE_STATUSES
        and job["space_id"] == space_id
    ]


def _legacy_chain(sched, clock, chain, *, offset_seconds):
    """按旧实现形态造一条存量链行（now+interval 时刻派生 key）。"""
    run_at = clock() + timedelta(seconds=offset_seconds)
    return sched.enqueue(
        chain.job,
        run_at=run_at,
        job_key=f"{chain.prefix}:{run_at.isoformat()}",
        payload={"interval_seconds": chain.interval},
    )


# ------------------------------------------------------------ 幂等播种


@pytest.mark.parametrize("chain", CHAINS)
def test_seed_many_times_same_slot_one_chain(tmp_path, chain):
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    ids = {chain.seed(sched) for _ in range(5)}
    assert len(ids) == 1
    active = _active(sched, chain.job)
    assert len(active) == 1
    next_slot = interval_slot(clock(), chain.interval) + 1
    assert active[0]["job_key"] == interval_job_key(
        chain.prefix, chain.interval, next_slot
    )
    # seed 排下一 slot 起点（保留首跑延迟，不立即跑）。
    assert active[0]["run_at"] == interval_slot_start(
        next_slot, chain.interval
    ).isoformat()
    assert active[0]["payload"] == {
        "interval_seconds": chain.interval,
        "slot": next_slot,
    }
    sched.close()


@pytest.mark.parametrize("chain", CHAINS)
def test_restart_across_slots_without_running_stays_one_chain(tmp_path, chain):
    """重启模拟：进程每次 seed 后没来得及 tick 就死，跨多个 slot。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    first = chain.seed(sched)
    for advance in (chain.interval + 1, 1000, 86400):
        clock.advance(advance)
        assert chain.seed(sched) == first  # 保留逾期链，不播新链
        assert len(_active(sched, chain.job)) == 1
    sched.close()


@pytest.mark.parametrize("chain", CHAINS)
def test_concurrent_seed_from_separate_instances_one_chain(tmp_path, chain):
    clock = FakeClock()
    instances = [_scheduler(tmp_path, clock) for _ in range(4)]
    errors: list[BaseException] = []

    def _seed(sched):
        try:
            for _ in range(3):
                chain.seed(sched)
        except BaseException as exc:  # noqa: BLE001 - 收集后统一断言
            errors.append(exc)

    threads = [threading.Thread(target=_seed, args=(s,)) for s in instances]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert not errors
    assert len(_active(instances[0], chain.job)) == 1
    for sched in instances:
        sched.close()


# ------------------------------------------------------------ 存量收敛


@pytest.mark.parametrize("chain", CHAINS)
def test_legacy_multiple_chains_converge_keep_one_cancel_rest(tmp_path, chain):
    clock = FakeClock()
    events: list = []
    sched = _scheduler(tmp_path, clock, events)
    overdue = _legacy_chain(sched, clock, chain, offset_seconds=-120)
    dup1 = _legacy_chain(sched, clock, chain, offset_seconds=60)
    dup2 = _legacy_chain(sched, clock, chain, offset_seconds=120)
    # Space 归属同名行与其它作业：收敛绝不触碰。
    space_row = sched.enqueue(
        chain.job,
        run_at=clock(),
        job_key=f"space-{chain.prefix}",
        payload={"interval_seconds": chain.interval},
        space_id="space-a",
    )
    other = sched.enqueue("jarvis.other", run_at=clock(), job_key="other-1")

    kept = chain.seed(sched)

    assert kept == overdue  # 保留最早到期的 pending 链
    assert [job["id"] for job in _active(sched, chain.job)] == [overdue]
    for dup in (dup1, dup2):
        row = sched.get_job(dup)
        assert row is not None  # 标记取消，不删行
        assert row["status"] == CANCELLED
    assert sched.get_job(space_row)["status"] == PENDING
    assert sched.get_job(other)["status"] == PENDING
    converged = [e for e in events if e[0] == chain.audit]
    assert len(converged) == 1
    assert sorted(converged[0][2]["cancelled_job_ids"]) == sorted([dup1, dup2])
    # 再 seed（又一次重启）仍一条，不重复取消、不播新行。
    assert chain.seed(sched) == overdue
    assert len(_active(sched, chain.job)) == 1
    sched.close()


@pytest.mark.parametrize("chain", CHAINS)
def test_stale_running_plus_pending_next_keeps_pending(tmp_path, chain):
    """崩溃残留：running 行 + 已排好的下一跳 pending，保留 pending。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    running_id = _legacy_chain(sched, clock, chain, offset_seconds=-60)
    next_slot = interval_slot(clock(), chain.interval) + 1
    pending_id = sched.enqueue(
        chain.job,
        run_at=interval_slot_start(next_slot, chain.interval),
        job_key=interval_job_key(chain.prefix, chain.interval, next_slot),
        payload={"interval_seconds": chain.interval, "slot": next_slot},
    )
    conn = sqlite3.connect(str(tmp_path / "sched.db"))
    conn.execute("UPDATE local_jobs SET status = ? WHERE id = ?", (RUNNING, running_id))
    conn.commit()
    conn.close()

    assert chain.seed(sched) == pending_id
    assert sched.get_job(running_id)["status"] == CANCELLED
    assert [job["id"] for job in _active(sched, chain.job)] == [pending_id]
    sched.close()


@pytest.mark.parametrize("chain", CHAINS)
def test_interval_change_reseeds_and_cancels_old_chain(tmp_path, chain, monkeypatch):
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    old = chain.seed(sched)
    monkeypatch.setenv(chain.env, "60")
    clock.advance(10)
    new = chain.seed(sched)
    assert new != old
    assert sched.get_job(old)["status"] == CANCELLED
    active = _active(sched, chain.job)
    assert len(active) == 1
    assert active[0]["payload"]["interval_seconds"] == 60.0
    next_slot = interval_slot(clock(), 60.0) + 1
    assert active[0]["job_key"] == interval_job_key(chain.prefix, 60.0, next_slot)
    assert active[0]["run_at"] == interval_slot_start(next_slot, 60.0).isoformat()
    sched.close()


@pytest.mark.parametrize("chain", CHAINS)
def test_far_future_chain_is_reseeded_not_kept(tmp_path, chain):
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    far = _legacy_chain(sched, clock, chain, offset_seconds=chain.interval * 4)
    kept = chain.seed(sched)
    assert kept != far
    assert sched.get_job(far)["status"] == CANCELLED
    active = _active(sched, chain.job)
    assert len(active) == 1
    next_slot = interval_slot(clock(), chain.interval) + 1
    assert active[0]["run_at"] == interval_slot_start(
        next_slot, chain.interval
    ).isoformat()
    sched.close()


@pytest.mark.parametrize("chain", CHAINS)
def test_seed_key_clash_rolls_back_without_cancelling(tmp_path, chain):
    """seed key 被其它作业占用：报错且旧链原样保留（事务回滚）。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    next_slot = interval_slot(clock(), chain.interval) + 1
    sched.enqueue(
        "jarvis.other",
        run_at=clock(),
        job_key=interval_job_key(chain.prefix, chain.interval, next_slot),
    )
    # 无合格链（间隔不符）才会走到播种撞 key；两条旧链都应保留。
    legacy1 = sched.enqueue(
        chain.job,
        run_at=clock(),
        job_key=f"{chain.prefix}:legacy-x",
        payload={"interval_seconds": 999.0},
    )
    legacy2 = sched.enqueue(
        chain.job,
        run_at=clock() + timedelta(seconds=30),
        job_key=f"{chain.prefix}:legacy-y",
        payload={"interval_seconds": 999.0},
    )
    with pytest.raises(JobKeyConflictError):
        chain.seed(sched)
    assert sched.get_job(legacy1)["status"] == PENDING
    assert sched.get_job(legacy2)["status"] == PENDING
    sched.close()


# ------------------------------------------------------------ 正常执行


@pytest.mark.parametrize("chain", CHAINS)
async def test_handler_chains_next_slot_with_slot_key(tmp_path, chain):
    """handler 跑完恰好续一条下一 slot 链（legacy 链亦就此迁移）。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    # 先按旧形态留三条 legacy 链，seed 收敛为一条后再跑 handler。
    _legacy_chain(sched, clock, chain, offset_seconds=-30)
    _legacy_chain(sched, clock, chain, offset_seconds=90)
    _legacy_chain(sched, clock, chain, offset_seconds=180)
    chain.seed(sched)
    assert len(_active(sched, chain.job)) == 1

    result = await chain.handler(sched, chain.interval)

    pending = [
        job
        for job in _active(sched, chain.job)
        if job["job_key"]
        == interval_job_key(
            chain.prefix, chain.interval, interval_slot(clock(), chain.interval) + 1
        )
    ]
    assert len(pending) == 1
    next_slot = interval_slot(clock(), chain.interval) + 1
    assert pending[0]["run_at"] == interval_slot_start(
        next_slot, chain.interval
    ).isoformat()
    assert pending[0]["payload"] == {
        "interval_seconds": chain.interval,
        "slot": next_slot,
    }
    assert result["slot"] == next_slot
    assert result["next_run_at"] == pending[0]["run_at"]
    sched.close()


@pytest.mark.parametrize("chain", CHAINS)
async def test_fractional_interval_boundary_chains_into_future(tmp_path, chain):
    """非整数间隔在 slot 边界反算不落回当前 slot 断链。"""
    clock = FakeClock(interval_slot_start(1000, chain.fractional))
    sched = _scheduler(tmp_path, clock)
    result = await chain.handler(sched, chain.fractional)
    pending = _active(sched, chain.job)
    assert len(pending) == 1
    assert pending[0]["run_at"] > clock().isoformat()
    assert result["next_run_at"] == pending[0]["run_at"]
    sched.close()


# ------------------------------------------------------------ 集成


def test_seed_local_jobs_twice_each_interval_chain_stays_one(tmp_path, monkeypatch):
    """seed_local_jobs 反复调用（重启模拟）：三链+心跳各恰好一条。"""
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    # 存量 legacy 多链先在位，seed_local_jobs 须一并收敛。
    for chain in (c.values[0] for c in CHAINS):
        _legacy_chain(sched, clock, chain, offset_seconds=60)
        _legacy_chain(sched, clock, chain, offset_seconds=120)
    first = seed_local_jobs(sched)
    # 同 slot 内重启：全部 id 稳定（跨 slot 的三链保留逾期链已在
    # 上面参数化用例覆盖；recovery_scan 的 seed 是当前 slot 立即
    # 跑，跨 slot 会播新行，不在本任务范围）。
    clock.advance(100)
    second = seed_local_jobs(sched)
    # 核心10(心跳/备份/清理/邮件/例程触发/巡检/记忆睡眠/成本异常/残留观察/dispatch watchdog) + 系统作业×3，id 全部稳定。
    assert len(first) == 13
    assert second == first
    for job_name in (
        "jarvis.local.heartbeat",
        EMAIL_POLL_JOB,
        ROUTINE_TRIGGERS_JOB,
        BOT_PATROL_JOB,
    ):
        assert len(_active(sched, job_name)) == 1, job_name
    sched.close()
