"""owner-check-h guards: shadow/invisible/consistency residuals."""
from types import SimpleNamespace as NS

from src.common.owner_value import (
    approvers_or_none, channel_sender_or_none, decider_allowed,
    owner_actor_or_empty, owner_label, owner_principal_or_none,
    owner_subtree, owner_warnings)
from src.common.principal_names import normalize_principal, principal_or_none
from src.gateway.owner import describe_owner_origin

TOK = "A" * 24


def test_principal_shadow_identity_one_owner():
    assert principal_or_none("alice\u00a0smith") == "alice smith"
    assert principal_or_none("alice\u3000smith") == "alice smith"
    assert principal_or_none("alice  smith") == "alice smith"
    assert normalize_principal("human\u00a0:alice") == "alice"
    assert approvers_or_none(
        ["alice smith", "alice\u00a0smith"]) == frozenset({"alice smith"})
    assert owner_subtree(
        ["alice smith", "alice\u00a0smith", "alice  smith"]) == ("alice smith",)
    # Self-approval through a shadow spelling never decides.
    assert decider_allowed("alice smith", "alice\u00a0smith") is False


def test_principal_reserved_and_invisible_rejected():
    for bad in ("ｒｏｌｅ：admin", "ｐｒｉｎｃｉｐａｌ：alice",
                "＿＿unassigned＿＿", "global_legacy", "role :admin",
                "alice\ufdd0", "alice\ufffe", "\u0301\u0302", "!!!",
                "\u200d", f"sk- {TOK}", f"sk-\u00a0{TOK}",
                "sk-\u0301" + TOK):
        assert principal_or_none(bad) is None, repr(bad)
        assert owner_principal_or_none(bad) is None, repr(bad)


def test_owner_text_secret_and_invisible_never_rides():
    for text in (f"sk-{TOK}", f"reason sk- {TOK}", f"sk-\u00a0{TOK}"):
        assert owner_actor_or_empty(text) == "", repr(text)
        assert owner_label(text) == "", repr(text)
        assert owner_warnings([text]) == [], repr(text)
    assert owner_actor_or_empty("hi\u202ethere") == ""
    assert owner_actor_or_empty("hi\ufdd0there") == ""
    assert owner_actor_or_empty("\u0301") == ""
    assert owner_warnings(
        ["alice smith", "alice\u00a0smith", "alice  smith"]) == ["alice smith"]


def test_channel_sender_canonical_digits():
    assert channel_sender_or_none(
        "whatsapp", "+８５２９８７１８４２１") == "whatsapp:+85298718421"
    assert channel_sender_or_none(
        "whatsapp", "+٨٥٢٩٨٧١٨٤٢١") == "whatsapp:+85298718421"
    assert channel_sender_or_none("whatsapp", "+085298718421") is None
    assert channel_sender_or_none("telegram", "0012345") == "12345"
    assert channel_sender_or_none("telegram", "000") is None
    assert channel_sender_or_none("telegram", 12345) == "12345"


def test_owner_origin_shadow_source_and_fake_created():
    def manager(source, created):
        return NS(
            account_nodes=lambda: {"alice": object()},
            account_root=lambda: NS(
                principal="alice", source=source, created_at=created),
            describe_identity_namespaces=lambda: {
                "account_warnings": [f"sk- {TOK}", "fine"]})
    out = describe_owner_origin(manager("migration\u200b", "9999-01-01T00:00:00Z"))
    assert out["origin"] == "legacy_migration"
    assert out["owner_created_at"] is None
    assert out["migration_notes"] == ["fine"]
    out = describe_owner_origin(manager("ｍｉｇｒａｔｉｏｎ", "banana"))
    assert out["origin"] == "legacy_migration"
    assert out["owner_created_at"] is None
    out = describe_owner_origin(
        manager("first", "2026-12-01T10:00:00+00:00"))
    assert out["origin"] == "first_registration"
    assert out["owner_created_at"] == "2026-12-01T10:00:00+00:00"


def test_legit_owner_shapes_preserved():
    assert principal_or_none("cafe\u0301") == "café"
    assert principal_or_none("alice smith") == "alice smith"
    assert principal_or_none("می\u200cخواهم") == "می\u200cخواهم"
    assert owner_actor_or_empty("café reason") == "café reason"
    assert owner_label("migration", 64) == "migration"
    assert channel_sender_or_none(
        "whatsapp", "+852 9871 8421") == "whatsapp:+85298718421"
    assert channel_sender_or_none("telegram", "alice_1") == "alice_1"
    assert decider_allowed("alice", "hughes") is True
