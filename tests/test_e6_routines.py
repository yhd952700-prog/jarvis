"""E6 501-510 routines: skip/condition/chain/notify/quiet/share backend."""
import json, time
from datetime import datetime, timezone
import pytest
from src.tasks.routines import RoutineStore, RoutineRunner, validate_e6, condition_allows, RoutineError

def mk(store, name, e6=None):
    r = store.create_routine(name=name, owner_account_id="o1", created_by="o1",
        trigger_type="schedule", schedule="0 9 * * *", timezone_name="UTC",
        action_kind="chat_message", action_text="hi", plan_title="", plan_goal="",
        plan_steps=[], window_start="00:00", window_end="00:00")
    if e6:
        r = store.update_routine(r["routine_id"], e6_json=json.dumps(e6))
    return r

@pytest.fixture()
def store(tmp_path):
    s = RoutineStore(str(tmp_path/"r.db")); yield s; s.close()

def test_validate_e6():
    assert validate_e6({"condition":"weekday","notify":True})["condition"]=="weekday"
    with pytest.raises(RoutineError):
        validate_e6({"condition":"sometimes"})

def test_condition_weekday_weekend(store):
    r = mk(store,"a",{"condition":"weekday"})
    sat = datetime(2026,11,21,9,0,tzinfo=timezone.utc).timestamp()
    mon = datetime(2026,11,23,9,0,tzinfo=timezone.utc).timestamp()
    assert condition_allows(r, sat) is False
    assert condition_allows(r, mon) is True

def test_skip_next_once(store):
    r = mk(store,"a",{"skip_next":True})
    runner = RoutineRunner(store)
    rec = runner._fire_one(store.get_routine(r["routine_id"]), time.time())
    assert rec["status"]=="skipped"
    assert store.get_routine(r["routine_id"])["e6"]["skip_next"] is False

def test_chain_runs_target(store):
    b = mk(store,"b")
    a = mk(store,"a",{"chain_to":b["routine_id"]})
    RoutineRunner(store).run_once(store.get_routine(a["routine_id"]), trigger="manual")
    runs_b = store.list_runs(b["routine_id"])
    assert runs_b and runs_b[0]["status"]=="success"

def test_chain_self_and_loop_guard(store):
    a = mk(store,"a")
    a = store.update_routine(a["routine_id"], e6_json=json.dumps({"chain_to":a["routine_id"]}))
    RoutineRunner(store).run_once(store.get_routine(a["routine_id"]), trigger="manual")
    assert len(store.list_runs(a["routine_id"]))==1
