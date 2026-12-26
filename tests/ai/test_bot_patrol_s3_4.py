"""S3-4 巡检：停摆判据、绝不拉起硬约束、护栏（上限/退避/试用期从严）。

判据与护栏口径见 src/ai/bot_patrol.py 模块 docstring（写成文）。
拉起动作以注入的假 restarter 验证；另有一条真 ResidentPump 端到端：
从未启动的泵被巡检真拉起并把活干完。
"""

from __future__ import annotations

import asyncio
import json

import pytest

from src.ai import bot_patrol
from src.ai.bot_patrol import assess_pump, run_patrol_once
from src.gateway.a2a import DispatchQueue


def _status(**over):
    base = {
        "bot_id": "bot-1",
        "state": "running",
        "stop_reason": None,
        "resident": True,
        "started_at": 100.0,
        "tracked_goals": {"g1": "running"},
        "monthly_tokens_used": 10,
        "current_item_id": "i1",
        "deferred": 0,
    }
    base.update(over)
    return base


_QUEUE = {"queued": 0, "running": 1}


# ─── 判据（纯函数） ────────────────────────────────────────────────


def test_assess_suspended_is_protected():
    v = assess_pump(_status(state="suspended"), _QUEUE,
                    estop_active=False, bot_state={}, now=1000.0)
    assert v["verdict"] == "protected" and v["reason"] == "suspended_paused"


def test_assess_estop_protects_everything():
    v = assess_pump(_status(state="idle", resident=False), _QUEUE,
                    estop_active=True, bot_state={}, now=1000.0)
    assert v["verdict"] == "protected" and v["reason"] == "emergency_stop"


def test_assess_terminal_stops_not_stalled():
    for reason in ("goal_complete", "budget_exceeded"):
        v = assess_pump(_status(state="stopped", stop_reason=reason, resident=False),
                        _QUEUE, estop_active=False, bot_state={}, now=1000.0)
        assert v["verdict"] == "terminal", reason


def test_assess_loop_dead():
    v = assess_pump(_status(state="idle", resident=False), _QUEUE,
                    estop_active=False, bot_state={}, now=1000.0)
    assert v["verdict"] == "stalled" and v["reason"] == "loop_dead"


def test_assess_never_started():
    v = assess_pump(_status(state="idle", resident=False, started_at=None), _QUEUE,
                    estop_active=False, bot_state={}, now=1000.0)
    assert v["verdict"] == "stalled" and v["reason"] == "never_started"


def test_assess_stopped_with_pending_work():
    v = assess_pump(_status(state="stopped", stop_reason=None, resident=False),
                    _QUEUE, estop_active=False, bot_state={}, now=1000.0)
    assert v["verdict"] == "stalled"
    assert v["reason"] == "stopped_with_pending_work"


def test_assess_no_pending_work_is_ok_even_if_dead():
    v = assess_pump(
        _status(state="idle", resident=False, tracked_goals={"g1": "completed"}),
        {"queued": 0, "running": 0},
        estop_active=False, bot_state={}, now=1000.0)
    assert v["verdict"] == "ok"


def test_assess_no_progress_needs_stall_window():
    bot_state = {}
    v1 = assess_pump(_status(), _QUEUE, estop_active=False,
                     bot_state=bot_state, now=1000.0, stall_seconds=900.0)
    assert v1["verdict"] == "ok"  # 首次观测只记快照
    v2 = assess_pump(_status(), _QUEUE, estop_active=False,
                     bot_state=bot_state, now=1500.0, stall_seconds=900.0)
    assert v2["verdict"] == "ok"  # 未满 900 秒
    v3 = assess_pump(_status(), _QUEUE, estop_active=False,
                     bot_state=bot_state, now=1901.0, stall_seconds=900.0)
    assert v3["verdict"] == "stalled" and v3["reason"] == "no_progress"
    # 快照变化（有进度）→ 重新计时
    v4 = assess_pump(_status(monthly_tokens_used=99), _QUEUE, estop_active=False,
                     bot_state=bot_state, now=1902.0, stall_seconds=900.0)
    assert v4["verdict"] == "ok"


# ─── 巡检主轮（假泵 + 注入 restarter/notifier） ────────────────────


class FakePump:
    def __init__(self, bot_id, status, tried_reports=None):
        self.bot_id = bot_id
        self._status = status
        self.tried_reports = tried_reports or []

    def status(self):
        return dict(self._status)


def _run(coro):
    return asyncio.run(coro)


def _patrol(tmp_path, pumps, **kw):
    kw.setdefault("queue", DispatchQueue())
    kw.setdefault("estop_fn", lambda: False)
    kw.setdefault("probation_lookup", lambda bot_id: "promoted")
    kw.setdefault("state_path", tmp_path / "patrol_state.json")
    kw.setdefault("notifier", lambda *a, **k: {"status": "sent"})
    kw.setdefault("anomaly_notifier", lambda *a, **k: {"status": "sent"})
    return _run(run_patrol_once(pumps=pumps, **kw))


def test_patrol_restarts_dead_pump_and_notifies(tmp_path):
    restarted = []
    notices = []
    pump = FakePump("bot-1", _status(state="idle", resident=False))

    async def restarter(p):
        restarted.append(p.bot_id)

    report = _patrol(
        tmp_path, {"bot-1": pump}, restarter=restarter,
        notifier=lambda *a, **k: notices.append(a) or {"status": "sent"},
        now=10_000.0,
    )
    assert restarted == ["bot-1"]
    assert report["restarted"] == 1
    assert notices and notices[0][0].startswith("restart:bot-1:")
    state = bot_patrol.patrol_state(tmp_path / "patrol_state.json")
    assert state["bots"]["bot-1"]["restarts"] == [10_000.0]


def test_patrol_never_restarts_suspended_or_estop(tmp_path):
    restarted = []

    async def restarter(p):
        restarted.append(p.bot_id)

    suspended = FakePump("bot-s", _status(bot_id="bot-s", state="suspended"))
    report = _patrol(tmp_path, {"bot-s": suspended}, restarter=restarter, now=1000.0)
    assert restarted == [] and report["bots"][0]["verdict"] == "protected"

    dead = FakePump("bot-1", _status(state="idle", resident=False))
    report = _patrol(tmp_path, {"bot-1": dead}, restarter=restarter,
                     estop_fn=lambda: True, now=1000.0)
    assert restarted == [] and report["bots"][0]["reason"] == "emergency_stop"


def test_patrol_backoff_blocks_immediate_second_restart(tmp_path):
    restarted = []

    async def restarter(p):
        restarted.append(1)

    pump = FakePump("bot-1", _status(state="idle", resident=False))
    _patrol(tmp_path, {"bot-1": pump}, restarter=restarter, now=10_000.0)
    # 60 秒后又停摆：退避（60×2^1=120 秒）未到，不拉
    report = _patrol(tmp_path, {"bot-1": pump}, restarter=restarter, now=10_060.0)
    assert len(restarted) == 1
    assert report["bots"][0]["action"] == "backoff_wait"
    # 退避过后可再拉
    report = _patrol(tmp_path, {"bot-1": pump}, restarter=restarter, now=10_200.0)
    assert len(restarted) == 2
    assert report["bots"][0]["action"] == "restarted"


def test_patrol_window_cap_escalates_once(tmp_path):
    notices = []
    pump = FakePump("bot-1", _status(state="idle", resident=False))
    state_file = tmp_path / "patrol_state.json"
    state_file.write_text(json.dumps(
        {"bots": {"bot-1": {"restarts": [9000.0, 9500.0, 9900.0]}}}
    ), encoding="utf-8")

    async def restarter(p):  # pragma: no cover - 不应被调用
        raise AssertionError("capped bot must not be restarted")

    report = _patrol(
        tmp_path, {"bot-1": pump}, restarter=restarter,
        notifier=lambda *a, **k: notices.append(a) or {"status": "sent"},
        now=10_000.0,
    )
    assert report["bots"][0]["action"] == "escalated"
    assert len(notices) == 1 and notices[0][0].startswith("escalation:bot-1:")
    # 同窗口第二轮不再重复升级通报
    _patrol(tmp_path, {"bot-1": pump}, restarter=restarter,
            notifier=lambda *a, **k: notices.append(a) or {"status": "sent"},
            now=10_100.0)
    assert len(notices) == 1


def test_patrol_probation_bot_has_stricter_cap(tmp_path):
    pump = FakePump("bot-p", _status(bot_id="bot-p", state="idle", resident=False))
    state_file = tmp_path / "patrol_state.json"
    state_file.write_text(json.dumps(
        {"bots": {"bot-p": {"restarts": [9900.0]}}}
    ), encoding="utf-8")

    async def restarter(p):  # pragma: no cover
        raise AssertionError("probation bot at cap must not be restarted")

    report = _patrol(
        tmp_path, {"bot-p": pump}, restarter=restarter,
        probation_lookup=lambda bot_id: "probation", now=10_000.0,
    )
    assert report["bots"][0]["action"] == "escalated"


def test_patrol_forwards_stuck_reports_to_anomaly_source(tmp_path):
    anomalies = []
    tried = [{"route": "primary", "attempt": 1, "error": "boom"}]
    pump = FakePump(
        "bot-1",
        _status(tracked_goals={"g1": "completed"}),
        tried_reports=[{"bot_id": "bot-1", "item_id": "i9", "tried": tried}],
    )
    _patrol(tmp_path, {"bot-1": pump},
            anomaly_notifier=lambda *a, **k: anomalies.append(a) or {"status": "sent"},
            now=1000.0)
    assert len(anomalies) == 1
    bot_arg, event_id, _summary = anomalies[0]
    assert bot_arg == "bot-1" and event_id.startswith("stuck:bot-1:i9:")


def test_patrol_one_bad_pump_does_not_break_round(tmp_path):
    class ExplodingPump:
        bot_id = "bot-x"
        tried_reports = []

        def status(self):
            raise RuntimeError("status broken")

    good = FakePump("bot-1", _status(state="idle", resident=False))
    restarted = []

    async def restarter(p):
        restarted.append(p.bot_id)

    report = _patrol(tmp_path, {"bot-x": ExplodingPump(), "bot-1": good},
                     restarter=restarter, now=1000.0)
    by_id = {r["bot_id"]: r for r in report["bots"]}
    assert by_id["bot-x"]["verdict"] == "error"
    assert by_id["bot-1"]["action"] == "restarted"


def test_patrol_job_registered_and_seeded_on_local_scheduler(tmp_path):
    """巡检挂既有 LocalScheduler（不新造调度器）：注册 + 首启入队。"""
    from src.tasks.local_handlers import (
        BOT_PATROL_JOB,
        register_local_jobs,
        seed_local_jobs,
    )
    from src.tasks.local_scheduler import LocalScheduler

    scheduler = LocalScheduler(db_path=str(tmp_path / "sched.db"))
    jobs = register_local_jobs(scheduler)
    assert BOT_PATROL_JOB in jobs
    ids = seed_local_jobs(scheduler)
    assert len(ids) == 13  # 核心10(心跳/备份/清理/邮件/例程触发/巡检/记忆睡眠/成本异常/残留观察/dispatch watchdog) + 系统作业×3(recovery/audit/redteam)
    rows = scheduler.list_jobs() if hasattr(scheduler, "list_jobs") else None
    if rows is not None:
        assert any(r.get("job_name") == BOT_PATROL_JOB for r in rows)
        assert any(r.get("job_name") == "jarvis.retention.daily" for r in rows)


def test_patrol_restarts_real_pump_end_to_end(tmp_path):
    """真 ResidentPump：注册未启动、有活排队 → 巡检拉起 → 活干完收工。"""
    from src.ai.resident_pump import ResidentPump
    from src.gateway.task_ledger import TaskLedger

    async def main():
        ledger = TaskLedger(db_path=str(tmp_path / "ledger.db"))
        pump = ResidentPump(
            "bot-real", queue=DispatchQueue(), ledger=ledger,
            executor=lambda item, route: {"status": "completed"},
            budget_check=lambda name: {}, budget_record=lambda name, usage: None,
            poll_interval=0.02, approval_poll_interval=0.01,
        )
        pump.submit({"id": "i1", "goal_id": "g1", "title": "one"})
        report = await run_patrol_once(
            pumps={"bot-real": pump}, queue=pump.queue,
            estop_fn=lambda: False,
            probation_lookup=lambda bot_id: "promoted",
            state_path=tmp_path / "patrol_state.json",
            notifier=lambda *a, **k: {"status": "sent"},
            anomaly_notifier=lambda *a, **k: {"status": "sent"},
            now=5000.0,
        )
        assert report["bots"][0]["reason"] == "never_started"
        assert report["bots"][0]["action"] == "restarted"
        status = await pump.wait_stopped(timeout=5)
        assert status["state"] == "stopped"
        assert status["stop_reason"] == "goal_complete"
        assert ledger.get_task("g1")["status"] == "completed"

    _run(main())
# ─── R3 F-1 回归：默认 estop_fn 必须读到进程级急停 ────────────────
# 根因：EmergencyStop.active 是 @property，默认 estop_fn 曾写作 .active()
# 方法式调用，TypeError 被吞 → 进程级急停置位时巡检仍拉起 Bot（fail-open）。


def test_patrol_default_estop_fn_sees_process_level_estop(tmp_path):
    """进程级急停置位（GOV 未置位）→ 零拉起。

    双引擎口径（第十四批 A）：进程急停同时 latch sidecar、判定核心
    按设计不服务（先解除急停、再手动重启双引擎才恢复判定），巡检
    fail-closed 记 error 条目、绝不拉起、绝不伪造 protected 判定；
    GOV 急停（进程急停未置位）时核心可达，protected 判定由 TS
    核心给出（见 test_patrol_never_restarts_suspended_or_estop）。"""
    from src.automation.estop import get_emergency_stop
    from src.ai.governance_control import get_governance_control

    # 前置：治理总急停未置位——不得靠 GOV 分支掩盖进程级读数失效。
    assert get_governance_control().status()["emergency_stopped"] is False
    stop = get_emergency_stop()
    stop.reset()
    restarted = []

    async def restarter(p):
        restarted.append(p.bot_id)

    dead = FakePump("bot-1", _status(state="idle", resident=False))
    try:
        stop.trigger("r3-f1-regression")
        # 不注入 estop_fn：走产品默认读法（进程级 + GOV 两路）。
        report = _run(run_patrol_once(
            pumps={"bot-1": dead},
            queue=DispatchQueue(),
            restarter=restarter,
            probation_lookup=lambda bot_id: "promoted",
            state_path=tmp_path / "patrol_state.json",
            notifier=lambda *a, **k: {"status": "sent"},
            anomaly_notifier=lambda *a, **k: {"status": "sent"},
            now=1000.0,
        ))
    finally:
        stop.reset()
    assert restarted == []
    assert report["bots"][0]["verdict"] == "error"
    assert report["bots"][0]["action"] == "none"
    assert report["bots"][0]["error"] == "BotPatrolUnavailable"
    assert report["estop_active"] is True
    assert report["restarted"] == 0


def test_patrol_default_estop_fn_clear_when_nothing_triggered(tmp_path):
    """两路急停都未置位时默认 estop_fn 不得误报：停摆泵照常被拉起。

    上一测的进程急停 latch 了 sidecar：按既有恢复顺序先解除急停、
    再手动重启双引擎，判定才恢复（与预算/租约等核心同口径）。"""
    from src.automation.estop import get_emergency_stop
    from src.ai.governance_control import get_governance_control
    from src.dual_engine.computer import restart_default_sidecar

    assert get_governance_control().status()["emergency_stopped"] is False
    get_emergency_stop().reset()
    restart_default_sidecar()
    restarted = []

    async def restarter(p):
        restarted.append(p.bot_id)

    dead = FakePump("bot-1", _status(state="idle", resident=False))
    report = _run(run_patrol_once(
        pumps={"bot-1": dead},
        queue=DispatchQueue(),
        restarter=restarter,
        probation_lookup=lambda bot_id: "promoted",
        state_path=tmp_path / "patrol_state.json",
        notifier=lambda *a, **k: {"status": "sent"},
        anomaly_notifier=lambda *a, **k: {"status": "sent"},
        now=10_000.0,
    ))
    assert restarted == ["bot-1"]
    assert report["restarted"] == 1
