"""Routine residual shapes (routine-check-c 20261228).

Registration: docs/ROUTINE-CHECK-C-20261228.md
"""
import json
import sqlite3

import pytest

from src.tasks.routines import (
    RoutineError, RoutineStore, validate_cost_limit, validate_e6,
    validate_plan_steps, validate_trigger_config, validate_window,
)

SECRET = "sk-" + "a" * 40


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


class _EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("chat_message")


def test_identity_second_spellings_and_secret_text_refused(tmp_path):
    store = _store(tmp_path)
    for over in (
        dict(owner_account_id="%6fwner-1"),
        dict(owner_account_id="&#111;wner-1"),
        dict(owner_account_id="(owner-1)"),
        dict(owner_account_id=".owner-1"),
        dict(owner_account_id="owner-1:ads.txt"),
        dict(owner_account_id="conin$"),
        dict(owner_account_id="role:admin"),
        dict(owner_account_id="null"),
        dict(owner_account_id="alice;bob"),
        dict(created_by="agent:alice"),
        dict(agent_bot=SECRET),
        dict(space_id="%73p-1"),
        dict(space_id="(sp-1)"),
        dict(space_id="conin$"),
        dict(name=SECRET),
        dict(action_text="send " + SECRET),
        dict(action_text="send s,k-" + "a" * 40),
        dict(plan_title=SECRET),
        dict(source=SECRET),
    ):
        with pytest.raises(RoutineError):
            _create(store, **over)
    assert store.list_routines() == []
    # canonical principal spelling folds to the one owner; legit kept
    made = _create(store, owner_account_id="human:owner-1",
                   created_by="email_rule:abc", space_id="sp-1",
                   agent_bot="小助手")
    assert made["owner_account_id"] == "owner-1"
    assert made["space_id"] == "sp-1"
    assert [r["routine_id"] for r in store.list_routines(
        owners=["human:owner-1"])] == [made["routine_id"]]
    assert store.find_routines_by_name("晨报", "human:owner-1")


def test_exact_enums_json_columns_and_update_keys(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(RoutineError):
        _create(store, action_kind=_EvilStr("evil"), plan_title="t",
                plan_steps=[{"title": "t"}])
    with pytest.raises(RoutineError):
        _create(store, trigger_type=_EvilStr("evil"))
    rid = _create(store)["routine_id"]
    for fields in (
        dict(consecutive_failures=10 ** 30),
        dict(consecutive_failures=-1),
        dict(plan_steps_json='[{"title":"a","title":"b"}]'),
        dict(plan_steps_json='[{"x":NaN}]'),
        dict(plan_steps_json=json.dumps([{"api_key": SECRET}])),
        dict(plan_steps_json=json.dumps([{"title": SECRET}])),
        dict(e6_json='{"a":1,"a":2}'),
        dict(e6_json='{"a":NaN}'),
        dict(e6_json=json.dumps({"api_key": SECRET})),
        dict(e6_json=json.dumps({"ｎｏｔｉｆｙ": True})),
        dict(**{"Ｎａｍｅ": "hacked"}),
        dict(owner_account_id="mallory"),
        dict(name=SECRET),
    ):
        with pytest.raises(RoutineError):
            store.update_routine(rid, **fields)
    kept = store.get_routine(rid)
    assert kept["name"] == "晨报" and kept["owner_account_id"] == "owner-1"
    ok = store.update_routine(
        rid, e6_json=json.dumps({"notify": True, "chain_to": rid}))
    assert ok["e6"] == {"notify": True, "chain_to": rid}


def test_claim_dedupe_shadow_spellings_one_fire(tmp_path):
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    assert store.claim_trigger_fire(rid, "email:msg-1") is True
    assert store.claim_trigger_fire(rid, "email:msg-1") is False
    assert store.claim_trigger_fire(rid, "email:%6dsg-1") is False
    assert store.claim_trigger_fire(rid, "email:ｍｓｇ-1") is False
    assert store.claim_trigger_fire(rid, "(email:msg-1)") is False
    assert store.claim_trigger_fire(rid, SECRET) is False
    assert store.claim_missed_digest("missed:abc123") is True
    assert store.claim_missed_digest("missed:%61bc123") is False
    store.release_missed_digest("missed:%61bc123")
    assert store.claim_missed_digest("missed:abc123") is True


def test_record_run_consistency_and_secret_scrub(tmp_path):
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    base = dict(routine_id=rid, trigger="manual", reason="r",
                status="success", started_at=100.0, ended_at=101.0)
    for over in (
        dict(status=_EvilStr("evil")),
        dict(started_at=200.0, ended_at=100.0),
        dict(artifacts=[SECRET]),
        dict(trigger=SECRET),
        dict(plan_id="(plan-1)"),
    ):
        with pytest.raises(RoutineError):
            store.record_run(**{**base, **over})
    ok = store.record_run(**{**base, "result_text": SECRET,
                             "error": "x " + SECRET, "reason": SECRET})
    assert SECRET not in json.dumps(ok)
    assert ok["duration_ms"] == 1000


def test_stock_bad_rows_read_clean_and_failures_not_hidden(tmp_path):
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    conn = sqlite3.connect(str(tmp_path / "routines.db"))
    conn.execute(
        "INSERT INTO routines(routine_id,name,owner_account_id,created_by,"
        "trigger_type,schedule,timezone,action_kind,action_text,"
        "plan_steps_json,trigger_config_json,e6_json,enabled,"
        "consecutive_failures,cost_limit,created_at,updated_at) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("bad1", SECRET, SECRET, "owner-1", "webhook", "",
         "Asia/Shanghai", "chat_message", SECRET, '{"x":1}', '[1]',
         '"str"', 1, 10 ** 18, float("inf"), 1, 1))
    # other-owner failures must not eat the limit hiding owner's
    for i in range(5):
        conn.execute(
            "INSERT INTO routine_runs(run_id,routine_id,trigger,reason,"
            "status,artifacts_json,started_at,ended_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (f"other{i}", "bad1", "manual", "", "failed",
             json.dumps([SECRET]), 500 + i, 501 + i))
    conn.commit()
    conn.close()
    bad = store.get_routine("bad1")
    assert SECRET not in json.dumps(bad)
    assert bad["plan_steps"] == [] and bad["trigger_config"] == {}
    assert bad["e6"] == {} and bad["consecutive_failures"] <= 10 ** 12
    assert bad["cost_limit"] is None
    store.record_run(routine_id=rid, trigger="manual", reason="r",
                     status="failed", started_at=100.0, ended_at=101.0)
    failures = store.recent_failures(owners=["owner-1"], since=0, limit=1)
    assert [f["routine_id"] for f in failures] == [rid]
    assert SECRET not in json.dumps(
        store.recent_failures(owners=["owner-1", SECRET], since=0, limit=10))


def test_adapter_shadow_numbers_and_coercions_refused():
    for bad in ("８:05", "+8:05", "8:0_5", "٨:٠٥"):
        with pytest.raises(RoutineError):
            validate_window(bad)
    assert validate_window("8:05") == "08:05"
    for bad in ("１２.５", "1_000", "+5"):
        with pytest.raises(RoutineError):
            validate_cost_limit(bad)
    assert validate_cost_limit("-0.0") == 0.0
    assert str(validate_cost_limit("-0.0")) == "0.0"
    with pytest.raises(RoutineError):
        validate_trigger_config("email", {"subject_contains": SECRET})
    with pytest.raises(RoutineError):
        validate_trigger_config(
            "calendar", {"minutes_before": 10 ** 5000})
    for step in (
        {"title": ["x"], "what": "y", "assignee": "captain"},
        {"title": "t", "what": SECRET, "assignee": "captain"},
        {"title": "t", "what": "y", "assignee": "captain",
         "reversible": "false"},
        {"title": "t", "what": "y", "assignee": "captain",
         "targets": [SECRET]},
        {"title": "t", "what": "y", "assignee": "captain",
         "api_key": SECRET},
    ):
        with pytest.raises(RoutineError):
            validate_plan_steps([step])
    for raw in ({"notify": "false"}, {"quiet": "false"},
                {"chain_to": SECRET}, {"chain_to": ["x"]},
                {"ｎｏｔｉｆｙ": True}, {"api_key": SECRET}):
        with pytest.raises(RoutineError):
            validate_e6(raw)
    assert validate_e6({"notify": 1, "chain_to": "next"}) == {
        "chain_to": "next", "notify": True}
