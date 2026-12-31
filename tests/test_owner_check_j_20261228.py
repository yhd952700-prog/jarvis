"""Owner-check-j guards: shadow requester, separator secrets, channel
placeholder/shadow senders, migration shadow spelling."""
from src.common.owner_value import (
    channel_sender_or_none, decider_allowed, owner_actor_or_empty,
    owner_label, owner_source_is_migration, owner_warnings)

SECRET = "sk-" + "A" * 40


def test_shadow_requester_cannot_self_approve():
    # Cyrillic lookalike / joiner-suffixed requester is the same
    # person as the approver for self-approval purposes.
    assert not decider_allowed("\u0430lice", "alice")
    assert not decider_allowed("alice\u200d", "alice")
    assert not decider_allowed("alice\u2800", "alice")
    assert decider_allowed("alice", "bob")
    assert decider_allowed("owner", "owner")


def test_separator_split_secret_never_rides_owner_face():
    for sep in ("/", "|", ":"):
        split = SECRET[:3] + sep + SECRET[3:]
        assert owner_actor_or_empty(split) == ""
        assert owner_label(split) == ""
        assert owner_warnings([split]) == []
    assert owner_actor_or_empty("alice approved") == "alice approved"


def test_telegram_placeholder_and_shadow_senders_refused():
    for bad in ("null", "none", "undefined", "owner", "human",
                "-0", "123-45"):
        assert channel_sender_or_none("telegram", bad) is None, bad
    # @-prefixed and bare username are one sender identity.
    assert channel_sender_or_none("telegram", "@alice") == "alice"
    assert channel_sender_or_none("telegram", "alice") == "alice"
    assert channel_sender_or_none("telegram", -100123) == "-100123"
    assert channel_sender_or_none("telegram", "-100123") == "-100123"
    assert channel_sender_or_none("telegram", "-00123") == "-123"


def test_channel_shadow_spellings_canonical():
    assert channel_sender_or_none("\uff54elegram", "12345") == "12345"
    assert channel_sender_or_none(
        "whatsapp", "\uff0b85298718421") == "whatsapp:+85298718421"
    assert channel_sender_or_none(
        "whatsapp",
        "whatsapp\uff1a+85298718421") == "whatsapp:+85298718421"


def test_migration_shadow_spelling_reads_migration():
    for spelling in ("m\u0456gration", "mig ration", "mig-ration",
                     "migration\u2800"):
        assert owner_source_is_migration(spelling), repr(spelling)
    assert not owner_source_is_migration("first_registration")
