"""Workflow check h: leet/synonym/QP secret text + payload values,
QP/variant shadow keys + vocabulary, shadow trigger type/daily,
garbage prefix hiding goal artifacts."""
from src.common.workflow_value import (
    trigger_rows_or_none, workflow_condition_contains,
    workflow_condition_eq, workflow_condition_truthy,
    workflow_core_definition_or_none, workflow_goal_outcome,
    workflow_goal_result, workflow_graph_out,
    workflow_payload_or_none, workflow_run_out,
    workflow_shadow_word, workflow_text_or_none)

SECRET = "sk-" + "A" * 32


def test_leet_synonym_qp_secret_text_and_payload_refused():
    for bad in ("p@ssword hunter2value", "s3cret=abc12345",
                "t0ken: abc12345", "magic_link abc12345",
                "reset_code abc12345", "token\u2236 abc12345",
                "=73k-" + "A" * 32, "sk_-" + "A" * 32, SECRET):
        assert workflow_text_or_none(bad) is None, repr(bad)
        assert workflow_payload_or_none({"note": bad}) is None, repr(bad)
    assert workflow_text_or_none("password manager guide") == \
        "password manager guide"
    assert workflow_text_or_none("token count is 3") == \
        "token count is 3"
    assert workflow_payload_or_none({"token": "t"}) == {"token": "t"}
    assert workflow_payload_or_none(
        {"note": "fish & chips 100%"}) == {"note": "fish & chips 100%"}
    # Core definition node label secret never lands in the store.
    assert workflow_core_definition_or_none({"definition": {
        "nodes": [{"id": "n1", "type": "task", "label": SECRET}],
        "edges": []}}) is None
    # Graph presentation cleans leet/synonym node text too.
    graph = workflow_graph_out({"nodes": [{
        "id": "n1", "type": "task",
        "name": "p@ssword hunter2value",
        "label": "reset_code abc12345"}], "edges": [], "triggers": []})
    assert "hunter2value" not in repr(graph)
    assert "abc12345" not in repr(graph)
    run = workflow_run_out({"run_id": "r1", "inputs": {"note": SECRET}})
    assert SECRET not in repr(run)


def test_qp_variant_shadow_payload_keys_refused():
    assert workflow_payload_or_none({"a": 1, "=61": 2}) is None
    assert workflow_payload_or_none(
        {"enabled": True, "enabl=65d": False}) is None
    assert workflow_payload_or_none(
        {"enabled": True, "enabled\u3002": False}) is None
    assert workflow_payload_or_none({"a": 1, "a\u3002": 2}) is None
    # Lone encoded-looking / punctuation keys keep their spelling.
    assert workflow_payload_or_none({"=61": 2}) == {"=61": 2}
    assert workflow_payload_or_none({"?": 1, "!": 2}) == {"?": 1, "!": 2}
    assert workflow_payload_or_none({"a": 1, "b": 2}) == {"a": 1, "b": 2}


def test_qp_variant_leet_vocabulary_and_conditions():
    for word in ("compl=65ted", "completed\u3002", "completed\u2022",
                 "[completed]", "c0mpleted"):
        assert workflow_shadow_word(word) == "completed", repr(word)
        assert workflow_run_out({"status": word})["status"] == \
            "completed", repr(word)
    assert workflow_goal_result(
        {"id": "g1", "state": "completed\u3002"})["state"] == "completed"
    for false_word in ("f=61lse", "f@lse", "fa1se", "false\u3002",
                       "[false]", "n0", "0ff"):
        assert workflow_condition_truthy(false_word) is False, \
            repr(false_word)
    assert workflow_condition_truthy("yes") is True
    assert workflow_condition_eq("f=61lse", "false") is True
    assert workflow_condition_eq("alice\u3002bob", "alice.bob") is True
    assert workflow_condition_contains("hello", "h=65llo") is True
    assert workflow_condition_contains("abc", "") is False


def test_shadow_trigger_type_and_daily_time():
    rows = trigger_rows_or_none(
        [{"type": "interv&#97;l", "every_seconds": 60}],
        now=1700000000)
    assert rows is not None and rows[0][1] == "interval"
    assert rows[0][2]["type"] == "interval"
    rows = trigger_rows_or_none(
        [{"type": "daily", "at": "\uff10\uff19\uff1a00"}],
        now=1700000000)
    assert rows is not None and rows[0][2]["at"] == "09:00"
    assert trigger_rows_or_none(
        [{"type": "interv=61l", "every_seconds": 60}],
        now=1700000000) is not None
    assert trigger_rows_or_none(
        [{"type": "bogus", "every_seconds": 60}],
        now=1700000000) is None
    core = workflow_core_definition_or_none({"definition": {
        "nodes": [], "edges": [],
        "triggers": [{"type": "interv&#97;l", "every_seconds": 60}]}})
    assert core is not None
    assert core["triggers"][0]["type"] == "interval"


def test_garbage_prefix_never_hides_goal_artifacts():
    outcome = workflow_goal_outcome({
        "state": "completed", "summary": "ok",
        "artifacts": [None] * 10000 + ["real.txt"]}, "g1")
    assert outcome["artifacts"] == ["real.txt"]
