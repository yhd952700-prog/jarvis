"""Agent residual guard (agent-check-c 20261228).

Entity/injection second identities, filler invisible text,
encoded enum phantom, clean_record shadow/unsafe/garbage rows.
"""
from src.common import agent_value as A

FILL = "\u3164\u3164"


def test_entity_injection_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob",
                "alice#bob", "alice\u3002bob"):
        assert A.agent_id_or_none(bad) is None, bad
        assert A.space_id_or_none(bad) is None, bad
        assert A.run_id_or_none(bad) is None, bad
    assert A.agent_id_or_none("AT&T") == "AT&T"
    assert A.agent_id_or_none("café") == "café"
    assert A.employee_name_or_none("llama3:8b") == "llama3:8b"
    assert A.entries_or_empty(
        ["alice&ampbob", "alice;bob", "shell"]) == ["shell"]
    assert A.task_ids_or_empty(
        ["alice&ampbob", "real"]) == ["real"]
    reg = A.registry_or_empty(
        {"alice": 1, "alice&ampbob": 2, "alice;bob": 3})
    assert reg == {"alice": 1}
    assert A.key_or_none("alice&ampbob") is None
    assert A.prompts_clean(
        {"alice&ampbob": "hi", "ok": "hi"}) == {"ok": "hi"}


def test_filler_text_never_rides():
    assert A.bounded_text(FILL) == ""
    assert A.bounded_text(FILL + "hello") == ""
    assert A.bounded_text("\u2800\u2800") == ""
    assert A.bounded_text("\ufffc") == ""
    assert A.bounded_text("fish & chips 100% coverage") == \
        "fish & chips 100% coverage"
    assert A.goal_text_or_none(FILL) is None
    assert A.goal_text_or_none(FILL + "do it") is None
    assert A.goal_text_or_none("do it") == "do it"
    assert A.prompts_clean({"k": FILL, "ok": "hi"}) == {"ok": "hi"}
    assert A.trace_text_or_none(FILL) is None


def test_encoded_enum_reads_true_word():
    assert A.risk_or_none("h&#105;gh") == "HIGH"
    assert A.risk_or_none("HIGH" + FILL) == "HIGH"
    assert A.tier_name_or_none("short&#95;term") == "short_term"
    assert A.memory_scope_or_none("&#76;1") == "L1"
    assert A.risk_or_none("garbage") is None
    row = A.result_row_clean(
        {"status": "comp&#108;eted", "agent_id": "alice&ampbob",
         "task": FILL}, "alice", "real task")
    assert row["status"] == "completed"
    assert row["agent_id"] == "alice"
    assert row["task"] == "real task"


def test_clean_record_shadow_unsafe_filler_garbage():
    assert A.clean_record({"Name": "a", "name": "b"}) == {"Name": "a"}
    assert A.clean_record({"note": FILL, "ok": 1}) == {"ok": 1}
    assert A.clean_record({"n": 9007199254740993, "ok": 1}) == {"ok": 1}
    assert A.clean_record({"a": [9007199254740993, 2]}) == \
        {"a": [None, 2]}
    assert A.clean_record(
        {"a": {"note": FILL, "n": 9007199254740993,
               "Name": 1, "name": 2}}) == {"a": {"Name": 1}}
    big = {f"api_key{i}": "x" for i in range(1000)}
    big["real"] = "yes"
    assert A.clean_record(big) == {"real": "yes"}
    assert A.clean_record({"token_count": 5}) == {"token_count": 5}
