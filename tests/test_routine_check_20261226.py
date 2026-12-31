"""Routine body judgement (routine-check 20261226).

Registration: docs/ROUTINE-CHECK-20261226.md
"""
import pytest

from src.tasks.routines import RoutineError, RoutineStore


def _store(tmp_path):
    return RoutineStore(str(tmp_path / "routines.db"))


def _create(store, **over):
    base = dict(
        name="晨报", owner_account_id="owner-1", created_by="owner-1",
        trigger_type="webhook", schedule="", timezone_name="Asia/Shanghai",
        action_kind="chat_message", action_text="hi",
        plan_title="", plan_goal="", plan_steps=[])
    base.update(over)
    return store.create_routine(**base)


def test_create_rejects_unjudged_body_fields(tmp_path):
    store = _store(tmp_path)
    for over in (
        dict(name="  "), dict(name="a\nb"), dict(name=["x"]),
        dict(name="x" * 201), dict(owner_account_id=""),
        dict(owner_account_id=["o"]), dict(created_by=""),
        dict(action_kind="evil"), dict(action_text=""),
        dict(action_text=["hi"]), dict(auto_run="false"),
        dict(first_run_pending="false"), dict(plan_steps="abc"),
        dict(plan_steps=[123]), dict(webhook_secret=123),
        dict(space_id=["s"]), dict(agent_bot=["b"]),
        dict(source="a\nb"),
        dict(action_kind="create_plan", action_text="", plan_steps=[]),
    ):
        with pytest.raises(RoutineError):
            _create(store, **over)
    assert store.list_routines() == []


def test_create_canonicalises_and_keeps_legit(tmp_path):
    store = _store(tmp_path)
    routine = _create(store, name=" 晨报 ", auto_run=0, space_id=" sp-1 ")
    assert routine["name"] == "晨报"
    assert routine["auto_run"] is False
    assert routine["space_id"] == "sp-1"
    digest = _create(store, name="汇总", action_kind="daily_digest",
                     action_text="")
    assert digest["action_kind"] == "daily_digest"


def test_update_rejects_unjudged_fields(tmp_path):
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    for fields in (
        dict(name=""), dict(name="a\nb"), dict(action_kind="evil"),
        dict(window_start="99:99"), dict(cost_limit="junk"),
        dict(cost_period="junk"), dict(space_id=["s"]),
        dict(plan_steps_json="not json"), dict(plan_steps_json="[123]"),
        dict(e6_json="[1]"), dict(source=["x"]), dict(agent_bot="b" * 201),
    ):
        with pytest.raises(RoutineError):
            store.update_routine(rid, **fields)
    kept = store.get_routine(rid)
    assert kept["name"] == "晨报" and kept["action_kind"] == "chat_message"
    # details face: no str() coercion, no silent truncation, no bool() flag
    for kwargs in (dict(name=["x"]), dict(auto_run="false"),
                   dict(agent_bot="b" * 201), dict(space_id=["s"])):
        with pytest.raises(RoutineError):
            store.update_routine_details(rid, **kwargs)


def test_bad_ids_read_missing_not_crash(tmp_path):
    store = _store(tmp_path)
    _create(store)
    assert store.get_routine(["x"]) is None
    assert store.get_routine(None) is None
    assert store.find_routines_by_name(["n"], "owner-1") == []
    assert store.list_routines(owners="owner-1") == []
    assert store.list_routines(owners=[123]) == []
    assert store.list_routines(space_id=["s"]) == []
    with pytest.raises(RoutineError):
        store.delete_routine(None)


def test_record_run_and_pause_all_judged(tmp_path):
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    for over in (
        dict(status="bogus"), dict(tokens_used="junk"),
        dict(tokens_used=-1), dict(started_at=float("inf")),
        dict(artifacts="x"), dict(trigger=["x"]),
    ):
        base = dict(routine_id=rid, trigger="manual", reason="r",
                    status="success", started_at=100.0, ended_at=101.0)
        base.update(over)
        with pytest.raises(RoutineError):
            store.record_run(**base)
    ok = store.record_run(routine_id=rid, trigger="manual", reason="r",
                          status="success", started_at=100.0, ended_at=101.0)
    assert ok["duration_ms"] == 1000
    with pytest.raises(RoutineError):
        store.set_paused_all("false")
    assert store.get_paused_all() is False
