"""Owner-check-k: namespace/separator self-approval, channel shadow
senders, separator-split secrets, shadow warnings (2026-12-28)."""
from src.common.owner_value import (
    channel_sender_or_none, decider_allowed, owner_actor_or_empty,
    owner_label, owner_source_is_migration, owner_warnings)


def test_separator_and_extended_namespace_self_approval():
    for requester in ("agent/alice", "human|alice", "human∕alice",
                      "space:alice", "company:alice", "system:alice",
                      "admin:alice", "ceo:alice", "jarvis:alice",
                      "session:alice", "agent:human/alice"):
        assert decider_allowed(requester, "alice") is False, requester
    for approver in ("space:alice", "agent/alice", "system:alice"):
        assert decider_allowed("alice", approver) is False, approver
    assert decider_allowed("alice", "bob") is True
    assert decider_allowed("human", "owner") is True


def test_channel_shadow_senders_one_identity():
    assert channel_sender_or_none("telegram", "@Alice") == "alice"
    assert channel_sender_or_none("telegram", "ALICE") == "alice"
    assert channel_sender_or_none("telegram", "global_legacy") is None
    assert channel_sender_or_none("telegram", "１２３４５") == "12345"
    assert channel_sender_or_none("telegram", "+12345") == "12345"
    assert channel_sender_or_none(
        "whatsapp", "+1.555.123.4567") == "whatsapp:+15551234567"
    assert channel_sender_or_none(
        "whatsapp", "0015551234567") == "whatsapp:+15551234567"
    assert channel_sender_or_none("whatsapp", "+08521234567") is None


def test_separator_split_secret_owner_face():
    for text in ("s.k-" + "A" * 24, "sk·-" + "A" * 24,
                 "ghp/." + "A" * 36):
        assert owner_label(text) == "", text
        assert owner_actor_or_empty(text) == "", text
    assert owner_label("docs/guide: intro") == "docs/guide: intro"


def test_shadow_warnings_and_filler_actor():
    assert owner_warnings(
        ["migration done", "ｍigration done", "mіgration done"]) == [
        "migration done"]
    assert owner_actor_or_empty("\u2800\u3164") == ""
    assert owner_actor_or_empty("alice") == "alice"


def test_migration_separator_spelling():
    for value in ("migration:", "mig.ration", "mig/ration"):
        assert owner_source_is_migration(value) is True, value
    assert owner_source_is_migration("first_registration") is False
