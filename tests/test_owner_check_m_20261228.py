"""Owner-check-m: wrapped/entity/ADS self-approval, punctuation and
encoded split secrets, channel JID/link spellings, wrapped migration
origin, shadow-digit/lowercase stamps, shadow human principal
(docs/OWNER-CHECK-M-20261228.md)."""
from src.common.owner_value import (
    channel_sender_or_none, decider_allowed, is_human_principal,
    owner_actor_or_empty, owner_created_at, owner_label,
    owner_source_is_migration, owner_warnings)

TOKEN = "1234567890abcdef"


def test_wrapped_entity_ads_self_approval():
    for requester in ("(alice)", "[alice]", "{alice}", "'alice'",
                      "<alice>", "&#97;lice", "%61lice",
                      "alice:ads.txt", "alice:$data.txt",
                      "agent&#58;alice", "agent%253Aalice",
                      "(agent:alice)", "[agent:alice]",
                      "alice,", "alice!", "*alice*"):
        assert decider_allowed(requester, "alice") is False, requester
    assert decider_allowed("mary-ann", "ann") is True
    assert decider_allowed("alice smith", "alice") is True
    assert decider_allowed("alice", "bob") is True


def test_punctuation_encoded_split_secret():
    for text in ("s,k-" + TOKEN, "sk;-" + TOKEN, "s(k-" + TOKEN,
                 "sk)-" + TOKEN, "ghp," + TOKEN, "s[k-" + TOKEN,
                 "s{k-" + TOKEN, "s<k-" + TOKEN, "s'k-" + TOKEN,
                 's"k-' + TOKEN, "s`k-" + TOKEN, "s!k-" + TOKEN,
                 "s?k-" + TOKEN, "s*k-" + TOKEN, "s&k-" + TOKEN,
                 "s^k-" + TOKEN, "s$k-" + TOKEN,
                 "&#115;k-" + TOKEN, "%73k-" + TOKEN):
        assert owner_actor_or_empty(text) == "", text[:8]
        assert owner_label(text) == "", text[:8]
        assert owner_warnings([text]) == [], text[:8]
    assert owner_actor_or_empty("docs/guide: intro") == "docs/guide: intro"
    assert owner_actor_or_empty("rock & roll") == "rock & roll"
    assert owner_actor_or_empty("100% coverage") == "100% coverage"


def test_channel_jid_link_spellings():
    want = "whatsapp:+15551234567"
    for value in ("15551234567@c.us", "15551234567@s.whatsapp.net",
                  "https://wa.me/15551234567",
                  "whatsapp://send?phone=15551234567"):
        assert channel_sender_or_none("whatsapp", value) == want, value
    assert channel_sender_or_none("telegram", "ａｌｉｃｅ") == "alice"
    assert channel_sender_or_none("telegram", "t.me/alice") == "alice"
    assert channel_sender_or_none("telegram", "https://t.me/Alice") == "alice"
    assert channel_sender_or_none("telegram", "owner") is None
    assert channel_sender_or_none("whatsapp", "123@c.us") is None


def test_wrapped_encoded_migration_origin():
    for value in ("(migration)", "[migration]", "migr&#97;tion",
                  "migr%61tion", "migration;", "migration,",
                  "mig;ration", "mig,ration"):
        assert owner_source_is_migration(value) is True, value
    assert owner_source_is_migration("migration-guide") is False
    assert owner_source_is_migration("first_registration") is False


def test_shadow_stamp_spellings():
    want = "2026-12-28T10:00:00+00:00"
    assert owner_created_at("2026-12-28t10:00:00z") == want
    assert owner_created_at("２０２６-12-28T10:00:00Z") == want
    assert owner_created_at("banana") is None
    assert owner_created_at("9999-12-28T10:00:00Z") is None


def test_shadow_human_principal():
    for value in ("hughes", "ｈｕｇｈｅｓ", "hughes\u200b",
                  "(owner)", "owner.", "human:owner"):
        assert is_human_principal(value) is True, repr(value)
    assert is_human_principal("alice") is False
    assert is_human_principal("hughes smith") is False
