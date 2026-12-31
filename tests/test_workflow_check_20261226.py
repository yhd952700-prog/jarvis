"""Workflow check 2026-12-26: definition/run/trigger judgement.

登记: docs/WORKFLOW-CHECK-20261226.md
"""
from __future__ import annotations

import sqlite3

import pytest


def _store(tmp_path):
    from src.workflow.store import WorkflowStore
    return WorkflowStore(str(tmp_path / "w.db"))


BASE = {"name": "flow", "description": "d", "enabled": True,
        "nodes": [], "edges": [], "triggers": [{"type": "manual"}]}


def test_workflow_value_authority():
    from src.common.workflow_value import (
        owners_or_none, trigger_rows_or_none, workflow_bool_or_none,
        workflow_definition_out, workflow_run_out)

    assert workflow_bool_or_none(True) is True
    assert workflow_bool_or_none(0) is False
    for bad in ("false", "true", 2, None, [1]):
        assert workflow_bool_or_none(bad) is None, repr(bad)
    assert owners_or_none("alice") == ["alice"]
    assert owners_or_none(["alice", "bob"]) == ["alice", "bob"]
    assert owners_or_none([["alice"]]) is None
    assert owners_or_none(123) is None
    rows = trigger_rows_or_none([
        {"type": "manual"},
        {"type": "interval", "every_seconds": 60},
        {"type": "daily", "at": "9:05"},
        {"type": "event", "event": "order.created",
         "filters": {"k": "v"}},
    ], now=1000.0)
    assert [r[1] for r in rows] == ["interval", "daily", "event"]
    assert rows[0][3] == 1060.0
    for bad in ("abc", [1], [{"type": "bogus"}],
                [{"type": "interval", "every_seconds": "60"}],
                [{"type": "interval", "every_seconds": 0}],
                [{"type": "interval", "every_seconds": 10 ** 9}],
                [{"type": "daily", "at": "99:99"}],
                [{"type": "event", "event": ""}],
                [{"type": "event", "event": "x",
                  "filters": {"k": ["v"]}}]):
        assert trigger_rows_or_none(bad, now=1000.0) is None, repr(bad)
    out = workflow_definition_out({
        "def_id": "wf_1", "name": 123, "description": None,
        "enabled": "false", "version": "x", "definition": [1],
        "owner_account_id": ["a"], "created_at": "garbage"})
    assert out["enabled"] is False and out["version"] == 1
    assert out["name"] == "" and out["definition"] == {}
    assert out["owner_account_id"] == "" and out["created_at"] is None
    run = workflow_run_out({
        "run_id": "run_1", "def_version": "x", "name": None,
        "status": "bogus", "definition": "hi", "inputs": [1],
        "variables": [1], "trigger_payload": "hi",
        "durable_segment": "x", "current_node_id": ["n"],
        "error": ["x"], "created_at": float("inf")})
    assert run["def_version"] == 1 and run["definition"] == {}
    assert run["inputs"] == {} and run["variables"] == {}
    assert run["trigger_payload"] == {}
    assert run["durable_segment"] == 0
    assert run["current_node_id"] is None and run["error"] is None
    assert run["created_at"] is None


def test_definition_store_judgement(tmp_path):
    from src.workflow.store import StoreError
    s = _store(tmp_path)
    for bad in ([1], {**BASE, "name": ["x"]},
                {**BASE, "enabled": "false"},
                {**BASE, "description": ["x"]},
                {**BASE, "triggers": [
                    {"type": "interval", "every_seconds": "abc"}]},
                {**BASE, "triggers": [{"type": "daily", "at": "99:99"}]},
                {**BASE, "triggers": [{"type": "bogus"}]}):
        with pytest.raises(StoreError):
            s.create_definition(bad, owner_account_id="alice")
    # rejected trigger shape leaves no half-created definition
    assert s.list_definitions() == []
    with pytest.raises(StoreError):
        s.create_definition(dict(BASE), owner_account_id=["alice"])
    rec = s.create_definition(
        {**BASE, "triggers": [{"type": "interval",
                               "every_seconds": 60}]},
        owner_account_id="alice", created_by="alice")
    did = rec["def_id"]
    assert [d["def_id"] for d in s.list_definitions(owners="alice")] == [did]
    assert s.list_definitions(owners=[["alice"]]) == []
    assert s.get_definition(["x"]) is None
    with pytest.raises(StoreError):
        s.set_definition_enabled(did, "false")
    assert s.set_definition_enabled(did, False)["enabled"] is False
    assert s.list_definitions(include_disabled="false") == []
    for bad_version in ("abc", 1.9, True, 0):
        with pytest.raises(StoreError):
            s.update_definition(did, dict(BASE),
                                expected_version=bad_version)
    updated = s.update_definition(did, dict(BASE), expected_version=1)
    assert updated["version"] == 2
    # legacy bad row cannot crash read faces
    conn = sqlite3.connect(s.path)
    conn.execute(
        "UPDATE workflow_defs SET enabled='false',"
        " definition_json='[1,2]', version='x',"
        " name=CAST(x'313233' AS BLOB)"
        " WHERE def_id=?", (did,))
    conn.commit()
    row = s.get_definition(did)
    assert row["enabled"] is False and row["definition"] == {}
    assert row["version"] == 1 and row["name"] == ""
    assert s.list_definitions()[0]["enabled"] is False
    # set_enabled on legacy non-dict definition_json does not crash
    assert s.set_definition_enabled(did, True)["enabled"] is True


def test_run_trigger_store_judgement(tmp_path):
    from src.workflow.store import StoreError
    s = _store(tmp_path)
    rec = s.create_definition(
        {**BASE, "triggers": [{"type": "event", "event": "ping"}]},
        owner_account_id="alice", created_by="alice")
    did = rec["def_id"]
    run_kw = dict(def_id=did, def_version=1, trigger_type="manual",
                  trigger_payload={}, inputs={},
                  owner_account_id="alice", submitted_by="alice")
    for kwargs in (dict(inputs=[1]), dict(trigger_payload=[1]),
                   dict(trigger_type="bogus"), dict(def_version="x"),
                   dict(def_version=True), dict(owner_account_id=["a"]),
                   dict(space_id=["sp"]), dict(durable_state="bogus")):
        with pytest.raises(StoreError):
            s.create_run(dict(BASE), **{**run_kw, **kwargs})
    with pytest.raises(StoreError):
        s.create_run([1], **run_kw)
    run = s.create_run(dict(BASE), **run_kw)
    rid = run["run_id"]
    assert len(s.list_runs(owners="alice")) == 1
    assert s.list_runs(owners=[["alice"]]) == []
    assert s.list_runs(status=["pending"]) == []
    assert s.get_run(["x"]) is None
    with pytest.raises(StoreError):
        s.finish_run(rid, status="completed", outcome=["x"])
    with pytest.raises(StoreError):
        s.finish_run(rid, status="pending")
    with pytest.raises(StoreError):
        s.finish_run("nope", status="completed")
    with pytest.raises(StoreError):
        s.update_run_variables(rid, [1])
    with pytest.raises(StoreError):
        s.claim_run_variable(rid, ["k"], {"token": "t"})
    with pytest.raises(StoreError):
        s.claim_run_variable(rid, "k", [1])
    assert s.claim_run_variable(rid, "k", {"token": "t"}) == "claimed"
    assert s.release_run_variable_claim(rid, ["k"], "t") is False
    assert s.release_run_variable_claim(rid, "k", ["t"]) is False
    assert s.release_run_variable_claim(rid, "k", "t") is True
    with pytest.raises(StoreError):
        s.set_run_durable_segment(rid, segment="x", segment_start="n1")
    with pytest.raises(StoreError):
        s.set_run_durable_state(rid, "bogus")
    with pytest.raises(StoreError):
        s.mark_run_running(rid, current_node_id=["n"])
    done = s.finish_run(rid, status="completed", outcome="ok")
    assert done["status"] == "completed"
    # triggers: bad shapes read empty / no crash, never split strings
    assert s.due_triggers("abc") == []
    assert s.event_triggers(["ping"]) == []
    assert [t["trigger_type"] for t in s.event_triggers("ping")] == ["event"]
    assert s.list_triggers(kind=["event"]) == []
    assert s.summary(owners="alice")["definitions"] == 1
    assert s.summary(owners=[["alice"]])["definitions"] == 0
    conn = sqlite3.connect(s.path)
    conn.execute(
        "UPDATE workflow_runs SET definition_json='\"hi\"',"
        " inputs_json='[1]', variables_json='[1]', status='bogus',"
        " durable_segment='x' WHERE run_id=?", (rid,))
    conn.execute(
        "UPDATE workflow_triggers SET config_json='[1]'"
        " WHERE def_id=?", (did,))
    conn.commit()
    row = s.get_run(rid)
    assert row["definition"] == {} and row["inputs"] == {}
    assert row["variables"] == {} and row["durable_segment"] == 0
    assert "bogus" not in s.summary()["runs"]
    assert s.event_triggers("ping") == []
    with pytest.raises(StoreError):
        s.mark_trigger_fired(f"{did}:0", retire="false")
    s.mark_trigger_fired(f"{did}:0")
    assert s.list_triggers()[0]["config"] == {}
