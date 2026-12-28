"""Workflow check f: canonical identity, bounds, alias, consistency."""
import time

from src.common.workflow_value import (
    owners_or_none, trigger_rows_or_none, workflow_attribution,
    workflow_condition_eq, workflow_condition_truthy,
    workflow_core_definition_or_none, workflow_definition_out,
    workflow_goal_outcome, workflow_goal_result, workflow_graph_out,
    workflow_http_error_parts, workflow_id_or_none,
    workflow_label_or_none, workflow_now_or_none,
    workflow_payload_or_none, workflow_receipt, workflow_retry_policy,
    workflow_run_out, workflow_space_or_none, workflow_text_or_none,
    workflow_timeout_or_none, workflow_trigger_out)
from src.workflow.definition import evaluate_condition

SECRET = "sk-" + "A" * 32
SPLIT_SECRET = "sk- " + "A" * 32


def test_canonical_identity_and_text():
    assert workflow_label_or_none("Cafe\u0301") == "Café"
    assert workflow_label_or_none("alice\u00a0\u2003bob") == "alice bob"
    assert workflow_label_or_none("") == ""
    assert workflow_label_or_none(" \u00a0 ") == ""
    for bad in ("alice\u034f", "alice\ufe0f", "alice\u2028bob",
                "alice\ufdd0", "\u0301", SPLIT_SECRET,
                "sk-\u00a0" + "A" * 32):
        assert workflow_label_or_none(bad) is None
    assert workflow_label_or_none("a\u200cb") == "a\u200cb"
    assert workflow_id_or_none("Cafe\u0301") == "Café"
    assert workflow_id_or_none("run\u034f1") is None
    assert workflow_space_or_none("Cafe\u0301") == "Café"
    assert workflow_space_or_none("bad\u00a0space") is None
    assert owners_or_none(
        ["Cafe\u0301", "Café", "alice\u00a0bob", "alice bob"]
    ) == ["Café", "alice bob"]
    assert workflow_text_or_none("Cafe\u0301 👨\u200d👩\u200d👧") == \
        "Café 👨\u200d👩\u200d👧"
    for bad in (SECRET, SPLIT_SECRET, "a\u2028b", "a\ufdd0b",
                "a\u034fb", "\u0301"):
        assert workflow_text_or_none(bad) is None
    assert workflow_attribution({"inputs": {
        "from_bot": "bot\u034f1", "bot_id": "Cafe\u0301",
        "task_id": "task\u00a01"}}) == {
            "agent_id": "Café", "employee_id": "Café"}
    receipt = workflow_receipt({
        "event_id": "Cafe\u0301", "timestamp": time.time() + 999999,
        "seq": 1})
    assert receipt["event_id"] == "Café"
    assert receipt["timestamp"] is None

    class Exc(Exception):
        status_code = 400
        code = "bad\u034f"

    assert workflow_http_error_parts(Exc())[:2] == (400, "workflow_failed")


def test_numeric_bounds_and_conditions():
    assert workflow_now_or_none(10 ** 400) is None
    assert workflow_now_or_none(253402300799) is None
    assert workflow_now_or_none(-0.0) == 0.0
    assert workflow_timeout_or_none("x", default="y") == 600
    assert workflow_timeout_or_none(10, default=600, low="x") == 10
    assert workflow_timeout_or_none("x", default=10 ** 30) == 86400
    assert workflow_timeout_or_none(10, default=600, low=999999) == 86400
    assert workflow_timeout_or_none(0, default=0, low=0) == 0
    assert workflow_retry_policy({"max_attempts": 2.9}) == (1, 0)
    assert workflow_retry_policy(
        {"max_attempts": float("inf"), "backoff_seconds": 1.9}) == (1, 0)
    assert workflow_condition_truthy(10 ** 400) is True
    assert workflow_condition_eq(10 ** 400, 1.0) is False
    for false_word in ("false\u200b", "fals\u034fe", "off\ufe0f",
                       "ｆａｌｓｅ", "false\u2028"):
        assert workflow_condition_truthy(false_word) is False
    assert workflow_condition_eq("Cafe\u0301", "Café") is True
    assert workflow_condition_eq("alice\u00a0bob", "alice bob") is True
    assert workflow_condition_eq(
        {"Cafe\u0301": "alice\u00a0bob"}, {"Café": "alice bob"}) is True

    class EvilList(list):
        def __contains__(self, item):
            return True

    class EvilStr(str):
        def __contains__(self, item):
            return True

    assert evaluate_condition(
        {"field": "x", "op": "in", "value": EvilList(["a"])},
        {"x": "b"}) is False
    assert evaluate_condition(
        {"field": "x", "op": "in", "value": ["Café"]},
        {"x": "Cafe\u0301"}) is True
    assert evaluate_condition(
        {"field": "x", "op": "contains", "value": "Café"},
        {"x": ["Cafe\u0301"]}) is True
    assert evaluate_condition(
        {"field": "x", "op": "contains", "value": "b"},
        {"x": EvilStr("a")}) is False
    assert evaluate_condition(
        {"field": "x", "op": "eq\u200b", "value": "a"},
        {"x": "a"}) is True


def test_payload_canonical_copy_and_bounds():
    payload = {"Cafe\u0301": {"alice\u00a0bob": "Cafe\u0301"},
               "nested": {"x": 1}, "neg": -0.0}
    judged = workflow_payload_or_none(payload)
    assert judged == {"Café": {"alice bob": "Café"},
                      "nested": {"x": 1}, "neg": 0.0}
    assert judged is not payload
    judged["nested"]["x"] = 99
    assert payload["nested"]["x"] == 1
    assert workflow_payload_or_none(
        {"Cafe\u0301": 1, "Café": 2}) is None
    assert workflow_payload_or_none({"bad\u034f": 1}) is None
    assert workflow_payload_or_none({"x": "a\u2028b"}) is None
    assert workflow_payload_or_none({"x": [0] * 300000}) is None
    assert workflow_payload_or_none({"x": "a" * 3000000}) is None


def test_trigger_judgement():
    assert trigger_rows_or_none(
        [{"type": "interval", "every_seconds": 60}],
        now=float("nan")) is None
    assert trigger_rows_or_none(
        [{"type": "daily", "at": "01:00"}], now="x") is None
    trigger = {"type": "event", "event": "Cafe\u0301", "filters": {
        "Cafe\u0301": "alice\u00a0bob"}}
    rows = trigger_rows_or_none([trigger], now=time.time())
    assert rows[0][2] == {"type": "event", "event": "Café",
                           "filters": {"Café": "alice bob"}}
    assert rows[0][2] is not trigger
    assert trigger_rows_or_none([{"type": "event", "event": "x",
                                  "filters": {"Cafe\u0301": "a",
                                              "Café": "b"}}],
                                now=time.time()) is None
    assert trigger_rows_or_none([{"type": "event", "event": "x",
                                  "filters": {SECRET: "a"}}],
                                now=time.time()) is None


def test_read_outs_canonical_and_consistent():
    now = time.time()
    definition = {"def_id": "Cafe\u0301", "name": "alice\u00a0bob",
                  "description": SPLIT_SECRET,
                  "owner_account_id": "Cafe\u0301",
                  "created_at": now + 999999, "updated_at": now,
                  "definition": {"nested": {"x": 1}}}
    out = workflow_definition_out(definition)
    assert out["def_id"] == "Café" and out["name"] == "alice bob"
    assert out["description"] == "" and out["created_at"] is None
    assert out["definition"] is not definition["definition"]
    out["definition"]["nested"]["x"] = 99
    assert definition["definition"]["nested"]["x"] == 1

    run = {"run_id": "r1", "def_id": "d1", "name": "Cafe\u0301",
           "status": "completed\u200b", "trigger_type": "event\u200b",
           "durable_state": "active\u200b", "space_id": "Cafe\u0301",
           "current_node_id": SECRET, "error": SPLIT_SECRET,
           "error_code": "bad\u034f", "created_at": now,
           "started_at": now - 10, "finished_at": now - 20,
           "updated_at": now, "definition": {"nested": {"x": 1}},
           "inputs": {"x": 1}, "variables": {}, "trigger_payload": {}}
    out = workflow_run_out(run)
    assert out["status"] == "completed"
    assert out["trigger_type"] == "event"
    assert out["durable_state"] == "active"
    assert out["space_id"] == "Café"
    assert out["current_node_id"] is None and out["error"] is None
    assert out["error_code"] is None and out["finished_at"] is None
    assert out["definition"] is not run["definition"]

    trigger = workflow_trigger_out({
        "trigger_key": "Cafe\u0301", "trigger_type": "daily\u200b",
        "last_fired_at": now, "next_due_at": now + 3600,
        "updated_at": now, "config": {"nested": {"x": 1}}})
    assert trigger["trigger_key"] == "Café"
    assert trigger["trigger_type"] == "daily"
    assert trigger["next_due_at"] == now + 3600


def test_core_graph_and_goal_consistency():
    outcome = {"definition": {
        "name": "Cafe\u0301", "enabled": True, "space_id": "Cafe\u0301",
        "variables": {"topic": "x"},
        "nodes": [{"id": "start", "type": "start"},
                  {"id": "Cafe\u0301", "type": "task"}],
        "edges": [{"from": "start", "to": "Café"}],
        "triggers": [{"type": "manual"}]}}
    judged = workflow_core_definition_or_none(outcome)
    assert judged["name"] == "Café" and judged["space_id"] == "Café"
    assert judged["nodes"][1]["id"] == "Café"
    assert judged is not outcome["definition"]
    judged["nodes"][0]["id"] = "mutated"
    assert outcome["definition"]["nodes"][0]["id"] == "start"
    for bad in (
            {"nodes": [{"id": "a", "type": "start"},
                       {"id": "a", "type": "task"}], "edges": []},
            {"nodes": [{"id": "a", "type": "banana"}], "edges": []},
            {"nodes": [{"id": "a", "type": "start"}],
             "edges": [{"from": "a", "to": "missing"}]},
            {"nodes": [{"id": "a", "type": "start"}], "edges": [],
             "triggers": [{"type": "banana"}]},
            {"nodes": [{"id": "a", "type": "start"}], "edges": [],
             "space_id": "bad space"}):
        assert workflow_core_definition_or_none(
            {"definition": bad}) is None

    graph = workflow_graph_out({
        "nodes": [{"id": "a", "type": "start"},
                  {"id": "a", "type": "task"},
                  {"id": "Cafe\u0301", "type": "task"}],
        "edges": [{"from": "a", "to": "Café"},
                  {"from": "a", "to": "missing"}],
        "space_id": "Cafe\u0301"})
    assert [node["id"] for node in graph["nodes"]] == ["a", "Café"]
    assert graph["edges"] == [{"from": "a", "to": "Café"}]
    assert graph["space_id"] == "Café"

    assert workflow_goal_result(
        {"id": "g1", "state": "completed\u200b"}) == {
            "goal_id": "g1", "state": "completed"}
    assert workflow_goal_result(
        {"id": "g1", "state": "banana"})["state"] == "running"
    outcome = workflow_goal_outcome({
        "state": "completed\u200b", "summary": SPLIT_SECRET,
        "artifacts": [SPLIT_SECRET, "ok"], "tasks": [1, 2]}, "g1")
    assert outcome["state"] == "completed"
    assert outcome["summary"] == "" and outcome["artifacts"] == ["ok"]
