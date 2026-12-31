"""Routine residual shapes (routine-check-d 20261228).

Registration: docs/ROUTINE-CHECK-D-20261228.md
"""
import json
import sqlite3

import pytest

from src.common.routine_value import clean_artifacts
from src.tasks.routines import RoutineError, RoutineStore

SECRET = "sk-" + "a" * 40
FILLER = "ㅤ"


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


def test_filler_and_entity_identity_refused(tmp_path):
    store = _store(tmp_path)
    for over in (
        dict(name=FILLER),
        dict(name="晨" + FILLER + "报"),
        dict(plan_title=FILLER),
        dict(owner_account_id="alice&ampbob"),
        dict(owner_account_id="alice&copybob"),
        dict(created_by="caf&eacute;"),
        dict(space_id="alice&ampbob"),
        dict(source="alice&ampbob"),
        dict(plan_steps=[{"title": FILLER}]),
        dict(plan_steps=[{"jwt": "x"}]),
        dict(plan_steps=[{"&#97;pi_key": "x"}]),
        dict(plan_steps=[{"database_url": "x"}]),
    ):
        with pytest.raises(RoutineError):
            _create(store, **over)
    assert store.list_routines() == []
    made = _create(store, name="Fish & Chips", owner_account_id="AT&T")
    assert made["name"] == "Fish & Chips"
    # fullwidth name folds to the one name duplicate checks see
    _create(store, name="Report")
    assert store.find_routines_by_name("Ｒｅｐｏｒｔ", "owner-1")
    rid = made["routine_id"]
    assert store.claim_trigger_fire(rid, "msg" + FILLER + "1") is False
    assert store.claim_trigger_fire(rid, "msg-1") is True


def test_update_cross_field_consistency(tmp_path):
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    for fields in (
        dict(trigger_type="schedule"),
        dict(action_kind="create_plan"),
        dict(action_text=""),
        dict(name=FILLER),
    ):
        with pytest.raises(RoutineError):
            store.update_routine(rid, **fields)
    kept = store.get_routine(rid)
    assert kept["trigger_type"] == "webhook"
    assert kept["action_kind"] == "chat_message"
    assert kept["action_text"] == "hi"
    ok = store.update_routine(rid, action_text="hello", enabled=False)
    assert ok["action_text"] == "hello" and ok["enabled"] is False


def test_artifacts_garbage_prefix_and_stock_rows_clean(tmp_path):
    assert clean_artifacts([123] * 500 + ["real.txt"]) == ["real.txt"]
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    conn = sqlite3.connect(store._db_path)
    conn.execute(
        "UPDATE routines SET cost_period=?, name=? WHERE routine_id=?",
        (SECRET, FILLER, rid))
    conn.execute(
        "INSERT INTO routine_runs(run_id, routine_id, trigger, reason,"
        " status, result_text, error, artifacts_json, tokens_used,"
        " plan_id, started_at, ended_at, duration_ms)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("rrun-x", rid, SECRET, FILLER, "success", "", "", "[]", 0,
         SECRET, float("inf"), -5, 10 ** 18))
    conn.commit()
    conn.close()
    view = store.get_routine(rid)
    assert SECRET not in json.dumps(view) and view["name"] == ""
    assert view["cost_period"] in ("day", "week", "month")
    run = store.get_run("rrun-x")
    assert SECRET not in json.dumps(run)
    assert run["trigger"] == "" and run["plan_id"] == ""
    assert run["started_at"] is None and run["ended_at"] is None
    assert 0 <= run["duration_ms"] <= 10 ** 12
