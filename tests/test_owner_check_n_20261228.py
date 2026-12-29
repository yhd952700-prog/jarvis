"""Owner-check-n: ideographic/unicode-hyphen/legacy-entity/escape
self-approval, encoded human principal, quoted-printable secret,
filler actor text, garbage-prefix subtree/warnings, channel link
and device-JID spellings, escape/hyphen migration origin
(docs/OWNER-CHECK-N-20261228.md)."""
from src.common.owner_value import (
    channel_sender_or_none, decider_allowed, is_human_principal,
    owner_actor_or_empty, owner_label, owner_source_is_migration,
    owner_subtree, owner_warnings)

TOKEN = "A" * 24


def test_ideographic_hyphen_escape_self_approval():
    for requester in ("alice\u3002", "agent\u3002alice",
                      "agent\u2236alice", "alice\u2010",
                      "agent\u2010alice", "alice&copy",
                      "alice\u00a9", "alice\u00b7",
                      "agent\u30fbalice",
                      "agent\\u003aalice", "alice\\u002e"):
        assert decider_allowed(requester, "alice") is False, repr(requester)
    assert decider_allowed("mary-ann", "ann") is True
    assert decider_allowed("alice smith", "alice") is True
    assert decider_allowed("alice", "bob") is True


def test_encoded_human_principal():
    for value in ("&#104;ughes", "%68ughes", "\\u0068ughes",
                  "hughes\u3002", "hughes\u00a9"):
        assert is_human_principal(value) is True, repr(value)
    assert is_human_principal("alice") is False
    assert is_human_principal("hughes smith") is False


def test_quoted_printable_secret_and_filler_actor():
    for text in ("=73k-" + TOKEN, "=73=6b-" + TOKEN):
        assert owner_actor_or_empty(text) == "", text[:8]
        assert owner_label(text) == "", text[:8]
        assert owner_warnings([text]) == [], text[:8]
    for text in ("hello\u3164world", "hello\u2800world",
                 "hello\ufffcworld"):
        assert owner_actor_or_empty(text) == "", repr(text)
    assert owner_actor_or_empty("rock & roll") == "rock & roll"
    assert owner_actor_or_empty("100% coverage") == "100% coverage"
    assert owner_actor_or_empty("caf\u00e9 note") == "caf\u00e9 note"


def test_garbage_prefix_hides_nothing():
    assert owner_subtree([123] * 10000 + ["alice"]) == ("alice",)
    assert owner_warnings([123] * 10000 + ["real warning"]) == [
        "real warning"]


def test_channel_link_device_spellings():
    for value in ("https://telegram.me/Alice", "telegram.me/alice",
                  "tg://resolve?domain=Alice", "www.t.me/alice",
                  "t.me/alice?start=x", "t.me/alice/", "@alice/",
                  "&#97;lice", "%61lice"):
        assert channel_sender_or_none("telegram", value) == "alice", value
    assert channel_sender_or_none("telegram", "owner") is None
    want = "whatsapp:+15551234567"
    for value in ("15551234567:5@s.whatsapp.net",
                  "15551234567:5@c.us",
                  "https://api.whatsapp.com/send?phone=15551234567",
                  "whatsapp://send?phone=%2B15551234567"):
        assert channel_sender_or_none("whatsapp", value) == want, value
    assert channel_sender_or_none(
        "whatsapp", "120363@g.us") is None
    assert channel_sender_or_none(
        "whatsapp", "15551234567@lid") is None


def test_escape_hyphen_migration_origin():
    for value in ("migr\\u0061tion", "mig\u2010ration",
                  "migration\u3002"):
        assert owner_source_is_migration(value) is True, repr(value)
    assert owner_source_is_migration("first_registration") is False
