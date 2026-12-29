"""Actor-check-d guard: variant/homoglyph/synonym-secret actors refuse."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_variant_punctuation_actor_never_rides():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    assert judged_actor_or_none("alice.bob") == "alice.bob"
    assert judged_actor_or_none("mary-ann") == "mary-ann"
    assert judged_actor_or_none("llama3:8b") == "llama3:8b"
    assert identity_text_or_empty("alice smith") == "alice smith"
    for bad in ("alice\u2022bob", "alice\u29c2bob", "agent\u2022alice",
                "agent\u2236alice", "alice\u2044bob", "alice\u29f5bob",
                "alice\u02f8bob", "alice\ua789bob", "alice\u2e31bob",
                "alice\u0589bob", "alice\u0964bob", "alice\u2237bob",
                "alice\\bob", "alice\u2022", "\u2022alice", "[alice]",
                "\u00abalice\u00bb", "subject:alice", "login:alice",
                "chief:alice", "human\u2022alice"):
        assert judged_actor_or_none(bad) is None, repr(bad)
        assert identity_text_or_empty(bad) == "", repr(bad)


def test_homoglyph_overlay_actor_never_rides():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    assert judged_actor_or_none("café") == "café"
    assert identity_text_or_empty("café") == "café"
    for bad in ("\u0251lice", "\u0261race", "\u1d00lice",
                "\u13cfl" "ice", "\u2c81lice", "\u0430lice",
                "a\u0336lice", "a\u0332lice", "a\u0305lice"):
        assert judged_actor_or_none(bad) is None, repr(bad)
        assert identity_text_or_empty(bad) == "", repr(bad)


def test_synonym_secret_identity_text_never_rides():
    from src.common.actor_value import identity_text_or_empty

    assert identity_text_or_empty("password manager") == \
        "password manager"
    assert identity_text_or_empty("token count is 3") == \
        "token count is 3"
    for bad in ("magic_link abc123XYZ9", "invite_code abc123XYZ9",
                "reset_code abc123XYZ9", "magic-link abc123XYZ9",
                "magic link abc123XYZ9", "p@ssword abc123XYZ9",
                "verification_code 123456"):
        assert identity_text_or_empty(bad) == "", repr(bad)
