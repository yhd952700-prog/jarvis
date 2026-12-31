"""Step check 2026-12-26: workflow step + plan step judgement.

登记: docs/STEP-CHECK-20261226.md
"""
from __future__ import annotations

import sqlite3

import pytest


def _store(tmp_path):
    from src.workflow.store import WorkflowStore
    return WorkflowStore(str(tmp_path / "w.db"))


def test_step_value_authority():
    from src.common.step_value import (
        plan_steps_in, plan_steps_out, step_id_or_none,
        workflow_step_out)

    assert step_id_or_none(" st_1 ") == "st_1"
    for bad in ("", None, ["x"], 1, "a b", "a\nb", "x" * 201):
        assert step_id_or_none(bad) is None, repr(bad)[:40]
    fresh = plan_steps_in(
        [{"title": "a", "status": "done", "fail_count": 9}], fresh=True)
    assert fresh[0]["n"] == 1 and fresh[0]["status"] == "pending"
    assert fresh[0]["fail_count"] == 0 and fresh[0]["note"] == ""
    kept = plan_steps_in(
        [{"title": "a", "n": 2, "status": "Blocked",
          "fail_count": 1, "note": "等"}], fresh=False)
    assert kept[0]["status"] == "blocked" and kept[0]["n"] == 2
    for bad in ("abc", [1], [], [{"title": "x"}] * 51,
                [{"n": 1}, {"n": 1}], [{"status": "pwned"}],
                [{"fail_count": "y"}], [{"note": ["x"]}],
                [{"title": "x" * 20001}], [{1: "x"}]):
        assert plan_steps_in(bad, fresh=False) is None, repr(bad)[:60]
    assert plan_steps_out("hi") == []
    assert plan_steps_out({"a": 1}) == []
    out = plan_steps_out([1, {"n": "x", "status": "pwned",
                              "fail_count": "y", "title": 123,
                              "targets": "x", "reversible": "false",
                              "bot_id": ["b"], "note": None}])
    assert len(out) == 1
    assert out[0]["n"] == 2  # raw position kept
    assert out[0]["status"] == "pending"
    assert out[0]["fail_count"] == 0 and out[0]["title"] == ""
    assert out[0]["targets"] == [] and out[0]["reversible"] is False
    assert out[0]["bot_id"] == "" and out[0]["note"] == ""
    row = workflow_step_out({
        "step_id": "st_1", "inputs": [1], "outputs": "hi",
        "retryable": "false", "attempt": "x", "seq": "y",
        "started_at": "garbage", "error": ["x"], "name": None})
    assert row["inputs"] == {} and row["outputs"] == {}
    assert row["retryable"] is None and row["attempt"] == 1
    assert row["seq"] == 0 and row["started_at"] is None
    assert row["error"] is None and row["name"] == ""


def test_plan_store_step_judgement(tmp_path):
    from src.workflow.store import StoreError
    s = _store(tmp_path)
    base = dict(title="t", goal="g", created_by="o",
                owner_account_id="o")
    for bad_steps in ("abc", [1], [], [{"title": "x"}] * 51):
        with pytest.raises(StoreError):
            s.create_plan(steps=bad_steps, **base)
    with pytest.raises(StoreError):
        s.create_plan(title=["x"], goal="g", created_by="o",
                      owner_account_id="o", steps=[{"title": "a"}])
    plan = s.create_plan(steps=[{"title": "a", "what": "w"}], **base)
    pid = plan["plan_id"]
    for kwargs in ({"steps": "xyz"}, {"status": "bogus"},
                   {"version": "x"}, {"version": True},
                   {"started_at": float("inf")},
                   {"steps": [{"n": 1}, {"n": 1}]},
                   {"title": ["x"]}):
        with pytest.raises(StoreError):
            s.update_plan(pid, **kwargs)
    assert s.get_plan(["x"]) is None
    assert s.list_plans(owners="o")[0]["plan_id"] == pid
    assert s.list_plans(owners=[["o"]]) == []
    assert s.list_plans(status=["draft"]) == []
    # legacy bad steps_json cannot crash plan consumers
    conn = sqlite3.connect(s.path)
    for raw in ("[1,2]", '"hi"', '{"a":1}',
                '[{"n":"x","status":"done","fail_count":"y"}]'):
        conn.execute(
            "UPDATE workflow_plans SET steps_json=? WHERE plan_id=?",
            (raw, pid))
        conn.commit()
        steps = s.get_plan(pid)["steps"]
        assert isinstance(steps, list)
        for step in steps:
            assert isinstance(step, dict)
            assert isinstance(step["n"], int)
            assert isinstance(step["fail_count"], int)


def test_workflow_step_store_judgement(tmp_path):
    from src.workflow.store import StoreError
    s = _store(tmp_path)
    for kwargs in (
            dict(node={"name": "n"}, seq=1, inputs={}),
            dict(node={"id": "n1", "name": ["x"]}, seq=1, inputs={}),
            dict(node={"id": "n2"}, seq="x", inputs={}),
            dict(node={"id": "n3"}, seq=1, inputs={}, attempt=-3),
            dict(node={"id": "n4"}, seq=1, inputs=[1, 2]),
            dict(node={"id": "n5"}, seq=True, inputs={})):
        with pytest.raises(StoreError):
            s.begin_step("r1", **kwargs)
    with pytest.raises(StoreError):
        s.begin_step(["r"], node={"id": "n"}, seq=1, inputs={})
    step = s.begin_step("r1", node={"id": "n5", "name": "x",
                                    "type": "t"}, seq=1,
                        inputs={"a": 1})
    sid = step["step_id"]
    for kwargs in (dict(status="completed", outputs=[1]),
                   dict(status="failed", error=["x"]),
                   dict(status="failed", retryable="false"),
                   dict(status=["completed"])):
        with pytest.raises(StoreError):
            s.finish_step(sid, **kwargs)
    done = s.finish_step(sid, status="failed", error="boom",
                         retryable=False)
    assert done["retryable"] == 0 and done["error"] == "boom"
    assert s.get_step(["x"]) is None
    assert s.list_steps(["x"]) == []
    assert s.get_step_by_node(["r"], "n5") is None
    with pytest.raises(StoreError):
        s.mark_step_waiting("nope")
    # legacy garbage started_at: finish does not crash
    conn = sqlite3.connect(s.path)
    conn.execute(
        "UPDATE workflow_steps SET started_at='garbage',"
        " inputs_json='[1]', outputs_json='\"hi\"',"
        " retryable='false', attempt='x', seq='y' WHERE step_id=?",
        (sid,))
    conn.commit()
    row = s.get_step(sid)
    assert row["inputs"] == {} and row["outputs"] == {}
    assert row["retryable"] is None
    finished = s.finish_step(sid, status="completed")
    assert finished["duration_ms"] is None
