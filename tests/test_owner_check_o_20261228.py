"""Owner-check-o guards: variant/QP/synonym namespace self-approval,
shadow Hughes spellings, channel link spellings, synonym secret
text, encoded migration/stamp (probe-proven 2026-12-28)."""
from src.common.owner_value import (
    approvers_or_none, channel_sender_or_none, decider_allowed,
    is_human_principal, owner_actor_or_empty, owner_created_at,
    owner_label, owner_source_is_migration, owner_subtree,
    owner_warnings)


def test_variant_namespace_self_approval():
    for approver in ("agent•alice", "agent⦂alice", "agent˸alice",
                     "agent꞉alice", "human•alice", "alice˸ads"):
        assert decider_allowed("alice", approver) is False, approver
    for requester in ("agent•alice", "subject:alice", "login:alice",
                      "chief:alice", "guest:alice", "viewer:alice",
                      "«alice»", "=61lice", "alice•", "alice˸ads"):
        assert decider_allowed(requester, "alice") is False, requester
    # Distinct people stay distinct.
    assert decider_allowed("mary-ann", "ann") is True
    assert decider_allowed("alice smith", "alice") is True
    assert decider_allowed("alice", "bob") is True


def test_approver_subtree_variant_dedup():
    # principal-check-o: agent•alice is agent:alice spelled
    # otherwise, refused at the base authority like the colon
    # spelling; stored-row subtree dedup below still folds it.
    assert approvers_or_none(["alice", "agent•alice"]) is None
    assert owner_subtree(["alice", "agent•alice", "bob"]) == ("alice", "bob")


def test_shadow_hughes_spellings():
    for value in ("«hughes»", "=68ughes", "hughes•", "hughes⦂",
                  "subject:hughes", "login:hughes", "chief:hughes",
                  "owner•", "hughes⁄"):
        assert is_human_principal(value) is True, repr(value)
    # A bot named hughes is still not the human.
    assert is_human_principal("agent:hughes") is False
    assert is_human_principal("alice") is False
    assert is_human_principal("hughes smith") is False


def test_channel_link_spellings():
    for value in ("https://www.telegram.me/alice", "www.telegram.me/alice",
                  "telegram.dog/alice", "https://telegram.dog/alice",
                  "=61lice"):
        assert channel_sender_or_none("telegram", value) == "alice", value
    for value in ("https://wa.me/15551234567?text=hi",
                  "wa.me/%2B15551234567",
                  "15551234567:5:6@s.whatsapp.net"):
        assert channel_sender_or_none(
            "whatsapp", value) == "whatsapp:+15551234567", value
    assert channel_sender_or_none("telegram", "@alice") == "alice"
    assert channel_sender_or_none(
        "whatsapp", "+15551234567") == "whatsapp:+15551234567"


def test_synonym_secret_text():
    for value in ("magic_link abc12345", "invite_code abc12345",
                  "reset_code abc12345"):
        assert owner_actor_or_empty(value) == "", value
        assert owner_label(value) == "", value
        assert owner_warnings([value]) == [], value
    assert owner_actor_or_empty("password manager") == "password manager"
    assert owner_actor_or_empty("token count is 3") == "token count is 3"


def test_encoded_migration_and_stamp():
    for value in ("migr=61tion", "«migration»", "migra•tion",
                  "migration•", "migra⦂tion"):
        assert owner_source_is_migration(value) is True, repr(value)
    assert owner_source_is_migration("first_registration") is False
    assert owner_created_at(
        "2026&#45;12&#45;28T00:00:00Z") == "2026-12-28T00:00:00+00:00"
    assert owner_created_at(
        "=32=30=32=36-12-28T00:00:00Z") == "2026-12-28T00:00:00+00:00"
    assert owner_created_at("banana") is None
