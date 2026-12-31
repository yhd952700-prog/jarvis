"""cost-check-h: namespace/Windows-alias/private-use labels."""
from src.common.cost_value import (
    cost_label_or_none, cost_policy_name_or_none,
    cost_provider_label)


def test_namespace_prefix_second_identity_refused():
    for bad in ("agent:alice", "bot:alice", "space:ops",
                "owner:alice", "system:alice", "human/alice",
                "human|alice", "agent：alice", "ａｇｅｎｔ:alice",
                "ceo:alice", "team:alpha"):
        assert cost_label_or_none(bad, 128) is None, bad
        assert cost_policy_name_or_none(bad) is None, bad
    assert cost_provider_label("agent:openai") == ""


def test_windows_device_and_trailing_dot_refused():
    for bad in ("CON", "con.txt", "nul", "COM1", "lpt9.log",
                "aux", "prn", "alice.", "alice..."):
        assert cost_label_or_none(bad, 128) is None, bad
    assert cost_provider_label("CON") == ""


def test_private_use_unassigned_refused():
    assert cost_label_or_none("alice\ue000", 128) is None
    assert cost_label_or_none("alice\u0378", 128) is None


def test_legit_labels_kept():
    for good in ("llama3:8b", "gpt-4.1", "café", "中文预算",
                 "null corp", "marketing emails", "console",
                 "auxiliary", "CON corp", "openai/gpt-4"):
        assert cost_label_or_none(good, 128) == good, good


def test_suggestion_title_free_text_kept():
    class S:
        title = "Agent: cut spend"
        description = "do it"
        estimated_savings = 1.0
        category = "api_calls"
        priority = "low"
        action_items = []
    # savings judgement needs TS core; in sparse tree it may
    # fail closed -- title alone must not be the refusal when
    # core present. Assert label face directly instead.
    assert cost_label_or_none(S.title, 200, identity=False) \
        == "Agent: cut spend"
