"""Workflow check i: space-token/namespace second identity,
sensitive/shadow payload keys, unknown-key labelled riding."""
from src.common.workflow_value import (
    owners_or_none, trigger_rows_or_none, workflow_attribution,
    workflow_core_definition_or_none, workflow_definition_out,
    workflow_goal_outcome, workflow_graph_out, workflow_id_or_none,
    workflow_label_or_none, workflow_name_or_none,
    workflow_payload_or_none, workflow_receipt, workflow_run_out,
    workflow_space_or_none, workflow_text_or_none,
    workflow_trigger_out)


def test_space_token_namespace_second_identity_refused():
    for bad in ("teacher account:alice", "team nu11",
                "lead human\u5bc6alice", "account:alice",
                "tenant:alice", "human:alice"):
        assert workflow_label_or_none(bad) is None, repr(bad)
        assert workflow_name_or_none(bad) is None, repr(bad)
        assert owners_or_none([bad]) is None, repr(bad)
    for bad in ("account:alice", "tenant:alice", "human:alice"):
        assert workflow_id_or_none(bad) is None, repr(bad)
        assert workflow_space_or_none(bad) is None, repr(bad)
    for bad in ("teacher account:alice", "team nu11",
                "lead human\u5bc6alice"):
        assert workflow_text_or_none(bad) is None, repr(bad)
        assert workflow_payload_or_none({"note": bad}) is None
    assert workflow_attribution(
        {"inputs": {"from_bot": "account:alice"}}) == {}
    assert workflow_receipt(
        {"event_id": "tenant:alice"})["event_id"] is None
    assert trigger_rows_or_none(
        [{"type": "event", "event": "teacher account:alice"}],
        now=1700000000) is None
    # Prose / model / path spellings keep.
    assert workflow_label_or_none("Alice Smith") == "Alice Smith"
    assert workflow_id_or_none("read:docs") == "read:docs"
    assert workflow_id_or_none("llama3:8b") == "llama3:8b"
    assert workflow_label_or_none("docs/guide") == "docs/guide"
    assert workflow_text_or_none("token count 5") == "token count 5"
    assert workflow_text_or_none(
        "bank account explained") == "bank account explained"
    assert workflow_text_or_none(
        "password manager notes") == "password manager notes"
    assert workflow_payload_or_none(
        {"note": "read:docs guide"}) == {"note": "read:docs guide"}


def test_sensitive_shadow_payload_keys_refused():
    for bad in ({"bank_account": "123456"}, {"pin_code": "1234"},
                {"nested": {"ssh_key": "x"}},
                {"magic_link": "abc12345"},
                {"credit_score": 750},
                {"author": "a", "4uthor": "b"},
                {"enabled": True, "en4bled": False},
                {"teacher account:alice": 1}):
        assert workflow_payload_or_none(bad) is None, repr(bad)
    assert workflow_payload_or_none(
        {"author": "a", "token_count": 5,
         "country_code": "HK"}) == {
             "author": "a", "token_count": 5, "country_code": "HK"}
    # Core definition sensitive node config never lands.
    assert workflow_core_definition_or_none({"definition": {
        "nodes": [{"id": "n1", "type": "task",
                   "config": {"pin_code": "1234"}}],
        "edges": []}}) is None


def test_unknown_keys_labelled_never_ride_out():
    run = workflow_run_out({
        "run_id": "r1", "status": "completed",
        "evil": {"note": "my pin is 1234"},
        "bank_account": "123456",
        "note": "teacher account:alice", "keep": "hello"})
    assert "1234" not in repr(run)
    assert "123456" not in repr(run)
    assert "teacher account:alice" not in repr(run)
    assert run["keep"] == "hello"
    definition = workflow_definition_out({
        "def_id": "d1", "evil": "my pin is 1234",
        "bank_account": "123456"})
    assert "1234" not in repr(definition)
    assert "123456" not in repr(definition)
    trigger = workflow_trigger_out({
        "def_id": "d1", "evil": "my pin is 1234"})
    assert "1234" not in repr(trigger)
    graph = workflow_graph_out({
        "nodes": [{"id": "n1", "type": "task",
                   "bank_account": "123456",
                   "note": "teacher account:alice",
                   "config": {"pin_code": "1234"}}],
        "edges": [], "triggers": []})
    assert "123456" not in repr(graph)
    assert "teacher account:alice" not in repr(graph)
    assert "1234" not in repr(graph)
    outcome = workflow_goal_outcome({
        "state": "completed", "summary": "ok",
        "artifacts": [{"bank_account": "123456",
                       "note": "my pin is 1234"},
                      "teacher account:alice", "real.txt"]}, "g1")
    assert "123456" not in repr(outcome)
    assert "1234" not in repr(outcome)
    assert "teacher account:alice" not in repr(outcome)
    assert "real.txt" in repr(outcome)
