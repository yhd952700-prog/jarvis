"""队列生产者 Space 接线：routines/reminders 产出的 job 带 space_id。

口径：显式归属（网关验 membership 后存行）或 agent_bot 绑定推导；
无上下文/歧义留全局；系统种子作业仍全局；跨 Space 查询/取消被拒。
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import pytest

from src.company_space import (
    CompanySpaceStore, _reset_company_space_store,
)
from src.tasks.local_scheduler import LocalScheduler
from src.tasks.reminders import ReminderService, ReminderStore
from src.tasks.routines import (
    RoutineStore, enqueue_routine_fire, routine_queue_space_id,
)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    store = CompanySpaceStore(db)
    comp_a = store.create_company("甲公司", "alice")
    comp_b = store.create_company("乙公司", "bob")
    store.bind_bot("bot-a", comp_a["company_id"])
    sched = LocalScheduler(str(tmp_path / "sched.db"),
                           audit_sink=lambda *a: None)
    yield {"store": store, "a": comp_a, "b": comp_b, "sched": sched,
           "tmp": tmp_path}
    sched.close()
    _reset_company_space_store()


def _routine(store, **kw):
    base = dict(name="r", owner_account_id="alice", created_by="alice",
                trigger_type="schedule", schedule="0 9 * * *",
                timezone_name="Asia/Shanghai", action_kind="chat_message",
                action_text="hi", plan_title="", plan_goal="", plan_steps=[],
                webhook_secret="")
    base.update(kw)
    return store.create_routine(**base)


# -- routines ------------------------------------------------------------

def test_routine_agent_bot_binding_produces_space_job(env):
    rs = RoutineStore(str(env["tmp"] / "routines.db"))
    routine = _routine(rs, agent_bot="bot-a")
    jid = enqueue_routine_fire(env["sched"], routine)
    space_a = env["a"]["space_id"]
    job = env["sched"].get_job(jid, space_id=space_a)
    assert job is not None and job["space_id"] == space_a
    # 跨 Space 不可见、不可取消；同 Space 可取消
    assert env["sched"].get_job(jid, space_id=env["b"]["space_id"]) is None
    assert env["sched"].cancel_job(jid, space_id=env["b"]["space_id"]) is None
    assert env["sched"].cancel_job(jid, space_id=space_a)["status"] == "cancelled"


def test_routine_explicit_space_and_global_fallback(env):
    rs = RoutineStore(str(env["tmp"] / "routines.db"))
    explicit = _routine(rs, name="exp", space_id=env["a"]["space_id"])
    assert explicit["space_id"] == env["a"]["space_id"]
    jid = enqueue_routine_fire(env["sched"], explicit)
    assert env["sched"].get_job(jid)["space_id"] == env["a"]["space_id"]

    plain = _routine(rs, name="plain")  # 无 agent、无显式 -> 全局
    assert routine_queue_space_id(plain) is None
    jid2 = enqueue_routine_fire(env["sched"], plain)
    assert env["sched"].get_job(jid2)["space_id"] is None
    assert env["sched"].get_job(jid2, space_id=None) is not None
    assert env["sched"].get_job(jid2, space_id=env["a"]["space_id"]) is None

    # jarvis 本体不钉单一 Space
    assert routine_queue_space_id({"agent_bot": "jarvis"}) is None
    # 未绑 bot + 无显式 -> 全局（不猜）
    assert routine_queue_space_id({"agent_bot": "ghost"}) is None


# -- reminders -----------------------------------------------------------

def _service(env):
    store = ReminderStore(str(env["tmp"] / "reminders.db"))
    return ReminderService(env["sched"], store=store)


def test_reminder_explicit_space_job_and_digest(env):
    svc = _service(env)
    space_a = env["a"]["space_id"]
    future = (datetime.now(timezone.utc) + timedelta(days=1)).strftime(
        "%Y-%m-%dT%H:%M")
    created = svc.create_explicit(
        "alice", title="开会", run_at_local=future, space_id=space_a,
        tz=timezone.utc)
    assert created["space_id"] == space_a
    jobs = env["sched"].list_jobs(space_id=space_a)
    assert len(jobs) == 1 and jobs[0]["job_name"] == "jarvis.reminder.fire"
    assert env["sched"].list_jobs(space_id=env["b"]["space_id"]) == []
    assert env["sched"].list_jobs(space_id=None) == []

    # digest 同归属、分键与全局并存
    svc._enqueue_digest("alice", space_id=space_a)
    svc._enqueue_digest("alice")
    assert len(env["sched"].list_jobs(space_id=space_a)) == 2
    assert len(env["sched"].list_jobs(space_id=None)) == 1


def test_reminder_without_space_stays_global(env):
    svc = _service(env)
    future = (datetime.now(timezone.utc) + timedelta(days=1)).strftime(
        "%Y-%m-%dT%H:%M")
    created = svc.create_explicit(
        "alice", title="个人", run_at_local=future, tz=timezone.utc)
    assert created["space_id"] is None
    assert len(env["sched"].list_jobs(space_id=None)) == 1
    assert env["sched"].list_jobs(space_id=env["a"]["space_id"]) == []


# -- 系统作业仍全局 --------------------------------------------------------

def test_system_seed_jobs_stay_global(env):
    from src.tasks.local_handlers import seed_local_jobs

    ids = seed_local_jobs(env["sched"])
    assert ids
    for jid in ids:
        assert env["sched"].get_job(jid)["space_id"] is None
    assert env["sched"].list_jobs(space_id=env["a"]["space_id"]) == []


# -- 网关校验 --------------------------------------------------------------

def test_gateway_validated_space_id_membership(env):
    from fastapi import HTTPException

    from src.gateway.reminders import _validated_space_id as v_rem
    from src.gateway.routines import _validated_space_id as v_rou

    space_a = env["a"]["space_id"]
    assert v_rem(space_a, "alice") == space_a
    assert v_rou(None, "alice") is None
    assert v_rem("  ", "alice") is None
    with pytest.raises(HTTPException) as exc:  # 非成员跨 Space
        v_rem(space_a, "bob")
    assert exc.value.status_code == 404
    with pytest.raises(HTTPException):  # 不存在同形
        v_rou("sp-nope", "alice")
