"""Owner-check-p guards: leet/synonym-namespace/non-ASCII-separator
self-approval, shadow Hughes spellings, labelled PII text,
channel link spellings, leet migration, warning shadow dedup
(probe-proven 2026-12-28)."""
from src.common.owner_value import (
    approvers_or_none, channel_sender_or_none, decider_allowed,
    is_human_principal, owner_actor_or_empty, owner_label,
    owner_source_is_migration, owner_subtree, owner_warnings)


def test_leet_synonym_namespace_self_approval():
    for approver in ("4lice", "a11ce", "account:alice",
                     "identity:alice", "person:alice",
                     "operator:alice", "contact:alice",
                     "sender:alice", "author:alice",
                     "creator:alice", "approver:alice",
                     "reviewer:alice", "manager:alice",
                     "ai:alice", "model:alice",
                     "human\u5bc6alice", "role\U0001f600alice"):
        assert decider_allowed("alice", approver) is False, approver
    for requester in ("4lice", "account:alice", "human\u5bc6alice"):
        assert decider_allowed(requester, "alice") is False, requester
    # Distinct people stay distinct.
    assert decider_allowed("mary-ann", "ann") is True
    assert decider_allowed("alice smith", "alice") is True
    assert decider_allowed("alice", "bob") is True
    assert decider_allowed("alice\u5bc6bob", "alice") is True


def test_approver_subtree_leet_dedup():
    assert approvers_or_none(["alice", "4lice", "bob"]) == {
        "alice", "bob"}
    assert approvers_or_none(["alice", "account:alice"]) == {"alice"}
    assert owner_subtree(["alice", "4lice", "bob"]) == ("alice", "bob")
    assert owner_subtree(
        ["alice", "human\u5bc6alice", "bob"]) == ("alice", "bob")


def test_shadow_hughes_spellings_p():
    for value in ("hugh3s", "0wner", "hum4n", "person:hughes",
                  "operator:hughes", "account:hughes",
                  "identity:hughes", "contact:hughes",
                  "sender:hughes", "author:hughes",
                  "human\u5bc6hughes", "hughes\u5bc6"):
        assert is_human_principal(value) is True, repr(value)
    # A bot named hughes is still not the human.
    assert is_human_principal("agent:hughes") is False
    assert is_human_principal("ai:hughes") is False
    assert is_human_principal("alice") is False


def test_labelled_pii_text():
    for value in ("\u8eab\u4efd\u8bc1\u53f7-110101199001011234",
                  "voter id ABC123456", "credit score 750",
                  "\u53d6\u4ef6\u7801-123456", "alarm_code 1234"):
        assert owner_actor_or_empty(value) == "", value
        assert owner_label(value) == "", value
        assert owner_warnings([value]) == [], value
    assert owner_actor_or_empty("password manager") == "password manager"
    assert owner_actor_or_empty("token count is 3") == "token count is 3"
    assert owner_actor_or_empty(
        "credit score explained") == "credit score explained"


def test_channel_link_spellings_p():
    for value in ("telegram://resolve?domain=alice",
                  "https://t.me/s/alice", "alice\u2022", "[alice]"):
        assert channel_sender_or_none("telegram", value) == "alice", value
    for value in ("hum4n", "nu11", "global_1egacy", "t.me/+AbCdEf123"):
        assert channel_sender_or_none("telegram", value) is None, value
    assert channel_sender_or_none(
        "whatsapp",
        "https://api.whatsapp.com/send/?phone=15551234567",
    ) == "whatsapp:+15551234567"
    assert channel_sender_or_none(
        "whatsapp", "15551234567@newsletter") is None


def test_leet_migration_and_warning_dedup():
    for value in ("migr4tion", "migr\u5bc6ation"):
        assert owner_source_is_migration(value) is True, repr(value)
    assert owner_source_is_migration("first_registration") is False
    assert owner_warnings(["[warning] note", "warning note"]) == [
        "[warning] note"]
    assert owner_warnings(["warn1ng note", "warning note"]) == [
        "warn1ng note"]
    assert owner_warnings(["warning\u2022note", "warning note"]) == [
        "warning\u2022note"]
    assert owner_warnings(["alpha", "beta"]) == ["alpha", "beta"]
