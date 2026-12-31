"""Agent residual guard (agent-check-d 20261228).

Variant-separator second identities, pool space-token namespace,
labelled values riding records, glued labelled text and
1-as-i outcome phantom.
"""
from src.common import agent_value as A

VARIANT = ("alice\u2022bob", "alice\u00b7bob", "alice\u2044bob",
           "alice\uff1abob", "alice\uff0fbob", "alice\uff3cbob",
           "alice\uff0dbob", "alice\uff3fbob", "alice\uff0ebob",
           "alice\u2212bob", "alice\u2011bob")


def test_variant_separator_identity_refused():
    for bad in VARIANT:
        assert A.run_id_or_none(bad) is None, bad
        assert A.key_or_none(bad) is None, bad
        assert A.entries_or_empty([bad, "shell"]) == ["shell"], bad
        assert A.prompts_clean({bad: "x", "ok": "y"}) == {"ok": "y"}, bad
    assert A.entries_or_empty(
        ["docs/guide", "modern \u2022 calm", "caf\u00e9 \u2605",
         "read:docs", "llama3:8b", "alice@example.com",
         "mary-ann", "a_b", "a.b"]) == [
        "docs/guide", "modern \u2022 calm", "caf\u00e9 \u2605",
        "read:docs", "llama3:8b", "alice@example.com",
        "mary-ann", "a_b", "a.b"]
    assert A.key_or_none("docs/guide") == "docs/guide"


def test_pool_space_token_namespace_refused():
    for bad in ("teacher account:alice", "lead human\u5bc6alice",
                "team nu11", "team gl0bal_legacy"):
        assert A.pool_employee_key(bad) is None, bad
    assert A.pool_employee_key("Alice Smith") == "alice smith"
    assert A.pool_employee_key("alice@example.com") == \
        "alice@example.com"
    assert A.pool_employee_key("caf\u00e9") == "caf\u00e9"
    assert A.pool_employee_key("mary-ann") == "mary-ann"


def test_labelled_values_never_ride_record():
    assert A.clean_record(
        {"note": "my pin is 1234", "ok": 1}) == {"ok": 1}
    assert A.clean_record(
        {"a": {"note": "\u4fe1\u7528\u5206750", "ok": 1}}) == \
        {"a": {"ok": 1}}
    assert A.clean_record({"a": ["my pin is 1234", "hi"]}) == \
        {"a": [None, "hi"]}
    assert A.response_clean({"note": "my pin is 1234"}) == {}
    assert A.response_clean(["my pin is 1234", "hi"]) == [None, "hi"]
    assert A.clean_record(
        {"note": "bank account explained", "n": "token count 5",
         "m": "credit score explained"}) == {
        "note": "bank account explained", "n": "token count 5",
        "m": "credit score explained"}


def test_glued_labelled_text_and_outcome_leet():
    for bad in ("credit score750", "pin code1234"):
        assert A.bounded_text(bad) == "", bad
        assert A.goal_text_or_none(bad) is None, bad
    assert A.bounded_text("credit score explained") == \
        "credit score explained"
    assert A.bounded_text("token count 5") == "token count 5"
    assert A.bounded_text("version 1.2.3") == "version 1.2.3"
    assert A.outcome_judged("fa1led") == "failed"
    assert A.outcome_judged("cance11ed") == "cancelled"
    assert A.outcome_judged("garbage") == ""
