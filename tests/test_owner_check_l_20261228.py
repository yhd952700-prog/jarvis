"""Owner-check-l: separator namespace self-approval, Co/Cn/Me shadow
text, separator-split secrets, WhatsApp spelling identity, case
shadow approvers/subtree (docs/OWNER-CHECK-L-20261228.md)."""
from src.common.owner_value import (
    approvers_or_none, channel_sender_or_none, decider_allowed,
    owner_actor_or_empty, owner_label, owner_subtree, owner_warnings)

TOKEN = "A" * 24


def test_separator_namespace_self_approval():
    for requester in ("agent.alice", "agent-alice", "agent_alice",
                      "agent alice", "agent;alice", "agent@alice",
                      "agent%3Aalice", "agent::alice", "alice.",
                      "alice:ads", "space.alice", "human_alice"):
        assert decider_allowed(requester, "alice") is False, requester
    assert decider_allowed("mary-ann", "ann") is True
    assert decider_allowed("agent-alice", "bob") is True
    assert decider_allowed("alice", "bob") is True


def test_private_unassigned_enclosing_shadow_text():
    for text in ("alice\ue000", "alice\u0378", "alice\u20d0"):
        assert owner_actor_or_empty(text) == "", repr(text)
        assert owner_label(text) == "", repr(text)
        assert owner_warnings([text]) == [], repr(text)
    assert owner_actor_or_empty("café") == "café"
    assert owner_label("中文标签") == "中文标签"


def test_separator_split_secret():
    for text in ("s_k-" + TOKEN, "sk@-" + TOKEN, "sk#-" + TOKEN,
                 "sk+-" + TOKEN, "sk=-" + TOKEN, "sk~-" + TOKEN,
                 "sk_-" + TOKEN):
        assert owner_actor_or_empty(text) == "", text[:8]
    assert owner_actor_or_empty("docs/guide: intro") == "docs/guide: intro"


def test_whatsapp_spelling_identity():
    want = "whatsapp:+15551234567"
    for value in ("+1/555/123/4567", "tel:+15551234567",
                  "wa.me/15551234567", "whatsapp://15551234567",
                  "+1.555.123.4567"):
        assert channel_sender_or_none("whatsapp", value) == want, value


def test_case_shadow_approvers_subtree():
    assert approvers_or_none(["alice", "ALICE", "Alice"]) == frozenset({"alice"})
    assert approvers_or_none(["alice", "bob"]) == frozenset({"alice", "bob"})
    assert owner_subtree(["alice", "ALICE", "bob"]) == ("alice", "bob")
