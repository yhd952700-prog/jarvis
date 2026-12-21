"""真调度器烟测（能力阶段，宪章决定 ④）。

链路：cron 解析 → 到时触发 → 执行例程 → 记录可查 → 失败重试/告警；
执行窗口与手动/自动按 Grok routines 语义（自然语言时间 + 执行窗口 +
手动/自动开关）。失败口径分两层（见 docs/SCHEDULER.md）：
- 动作失败（例程本身没跑成）：记失败运行 + 立即通知，下一次到点
  再试，连续 3 次自动暂停；
-  infra 失败（触发作业本身抛错）：LocalScheduler 指数退避重试，
  耗尽进死信 + 通知。
"""

from __future__ import annotations

import asyncio
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

# 仓库根 plugins/ 与 src/plugins/ 同名碰撞（见 tests/test_all_plugins.py）：
# 仓库根强制置顶 + 逐出解析到非仓库根的缓存项，plugins 恒绑定仓库根目录。
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) in sys.path:
    sys.path.remove(str(_ROOT))
sys.path.insert(0, str(_ROOT))
_cached_plugins = sys.modules.get("plugins")
if _cached_plugins is not None:
    _cached_paths = [str(p) for p in getattr(_cached_plugins, "__path__", [])]
    if str(_ROOT / "plugins") not in _cached_paths:
        for _mod_name in [m for m in sys.modules if m == "plugins" or m.startswith("plugins.")]:
            del sys.modules[_mod_name]

from plugins.cron.cron_plugin import CronPlugin  # noqa: E402
from src.gateway import scheduler_status
from src.tasks import routines as routines_module
from src.tasks.local_handlers import _make_routine_fire_handler
from src.tasks.local_scheduler import LocalScheduler
from src.tasks.natural_schedule import parse_natural_schedule
from src.tasks.routines import (
    ROUTINE_FIRE_JOB,
    RoutineRunner,
    RoutineStore,
    in_execution_window,
)


class FakeClock:
    """Deterministic naive-UTC clock, same shape as ``src._time.utc_now``."""

    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime(2026, 1, 1, 0, 0, 0)

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: float) -> None:
        self.current = self.current + timedelta(seconds=seconds)


def _scheduler(tmp_path: Path, clock: FakeClock, **kwargs) -> LocalScheduler:
    kwargs.setdefault("max_concurrency", 2)
    kwargs.setdefault("tick_seconds", 0.01)
    kwargs.setdefault("audit_sink", lambda action, outcome, details: None)
    return LocalScheduler(str(tmp_path / "sched.db"), now_fn=clock, **kwargs)


async def _drive(scheduler: LocalScheduler, predicate, *, timeout: float = 5.0) -> bool:
    """Run the scheduler loop until ``predicate`` is true (or timeout)."""
    runner = asyncio.create_task(scheduler.run())
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            await asyncio.sleep(0.02)
        return bool(predicate())
    finally:
        scheduler.stop()
        await asyncio.wait_for(runner, timeout=5.0)


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(routines_module, "notify_chat", lambda text: True)
    s = RoutineStore(db_path=str(tmp_path / "routines.db"))
    monkeypatch.setattr(routines_module, "get_routine_store", lambda path=None: s)
    yield s
    s.close()


def _mk(store, name="烟测例程", schedule="* * * * *", **kwargs):
    params = dict(
        name=name, owner_account_id="boss", created_by="boss",
        trigger_type="schedule", schedule=schedule, timezone_name="UTC",
        action_kind="chat_message", action_text="烟测消息",
        plan_title="", plan_goal="", plan_steps=[],
    )
    params.update(kwargs)
    return store.create_routine(**params)


# ── 自然语言时间 ─────────────────────────────────────────────

@pytest.mark.parametrize("text,cron", [
    ("每天早上 8 点", "0 8 * * *"),
    ("每天下午 3 点", "0 15 * * *"),
    ("每天 9:30", "30 9 * * *"),
    ("每周一三五 9:30", "30 9 * * 1,3,5"),
    ("工作日 8:30", "30 8 * * 1-5"),
    ("周末 10 点", "0 10 * * 0,6"),
    ("每月 1 号 9 点", "0 9 1 * *"),
    ("每小时", "0 * * * *"),
    ("每 15 分钟", "*/15 * * * *"),
    ("每分钟", "*/1 * * * *"),  # TS preset 规范形（Rakazo Interval 1）
    ("every day at 9am", "0 9 * * *"),
    ("every weekday at 8:30", "30 8 * * 1-5"),
    ("every Monday at 9am", "0 9 * * 1"),
    ("monthly on the 1st at 9am", "0 9 1 * *"),
    ("0 8 * * *", "0 8 * * *"),
])
def test_natural_schedule_cases(text, cron):
    assert parse_natural_schedule(text)["cron"] == cron


@pytest.mark.parametrize("bad", ["明天 9 点", "每天", "", "下周一开会"])
def test_natural_schedule_rejects(bad):
    with pytest.raises(ValueError):
        parse_natural_schedule(bad)


# ── cron 插件收敛到正典 ──────────────────────────────────────

def test_cron_plugin_delegates_to_canonical():
    plugin = CronPlugin()
    plugin.initialize()
    plugin.activate()
    parsed = plugin.parse("0 9 1 * mon")
    assert parsed.is_valid
    assert parsed.fields["day_of_month"].values == [1]
    assert parsed.fields["day_of_week"].values == [1]
    # 5/15 标准语义：05/20/35/50，不是只在 :05。
    assert plugin.next_run("5/15 * * * *", datetime(2026, 11, 17, 10, 7)) == (
        datetime(2026, 11, 17, 10, 20)
    )
    assert plugin.next_run("0 9 * * *", datetime(2026, 11, 17, 8, 0)) == (
        datetime(2026, 11, 17, 9, 0)
    )
    assert plugin.parse("61 * * * *").is_valid is False
    assert "At 08:00" in plugin.describe("0 8 * * 1-5")["description"]


# ── 执行窗口与手动/自动 ─────────────────────────────────────

def _ts(hour: int) -> float:
    return datetime(2026, 12, 4, hour, 0, tzinfo=timezone.utc).timestamp()


def test_execution_window_day_overnight_and_full_day(store):
    day = _mk(store, name="白班", schedule="0 9 * * *")
    assert in_execution_window(day, _ts(9)) is True
    assert in_execution_window(day, _ts(23)) is False
    night = _mk(store, name="夜班", schedule="0 23 * * *",
                window_start="22:00", window_end="06:00")
    assert in_execution_window(night, _ts(23)) is True
    assert in_execution_window(night, _ts(5)) is True
    assert in_execution_window(night, _ts(12)) is False
    full = _mk(store, name="全天", schedule="0 9 * * *",
               window_start="00:00", window_end="00:00")
    assert in_execution_window(full, _ts(3)) is True


def test_fire_outside_window_records_skipped(store, monkeypatch):
    sent: list = []
    monkeypatch.setattr(routines_module, "notify_chat", lambda t: sent.append(t) or True)
    routine = _mk(store, name="午报", schedule="0 23 * * *")
    store.update_routine(routine["routine_id"], next_run_at=_ts(23) - 60)
    runner = RoutineRunner(store)
    record = runner._fire_one(store.get_routine(routine["routine_id"]), _ts(23))
    assert record is not None and record["status"] == "skipped"
    assert "执行窗口" in (record["result_text"] or "")
    assert sent == []  # 窗口外跳过不打扰用户


def test_fire_window_judged_by_execution_moment(store, monkeypatch):
    """窗口按执行时刻判：到点 07:59（窗外）、执行 08:00（窗内）应当跑。

    回归：旧测试 test_briefing_routine_actually_fires 即 8 点简报
    到点 07:59、执行 08:00；按到点判会误跳过。
    """
    sent: list = []
    monkeypatch.setattr(routines_module, "notify_chat", lambda t: sent.append(t) or True)
    routine = _mk(store, name="晨报", schedule="0 8 * * *")
    store.update_routine(routine["routine_id"], next_run_at=_ts(7) + 59 * 60)
    runner = RoutineRunner(store)
    record = runner._fire_one(store.get_routine(routine["routine_id"]), _ts(8))
    assert record is not None and record["status"] == "success"
    assert "烟测消息" in sent[0]


def test_fire_manual_mode_awaits_approval_then_manual_run(store, monkeypatch):
    sent: list = []
    monkeypatch.setattr(routines_module, "notify_chat", lambda t: sent.append(t) or True)
    routine = _mk(store, name="手动例程", schedule="* * * * *", auto_run=False)
    store.update_routine(routine["routine_id"], next_run_at=_ts(9) - 60)
    runner = RoutineRunner(store)
    record = runner._fire_one(store.get_routine(routine["routine_id"]), _ts(9))
    assert record is not None and record["status"] == "awaiting_approval"
    assert len(sent) == 1 and "手动模式" in sent[0]
    # “手动跑一次”即批准动作：执行成功，动作正文真的发出。
    approved = runner.run_once(store.get_routine(routine["routine_id"]),
                               trigger="manual")
    assert approved["status"] == "success"
    assert "烟测消息" in sent[-1]


# ── 全链路：触发 → 执行 → 记录 → 自续排 ─────────────────────

@pytest.mark.asyncio
async def test_routine_fire_full_chain(tmp_path, store, monkeypatch):
    sent: list = []
    monkeypatch.setattr(routines_module, "notify_chat", lambda t: sent.append(t) or True)
    # 时间钉死在窗口内：例程执行窗口是 08:00-22:00 UTC，真实墙钟在窗口外
    # 时 _fire_one 判窗口外不执行；FakeClock 只驱动调度，不驱动窗口判定。
    now = datetime(2026, 1, 1, 12, 0, 0)
    clock = FakeClock(start=now)
    scheduler = _scheduler(tmp_path, clock)
    scheduler.register(ROUTINE_FIRE_JOB, _make_routine_fire_handler(scheduler))
    try:
        routine = _mk(store, name="链路例程", schedule="* * * * *")
        first_due = (now + timedelta(seconds=60)).replace(tzinfo=timezone.utc).timestamp()
        store.update_routine(routine["routine_id"], next_run_at=first_due)
        from src.tasks.routines import enqueue_routine_fire

        job_id = enqueue_routine_fire(scheduler, store.get_routine(routine["routine_id"]))
        assert job_id is not None
        clock.advance(61)
        fired = await _drive(
            scheduler,
            lambda: (
                any(
                    run["status"] == "success"
                    for run in store.list_runs(routine["routine_id"])
                )
                and scheduler.get_job(job_id)["status"] == "completed"
            ),
            timeout=5.0,
        )
        assert fired, "到点后例程没有执行出 success 记录"
        assert sent and "烟测消息" in sent[0]
        # 执行记录可查：调度器作业已完成，下一回到点已续排。
        assert scheduler.get_job(job_id)["status"] == "completed"
        pending = scheduler.list_jobs(status="pending")
        assert len(pending) == 1
        assert pending[0]["job_name"] == ROUTINE_FIRE_JOB
        assert pending[0]["payload"]["routine_id"] == routine["routine_id"]
        assert pending[0]["job_key"] != scheduler.get_job(job_id)["job_key"]
        # 续排的到点在本次到点之后（每分钟例程：约 60 秒后）。
        assert datetime.fromisoformat(pending[0]["run_at"]).timestamp() > first_due
        # 心跳已落点。
        assert routines_module.ROUTINE_FIRE_HEARTBEAT["fired_count"] >= 1
        assert routines_module.ROUTINE_FIRE_HEARTBEAT["last_status"] == "success"
    finally:
        scheduler.close()


@pytest.mark.asyncio
async def test_action_failure_retries_next_occurrence(tmp_path, store, monkeypatch):
    """动作失败：记失败运行 + 通知，作业本身完成，下一次到点再试。"""
    sent: list = []
    monkeypatch.setattr(routines_module, "notify_chat", lambda t: sent.append(t) or False)
    # 时间钉死在窗口内（同 test_routine_fire_full_chain：窗口外不执行）。
    now = datetime(2026, 1, 1, 12, 0, 0)
    clock = FakeClock(start=now)
    scheduler = _scheduler(tmp_path, clock)
    scheduler.register(ROUTINE_FIRE_JOB, _make_routine_fire_handler(scheduler))
    try:
        routine = _mk(store, name="必败例程", schedule="* * * * *")
        first_due = (now + timedelta(seconds=60)).replace(tzinfo=timezone.utc).timestamp()
        store.update_routine(routine["routine_id"], next_run_at=first_due)
        from src.tasks.routines import enqueue_routine_fire

        job_id = enqueue_routine_fire(scheduler, store.get_routine(routine["routine_id"]))
        clock.advance(61)
        failed = await _drive(
            scheduler,
            lambda: (
                any(
                    run["status"] == "failed"
                    for run in store.list_runs(routine["routine_id"])
                )
                and scheduler.get_job(job_id)["status"] == "completed"
            ),
            timeout=5.0,
        )
        assert failed, "动作失败没有记 failed 运行"
        assert any("没跑成" in text for text in sent)
        # 作业完成（不是死信），下一次到点已续排——失败在下次到点重试。
        assert scheduler.get_job(job_id)["status"] == "completed"
        assert len(scheduler.list_jobs(status="pending")) == 1
        assert scheduler.dead_letter_count() == 0
    finally:
        scheduler.close()


@pytest.mark.asyncio
async def test_infra_failure_retries_then_dead_letters(tmp_path, store, monkeypatch):
    """infra 失败（触发作业本身抛错）：指数退避重试，耗尽进死信 + 通知。"""
    sent: list = []
    monkeypatch.setattr(routines_module, "notify_chat", lambda t: sent.append(t) or True)

    def _boom(*args, **kwargs):
        raise RuntimeError("例程库暂时读不到")

    monkeypatch.setattr(routines_module, "get_routine_store", _boom)
    scheduler = LocalScheduler(
        str(tmp_path / "sched.db"),
        tick_seconds=0.01,
        audit_sink=lambda action, outcome, details: None,
    )
    scheduler.register(ROUTINE_FIRE_JOB, _make_routine_fire_handler(scheduler))
    try:
        job_id = scheduler.enqueue(
            ROUTINE_FIRE_JOB,
            delay_seconds=0.05,
            job_key="smoke-infra-fail",
            payload={"routine_id": "routine_gone", "occurrence": time.time()},
            max_attempts=2,
            backoff_seconds=0.05,
        )
        dead = await _drive(
            scheduler, lambda: scheduler.dead_letter_count() >= 1, timeout=5.0
        )
        assert dead, "重试耗尽后没有进死信"
        assert scheduler.get_job(job_id)["status"] == "dead"
        assert scheduler.get_job(job_id)["attempts"] == 2
    finally:
        scheduler.close()


# ── 调度器查询面 ─────────────────────────────────────────────

def test_scheduler_status_endpoints(tmp_path):
    scheduler = LocalScheduler(
        str(tmp_path / "sched.db"),
        audit_sink=lambda action, outcome, details: None,
    )
    try:
        job_id = scheduler.enqueue("smoke.job", delay_seconds=60)
        app = FastAPI()
        app.include_router(
            scheduler_status.build_router(viewer_dependency=lambda: object())
        )

        class _Host:
            def __init__(self, sched):
                self.scheduler = sched

        app.state.local_scheduler_host = _Host(scheduler)
        client = TestClient(app, raise_server_exceptions=False)
        stats = client.get("/v1/scheduler/stats")
        assert stats.status_code == 200, stats.text
        assert stats.json()["by_status"] == {"pending": 1}
        jobs = client.get("/v1/scheduler/jobs")
        assert jobs.status_code == 200
        assert jobs.json()["jobs"][0]["id"] == job_id
        one = client.get(f"/v1/scheduler/jobs/{job_id}")
        assert one.status_code == 200
        assert one.json()["job"]["job_name"] == "smoke.job"
        assert client.get("/v1/scheduler/jobs/999999").status_code == 404
        assert client.get("/v1/scheduler/dead-letters").json() == {"dead_letters": []}

        app.state.local_scheduler_host = None
        assert client.get("/v1/scheduler/stats").status_code == 503
    finally:
        scheduler.close()
