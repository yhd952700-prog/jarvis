"""Workflow check g: entity/injection identity, filler/encoded
secret text, payload encoded-shadow keys + unsafe ints, garbage
prefix hiding, encoded shadow words/conditions."""
from src.common.workflow_value import (
    owners_or_none, trigger_rows_or_none, workflow_attribution,
    workflow_condition_contains, workflow_condition_eq,
    workflow_condition_truthy, workflow_core_definition_or_none,
    workflow_goal_outcome, workflow_graph_out, workflow_id_or_none,
    workflow_label_or_none, workflow_name_or_none,
    workflow_payload_or_none, workflow_run_out, workflow_space_or_none,
    workflow_text_or_none)

SECRET = "sk-" + "A" * 32


def test_entity_injection_edge_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                "caf&eacute;", "alice;bob", "alice|bob", "alice,bob",
                "alice?bob", "alice#bob", "alice<bob", "[alice]",
                "(alice)", ".alice", "alice..bob", "-alice"):
        assert workflow_id_or_none(bad) is None, bad
        assert workflow_label_or_none(bad) is None, bad
    assert workflow_id_or_none("AT&T") == "AT&T"
    assert workflow_id_or_none("Cafe\u0301") == "Café"
    assert workflow_id_or_none("llama3:8b") == "llama3:8b"
    assert workflow_label_or_none("alice bob") == "alice bob"
    # Descriptive name keeps punctuation, entity still refused.
    assert workflow_name_or_none("Report; Q1, draft") == \
        "Report; Q1, draft"
    assert workflow_name_or_none("caf&eacute; report") is None
    assert owners_or_none(["alice&ampbob"]) is None
    assert workflow_space_or_none("alice;bob") is None
    assert workflow_attribution(
        {"inputs": {"bot_id": "alice&ampbob"}}) == {}
    assert trigger_rows_or_none(
        [{"type": "event", "event": "alice&ampbob"}],
        now=1700000000) is None
    assert workflow_core_definition_or_none({"definition": {
        "nodes": [{"id": "alice;bob", "type": "task"}],
        "edges": []}}) is None


def test_filler_and_encoded_secret_text_refused():
    for bad in ("\u3164", "\u2800", "\uffa0", "\u115f", "\ufffc",
                "Report\u3164", "%73k-" + "A" * 32,
                "sk&#45;" + "A" * 32, "sk\u2010" + "A" * 32,
                "sk\u2011" + "A" * 32, SECRET):
        assert workflow_text_or_none(bad) is None, repr(bad)
    assert workflow_text_or_none("fish & chips") == "fish & chips"
    assert workflow_text_or_none("100% coverage") == "100% coverage"
    assert workflow_text_or_none("Café 👨\u200d👩\u200d👧") == \
        "Café 👨\u200d👩\u200d👧"
    assert workflow_payload_or_none({"note": "\u3164"}) is None
    assert workflow_payload_or_none({"\u3164": 1}) is None
    assert workflow_payload_or_none({"caf&eacute;": 1}) is None
    assert workflow_payload_or_none(
        {"fish & chips": "100% coverage"}) == \
        {"fish & chips": "100% coverage"}


def test_payload_encoded_shadow_keys_and_unsafe_ints():
    assert workflow_payload_or_none({"a": 1, "&#97;": 2}) is None
    assert workflow_payload_or_none({"a": 1, "%61": 2}) is None
    assert workflow_payload_or_none(
        {"enabled": True, "\uff45nabled": False}) is None
    assert workflow_payload_or_none({"Name": 1, "name": 2}) is None
    assert workflow_payload_or_none(
        {"n": 9007199254740993}) is None
    assert workflow_payload_or_none(
        {"n": 9007199254740991}) == {"n": 9007199254740991}
    assert workflow_payload_or_none({"token": "t"}) == {"token": "t"}
    assert workflow_core_definition_or_none({"definition": {
        "nodes": [], "edges": [], "enabled": True,
        "\uff45nabled": False}}) is None
    assert workflow_condition_eq(
        9007199254740993, 9007199254740993) is False


def test_garbage_prefix_never_hides_true_rows():
    graph = workflow_graph_out({"nodes": ["garbage"] * 200 + [
        {"id": "real", "type": "task"}]})
    assert [n["id"] for n in graph["nodes"]] == ["real"]
    graph = workflow_graph_out({
        "nodes": [{"id": "a", "type": "start"},
                  {"id": "b", "type": "end"}],
        "edges": [{"from": "x", "to": "y"}] * 400 + [
            {"from": "a", "to": "b"}],
        "triggers": ["garbage"] * 200 + [
            {"type": "daily", "at": "08:00"}]})
    assert graph["edges"] == [{"from": "a", "to": "b"}]
    assert graph["triggers"] == [{"type": "daily", "at": "08:00"}]
    outcome = workflow_goal_outcome({
        "state": "completed", "summary": "ok",
        "artifacts": [""] * 20 + ["real.txt"]}, "g1")
    assert outcome["artifacts"] == ["real.txt"]
    assert owners_or_none([""] * 1000 + ["alice"]) == ["alice"]
    assert owners_or_none(["alice"] * 1000 + ["bob"]) == \
        ["alice", "bob"]
    assert owners_or_none(
        [f"u{i}" for i in range(20000)]) is None


def test_encoded_shadow_words_and_conditions():
    for word in ("&#99;ompleted", "%63ompleted",
                 "completed\u3164", "c\u043empleted"):
        assert workflow_run_out({"status": word})["status"] == \
            "completed", repr(word)
    for false_word in ("&#102;alse", "%66alse", "false\u3164",
                       "\u3164false", "no&#110;e"):
        assert workflow_condition_truthy(false_word) is False, \
            repr(false_word)
    assert workflow_condition_truthy("yes") is True
    assert workflow_condition_eq("%61lice", "alice") is True
    assert workflow_condition_eq("alice&ampbob", "alice&bob") is True
    assert workflow_condition_contains("hello", "h&#101;llo") is True
    assert workflow_condition_eq("100% coverage", "100% coverage") \
        is True
