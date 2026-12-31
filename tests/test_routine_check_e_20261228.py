"""Routine residual shapes (routine-check-e 20261228).

Registration: docs/ROUTINE-CHECK-E-20261228.md
"""
import json
import sqlite3

import pytest

from src.common.routine_value import (
    artifacts_or_none, claim_key_or_none, clean_run_text,
    judged_trigger_config, owners_or_none, plan_steps_or_none,
    routine_id_or_none, routine_label_or_none)
from src.tasks.routines import RoutineError, RoutineStore

LABELLED = (
    "bank_account-123456", "pin code 1234", "my pin is 1234",
    "magic_link-abc123", "credit-score-750", "信用分 750",
    "passw0rd", "magic.link.abc123", "magic/link/abc123",
    "身份证号-110101199001011234")
NAMESPACE = (
    "account:alice", "person:alice", "worker:alice",
    "4ccount:alice", "human密alice", "role😀alice",
    "account密alice", "nu11", "n0ne", "undef1ned",
    "gl0bal_legacy")


def _store(tmp_path):
    return RoutineStore(str(tmp_path / "routines.db"))


def _create(store, **over):
    base = dict(
        name="晨报", owner_account_id="owner-1",
        created_by="owner-1", trigger_type="webhook",
        schedule="", timezone_name="Asia/Shanghai",
        action_kind="chat_message", action_text="hi",
        plan_title="", plan_goal="", plan_steps=[])
    base.update(over)
    return store.create_routine(**base)


def test_namespace_and_labelled_identity_refused(tmp_path):
    store = _store(tmp_path)
    for value in NAMESPACE:
        assert routine_label_or_none(value, "owner_account_id") is None
        assert routine_label_or_none(value, "source") is None
        assert routine_id_or_none(value) is None
        assert claim_key_or_none(value) is None
        with pytest.raises(RoutineError):
            _create(store, owner_account_id=value)
    for value in LABELLED:
        assert routine_label_or_none(value, "name") is None
        assert claim_key_or_none(value) is None
        with pytest.raises(RoutineError):
            _create(store, name=value)
        with pytest.raises(RoutineError):
            _create(store, action_text=value)
    assert store.list_routines() == []
    # bare email / prose / clean namespaces keep
    made = _create(
        store, name="bank account explained",
        owner_account_id="alice@example.com",
        action_text="pin count is 3, password manager notes")
    assert made["owner_account_id"] == "alice@example.com"
    for value in ("read:docs", "llama3:8b", "café",
                  "alice密bob", "key1", "Alice Smith"):
        assert routine_label_or_none(
            value, "owner_account_id") == value
    assert owners_or_none(["alice", "4lice", "Alice"]) == ["alice"]
    assert owners_or_none(["mary-ann", "maryann"]) == [
        "mary-ann", "maryann"]
    assert owners_or_none(["alice", "account:alice"]) == ["alice"]


def test_labelled_plan_trigger_run_faces(tmp_path):
    for value in LABELLED:
        assert plan_steps_or_none([{"title": value}]) is None
        assert artifacts_or_none([value]) is None
        assert clean_run_text(value, 2000) == ""
        assert judged_trigger_config(
            {"subject_contains": value}) == {}
    for key in ("bank_account", "credit_score", "passw0rd",
                "account:author", "human密author", "nu11",
                "[author]"):
        assert plan_steps_or_none([{key: "123456"}]) is None
    assert plan_steps_or_none(
        [{"author": "alice", "4uthor": "bob"}]) is None
    assert plan_steps_or_none([{
        "title": "晨报", "author": "alice",
        "country_code": "CN"}]) is not None
    assert judged_trigger_config(
        {"subject_contains": "alice@example.com"}) == {
            "subject_contains": "alice@example.com"}


def test_stock_rows_clean(tmp_path):
    store = _store(tmp_path)
    rid = _create(store)["routine_id"]
    conn = sqlite3.connect(store._db_path)
    conn.execute(
        "UPDATE routines SET name=?, owner_account_id=?,"
        " action_text=?, plan_steps_json=?,"
        " trigger_config_json=? WHERE routine_id=?",
        ("bank_account-123456", "account:alice",
         "my pin is 1234",
         json.dumps([{"bank_account": "123456"}]),
         json.dumps({"subject_contains": "my pin is 1234"}),
         rid))
    conn.execute(
        "INSERT INTO routine_runs(run_id, routine_id, trigger,"
        " reason, status, result_text, error, artifacts_json,"
        " tokens_used, plan_id, started_at, ended_at,"
        " duration_ms) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("rrun-y", rid, "bank_account-123456", "hi", "success",
         "my pin is 1234", "", json.dumps(["magic_link-abc123"]),
         0, "account:alice", 1, 2, 3))
    conn.commit()
    conn.close()
    view = store.get_routine(rid)
    assert "123456" not in json.dumps(view)
    assert view["name"] == "" and view["owner_account_id"] == ""
    assert view["action_text"] == "" and view["plan_steps"] == []
    assert view["trigger_config"] == {}
    run = store.get_run("rrun-y")
    assert "1234" not in json.dumps(run)
    assert run["trigger"] == "" and run["plan_id"] == ""
    assert run["result_text"] == "" and run["artifacts"] == []
