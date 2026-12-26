"""cron-check 2026-12-26: 定时判定面守卫。

登记：docs/CRON-CHECK-20261226.md
croniter 仍是 cron 表达式唯一权威；本批只补形状/界/存量坏行判定，
不建第二套 cron 计算。
"""
import os
import tempfile
import time

import pytest

from src.tasks.routines import (
    CronSchedule,
    RoutineError,
    RoutineRunner,
    RoutineStore,
    fire_scheduled_routine,
    next_routine_fire,
    resolve_timezone,
)


def _store():
    return RoutineStore(os.path.join(tempfile.mkdtemp(), "r.db"))


def _mk(store, name="a", schedule="0 8 * * *", **kw):
    return store.create_routine(
        name=name, owner_account_id="o", created_by="o",
        trigger_type=kw.pop("trigger_type", "schedule"),
        schedule=schedule, timezone_name=kw.pop("timezone_name", "UTC"),
        action_kind="chat_message", action_text="hi",
        plan_title="", plan_goal="", plan_steps=[], **kw)


def test_cron_expr_bounded_and_errors_bounded():
    huge = "0 8 * * " + "1," * 2000 + "1"
    with pytest.raises(RoutineError):
        CronSchedule(huge)
    store = _store()
    with pytest.raises(RoutineError):
        _mk(store, schedule=huge)
    routine = _mk(store)
    with pytest.raises(RoutineError):
        store.update_routine_details(routine["routine_id"], schedule=huge)
    # 合法式仍归 croniter 判定（闰日/周名/回绕范围不回退）
    assert CronSchedule("0 0 29 2 *").expr == "0 0 29 2 *"
    assert CronSchedule("0 8 * * fri-sun").expr == "0 8 * * fri-sun"
    with pytest.raises(RoutineError):
        CronSchedule("0 8 * * " + "9" * 500)


def test_timezone_normalized_bounded():
    assert str(resolve_timezone(" Asia/Shanghai ")) == "Asia/Shanghai"
    for bad in ("", "Nope", "x" * 200, None, 123, "Asia/\nShanghai"):
        with pytest.raises(RoutineError):
            resolve_timezone(bad)


def test_update_routine_timing_fields_judged():
    store = _store()
    routine = _mk(store)
    rid = routine["routine_id"]
    for fields in (
        {"enabled": "false"}, {"auto_run": "false"},
        {"next_run_at": "garbage"}, {"next_run_at": float("inf")},
        {"next_run_at": True}, {"last_run_at": "garbage"},
        {"schedule": "garbage"}, {"timezone": "Nope"},
        {"trigger_type": "garbage"}, {"consecutive_failures": -1},
        {"consecutive_failures": "x"},
    ):
        with pytest.raises(RoutineError):
            store.update_routine(rid, **fields)
    # 合法内部写面不变（启用/推进/失败计数）
    updated = store.update_routine(
        rid, enabled=0, auto_paused=1, consecutive_failures=2,
        next_run_at=time.time() + 60)
    assert updated["enabled"] is False
    assert updated["auto_paused"] is True
    assert updated["consecutive_failures"] == 2


def test_stored_bad_rows_do_not_crash_tick_or_read_as_on():
    store = _store()
    good = _mk(store, name="good")
    bad = _mk(store, name="bad")
    # 绕过写面直写存量坏行（旧版/外部改库形状）
    with store._lock:
        store._conn.execute(
            "UPDATE routines SET next_run_at='garbage', enabled='false',"
            " auto_run='false' WHERE routine_id=?", (bad["routine_id"],))
        store._conn.execute(
            "UPDATE routines SET next_run_at=? WHERE routine_id=?",
            (time.time() + 3600, good["routine_id"]))
        store._conn.commit()
    read = store.get_routine(bad["routine_id"])
    assert read["enabled"] is False
    assert read["auto_run"] is False
    # 一条坏行不崩整轮 tick
    assert RoutineRunner(store).run_due(now=time.time()) == []


def test_fire_and_next_garbage_moment_fail_closed():
    store = _store()
    routine = _mk(store)
    for occ in ("x", None, True, float("nan"), float("inf")):
        result = fire_scheduled_routine(store, routine["routine_id"], occ)
        assert result["status"] in ("stale", "bad_occurrence")
    for after in ("x", True, float("nan"), float("inf"), 1e18):
        assert next_routine_fire(
            {"schedule": "0 8 * * *", "timezone": "UTC"},
            after=after) is None
    assert next_routine_fire(
        {"schedule": "0 8 * * *", "timezone": "UTC"},
        after=1767225600) == 1767254400.0


def test_scheduler_enqueue_shape_judged():
    from src.tasks.local_scheduler import LocalScheduler

    sched = LocalScheduler(os.path.join(tempfile.mkdtemp(), "j.db"))
    sched.register("job", lambda payload: None)
    for call in (
        lambda: sched.enqueue("job", run_at=123),
        lambda: sched.enqueue("job", run_at=["x"]),
        lambda: sched.enqueue(""),
        lambda: sched.enqueue(None),
        lambda: sched.enqueue(123),
        lambda: sched.enqueue("job", concurrency_key=123),
        lambda: sched.enqueue("job", payload="x"),
        lambda: sched.enqueue("job", timeout_seconds=True),
        lambda: sched.enqueue("job", reentrant="false"),
        lambda: sched.enqueue("job", job_key=123),
    ):
        with pytest.raises(ValueError):
            call()
    assert sched.enqueue("job", delay_seconds=60) > 0
