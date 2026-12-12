"""S3-2 SIG line: agent_goal action, pump executor/gate binding,
email/calendar routine triggers with on-disk dedup."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone

import pytest

from src.ai.goal_task_graph import GoalDefinition, GoalTaskGraph
from src.tasks.routines import (
    RoutineError,
    RoutineRunner,
    RoutineStore,
    poll_calendar_triggers,
    poll_email_triggers,
    validate_trigger_config,
)


class StubProvider:
    def generate_with_retry(self, prompt, temperature=0.3):
        return json.dumps([{
            "id": "task_1", "description": "Do the thing",
            "type": "general", "depends_on": [], "priority": 5,
        }])


def _stub_graph_factory(monkeypatch):
    real = GoalTaskGraph

    def factory(goal=None, **kw):
        return real(provider=StubProvider(), goal=goal, enable_observability=False)

    monkeypatch.setattr("src.ai.goal_task_graph.GoalTaskGraph", factory)


@pytest.fixture()
def store(tmp_path):
    s = RoutineStore(db_path=str(tmp_path / "routines.db"))
    yield s
    s.close()


def _mk_agent_goal(store, name="目标例程"):
    return store.create_routine(
        name=name, owner_account_id="boss", created_by="boss",
        trigger_type="schedule", schedule="0 9 * * *", timezone_name="UTC",
        action_kind="agent_goal", action_text="汇总本周询盘并给出跟进清单",
        plan_title="", plan_goal="", plan_steps=[], agent_bot="bot-1",
    )


# ── agent_goal ───────────────────────────────────────────────

def test_agent_goal_executes_via_orchestrator(store, monkeypatch):
    _stub_graph_factory(monkeypatch)
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append((bot_id, brief))
        return "done"

    routine = _mk_agent_goal(store)
    assert routine["agent_bot"] == "bot-1"
    record = RoutineRunner(store, agent_goal_runner=runner).run_once(
        routine, trigger="manual")
    assert record["status"] == "success", record
    assert calls, "orchestrator runner was never invoked"
    assert "goal:" in (record["artifacts"][0] if record["artifacts"] else "")


def test_agent_goal_empty_goal_rejected_at_creation(store):
    from src.tasks.agent_goal import AgentGoalError, execute_agent_goal

    with pytest.raises(AgentGoalError):
        execute_agent_goal("   ")


def test_agent_goal_failure_counts_and_autopauses(store, monkeypatch):
    _stub_graph_factory(monkeypatch)
    monkeypatch.setattr("src.tasks.routines.notify_chat", lambda text: True)

    def bad_runner(bot_id, brief, *, idempotency_key):
        raise RuntimeError("member exploded")

    routine = _mk_agent_goal(store)
    runner = RoutineRunner(store, agent_goal_runner=bad_runner)
    for _ in range(3):
        fresh = store.get_routine(routine["routine_id"])
        record = runner.run_once(fresh, trigger="manual")
        assert record["status"] == "failed"
    after = store.get_routine(routine["routine_id"])
    assert after["consecutive_failures"] == 3
    assert after["enabled"] is False and after["auto_paused"] is True


# ── pump binding: gate consulted + executor completes an item ──

def test_pump_gate_blocks_probation_and_executor_runs_promoted(tmp_path, monkeypatch):
    _stub_graph_factory(monkeypatch)
    from src.ai import pump_binding
    from src.ai.probation import new_probation_record
    from src.ai.resident_pump import ResidentPump
    from src.gateway.a2a import DispatchQueue
    from src.gateway.task_ledger import TaskLedger

    consulted = []
    real_check = pump_binding.__dict__.get("check_dispatch")  # may not exist; gate imports lazily

    from src.ai import probation as probation_mod

    orig_check = probation_mod.check_dispatch

    def spy_check(record, bot_key, approval_id=None):
        consulted.append(bot_key)
        return orig_check(record, bot_key, approval_id=approval_id)

    class FakeEmployee:
        def __init__(self, name, record):
            self.name = name
            self.probation = record

    probation_emp = FakeEmployee("prob-bot", new_probation_record())
    promoted_emp = FakeEmployee("ok-bot", None)  # no record = promoted (legacy)

    def loader(key):
        return {"prob-bot": probation_emp, "ok-bot": promoted_emp}.get(key)

    gate = pump_binding.build_probation_gate(
        employee_loader=loader, employee_saver=lambda e: None,
        check_dispatch_fn=spy_check)
    # probation: blocked, approval submitted, executor must not run
    verdict = gate({"bot_id": "prob-bot", "title": "x"})
    assert verdict["allow"] is False and verdict["approval_id"]
    # second consult reuses the pending slip (no duplicate approvals)
    verdict2 = gate({"bot_id": "prob-bot", "title": "x"})
    assert verdict2["allow"] is False
    assert verdict2["approval_id"] == verdict["approval_id"]
    assert consulted == ["prob-bot"]  # second call short-circuited by cache
    # promoted: allowed
    assert gate({"bot_id": "ok-bot", "title": "x"})["allow"] is True

    async def main():
        ledger = TaskLedger(db_path=str(tmp_path / "ledger.db"))
        executed = []

        def runner(bot_id, brief, *, idempotency_key):
            executed.append(bot_id)
            return "pump done"

        pump = ResidentPump(
            "bot-test", queue=DispatchQueue(), ledger=ledger,
            executor=pump_binding.build_orchestrator_executor(runner=runner),
            gate=gate,
            budget_check=lambda name: {}, budget_record=lambda n, u: None,
            # Isolate from real host pressure: the default steward reads
            # live CPU/mem and pauses claiming while strained, which
            # made this test fail under shard load (E24 shard-05).
            steward_fn=lambda: {"level": "normal"},
            poll_interval=0.02, approval_poll_interval=0.01)
        # probation item first: gate defers it, executor never runs it
        pump.submit({"id": "i-prob", "goal_id": "g-prob", "title": "prob goal",
                     "description": "prob goal", "bot_id": "prob-bot"})
        await pump.start()
        await asyncio.sleep(0.3)
        assert executed == [], "probation item must not execute without approval"
        await pump.stop()
        # promoted item: executor runs it to completion end-to-end
        pump2 = ResidentPump(
            "bot-test", queue=DispatchQueue(), ledger=ledger,
            executor=pump_binding.build_orchestrator_executor(runner=runner),
            gate=gate,
            budget_check=lambda name: {}, budget_record=lambda n, u: None,
            # Isolate from real host pressure: the default steward reads
            # live CPU/mem and pauses claiming while strained, which
            # made this test fail under shard load (E24 shard-05).
            steward_fn=lambda: {"level": "normal"},
            poll_interval=0.02, approval_poll_interval=0.01)
        pump2.submit({"id": "i-ok", "goal_id": "g-ok", "title": "ok goal",
                      "description": "ok goal", "bot_id": "ok-bot"})
        await pump2.start()
        status = await pump2.wait_stopped(timeout=5)
        assert status["stop_reason"] == "goal_complete", status
        assert status["executor_bound"] is True and status["gate_bound"] is True
        assert executed, "executor did not run the promoted item"
        assert ledger.get_task("g-ok")["status"] == "completed"

    asyncio.run(main())


def test_bind_gateway_pump_sets_executor_and_gate():
    from src.ai.pump_binding import bind_gateway_pump
    from src.ai.resident_pump import ResidentPump
    from src.gateway.a2a import DispatchQueue

    pump = ResidentPump("gateway-resident", queue=DispatchQueue())
    assert pump.executor is None and pump.gate is None
    bind_gateway_pump(pump)
    assert pump.executor is not None and pump.gate is not None
    assert pump.status()["executor_bound"] is True
    assert pump.status()["gate_bound"] is True


# ── trigger config validation ────────────────────────────────

def test_trigger_config_validation():
    with pytest.raises(RoutineError):
        validate_trigger_config("email", {})
    cfg = validate_trigger_config("email", {"sender_contains": "a@b.c"})
    assert cfg["sender_contains"] == "a@b.c"
    with pytest.raises(RoutineError):
        validate_trigger_config("calendar", {"mode": "whenever"})
    with pytest.raises(RoutineError):
        validate_trigger_config("calendar", {"mode": "before_start", "minutes_before": -1})
    assert validate_trigger_config(
        "calendar", {"mode": "before_start", "minutes_before": 30})["minutes_before"] == 30


# ── email trigger ────────────────────────────────────────────

def _mk_email_routine(store):
    return store.create_routine(
        name="询盘邮件", owner_account_id="boss", created_by="boss",
        trigger_type="email", schedule="", timezone_name="UTC",
        action_kind="chat_message", action_text="有新询盘邮件",
        plan_title="", plan_goal="", plan_steps=[],
        trigger_config={"sender_contains": "buyer@", "subject_contains": "询盘"},
    )


def test_email_trigger_fires_once_and_survives_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_EMAIL_RULES_ENABLED", "1")
    monkeypatch.setattr("src.tasks.routines.notify_chat", lambda text: True)
    db = str(tmp_path / "routines.db")
    store = RoutineStore(db_path=db)
    routine = _mk_email_routine(store)
    msgs = [{"id": "m1", "from": "buyer@x.com", "subject": "询盘：报价",
             "snippet": "", "date": ""},
            {"id": "m2", "from": "spam@x.com", "subject": "广告", "snippet": ""}]
    out = poll_email_triggers(store, RoutineRunner(store), messages=msgs)
    assert out["ran"] is True and len(out["fired"]) == 1
    runs = store.list_runs(routine["routine_id"])
    assert len(runs) == 1 and runs[0]["trigger"] == "email"
    # second poll: same message must not refire
    out2 = poll_email_triggers(store, RoutineRunner(store), messages=msgs)
    assert out2["fired"] == []
    store.close()
    # restart: new store on same db, still no refire
    store2 = RoutineStore(db_path=db)
    out3 = poll_email_triggers(store2, RoutineRunner(store2), messages=msgs)
    assert out3["fired"] == []
    store2.close()


def test_email_trigger_disabled_switch_reports_honestly(store, monkeypatch):
    monkeypatch.delenv("JARVIS_EMAIL_RULES_ENABLED", raising=False)
    out = poll_email_triggers(store, RoutineRunner(store), messages=[])
    assert out["ran"] is False and out["reason"] == "disabled"
    assert out["status"]["listening"] is False


# ── calendar trigger ─────────────────────────────────────────

def test_calendar_trigger_before_start_and_on_create_dedup(tmp_path, monkeypatch):
    monkeypatch.setattr("src.tasks.routines.notify_chat", lambda text: True)
    from src.calendar_ledger.calendar_store import CalendarStore

    cal = CalendarStore(path=tmp_path / "cal.db")
    now = datetime.now(timezone.utc)
    cal.create("客户会议", start=now + timedelta(minutes=10), account_id="")
    store = RoutineStore(db_path=str(tmp_path / "routines.db"))
    r1 = store.create_routine(
        name="会前提醒", owner_account_id="boss", created_by="boss",
        trigger_type="calendar", schedule="", timezone_name="UTC",
        action_kind="chat_message", action_text="会议要开始了",
        plan_title="", plan_goal="", plan_steps=[],
        trigger_config={"mode": "before_start", "minutes_before": 15})
    r2 = store.create_routine(
        name="新日程", owner_account_id="boss", created_by="boss",
        trigger_type="calendar", schedule="", timezone_name="UTC",
        action_kind="chat_message", action_text="有新日程",
        plan_title="", plan_goal="", plan_steps=[],
        trigger_config={"mode": "on_create"})
    out = poll_calendar_triggers(store, RoutineRunner(store),
                                 calendar_store=cal, now=now)
    assert len(out["fired"]) == 2, out
    out2 = poll_calendar_triggers(store, RoutineRunner(store),
                                  calendar_store=cal, now=now)
    assert out2["fired"] == []
    assert len(store.list_runs(r1["routine_id"])) == 1
    assert len(store.list_runs(r2["routine_id"])) == 1
    store.close()


# ── gateway creation interface ───────────────────────────────

def test_gateway_create_agent_goal_and_trigger_validation(tmp_path, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    import src.gateway.routines as gw
    from src.gateway.ai_management import GoalViewer

    store = RoutineStore(db_path=str(tmp_path / "routines.db"))
    monkeypatch.setattr(gw, "get_routine_store", lambda: store)
    viewer = GoalViewer(principal="boss", subtree=("boss",), is_root=True)
    app = FastAPI()
    app.include_router(gw.build_router(viewer_dependency=lambda: viewer))
    client = TestClient(app, raise_server_exceptions=False)

    # agent_goal with empty goal -> 422
    resp = client.post("/v1/routines", json={
        "name": "空目标", "trigger_type": "schedule", "schedule": "0 9 * * *",
        "action_kind": "agent_goal", "action_text": "  "})
    assert resp.status_code == 422, resp.text
    # agent_goal ok, with bot
    resp = client.post("/v1/routines", json={
        "name": "干活", "trigger_type": "schedule", "schedule": "0 9 * * *",
        "action_kind": "agent_goal", "action_text": "汇总询盘", "agent_bot": "bot-9"})
    assert resp.status_code == 201, resp.text
    assert resp.json()["routine"]["agent_bot"] == "bot-9"
    # email trigger without conditions -> 422; with conditions -> 201
    resp = client.post("/v1/routines", json={
        "name": "邮件", "trigger_type": "email",
        "action_kind": "chat_message", "action_text": "hi", "trigger_config": {}})
    assert resp.status_code == 422, resp.text
    resp = client.post("/v1/routines", json={
        "name": "邮件", "trigger_type": "email",
        "action_kind": "chat_message", "action_text": "hi",
        "trigger_config": {"subject_contains": "询盘"}})
    assert resp.status_code == 201, resp.text
    # calendar trigger bad minutes -> 422
    resp = client.post("/v1/routines", json={
        "name": "日历", "trigger_type": "calendar",
        "action_kind": "chat_message", "action_text": "hi",
        "trigger_config": {"mode": "before_start", "minutes_before": -5}})
    assert resp.status_code == 422, resp.text
    # trigger status surface is honest about email not connected
    resp = client.get("/v1/routines/trigger-status")
    assert resp.status_code == 200, resp.text
    assert resp.json()["email"]["trigger"] == "email"
    store.close()
