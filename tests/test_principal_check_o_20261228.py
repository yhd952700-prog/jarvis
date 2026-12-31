"""Principal-check-o guards (2026-12-28).

Residual shapes probe-proven beside the bare principal while
catalog/owner/invite/delegate faces already refused them:
variant punctuation/slash/colon spellings (alice•bob,
alice⁄bob, agent∶alice), synonym secret labels with a value
(magic_link/reset_code/invite_code, hyphen/spaced spellings),
IPA/Coptic/Canadian lookalikes mixed into an ASCII name, and
combining overlay/strike/underline marks splitting one visual
name.  Ordinary names keep: alice smith, alice-bob, alice.bob,
llama3:8b, café, AT&T, alice@example.com, dotted system ids,
password manager, token count is 3, pure-script names.
human•alice is the human: namespace spelling, same identity.
"""
from src.common.principal_names import (
    normalize_principal, principal_or_none as p,
    reserved_principal_identity)


def test_variant_punctuation_refused():
    for bad in ("alice•bob", "alice·bob", "alice・bob",
                "alice―bob", "alice⸱bob", "alice։bob",
                "alice।bob", "alice∷bob", "alice‸bob",
                "alice⸺bob", "alice⸻bob"):
        assert p(bad) is None, bad
    assert p("alice smith") == "alice smith"
    assert p("alice-bob") == "alice-bob"
    assert p("alice.bob") == "alice.bob"


def test_variant_slash_colon_refused():
    for bad in ("alice⁄bob", "alice∕bob", "alice╱bob",
                "alice⧸bob", "alice⧵bob", "alice∖bob",
                "alice╲bob", "agent∶alice", "agent꞉alice",
                "agent˸alice", "agent⦂alice", "agent⧂alice"):
        assert p(bad) is None, bad
    assert p("llama3:8b") == "llama3:8b"
    assert p("alice@example.com") == "alice@example.com"


def test_variant_namespace_refused_human_same_identity():
    for bad in ("agent•alice", "subject•alice", "login•alice",
                "chief•alice", "owner•alice", "agent• alice",
                "agent ∶alice"):
        assert p(bad) is None, bad
        assert reserved_principal_identity(bad), bad
    assert normalize_principal("human•alice") == "alice"
    assert normalize_principal("human ∶ alice") == "alice"
    assert p("human•alice") == "alice"
    assert p("jarvis.local.heartbeat") == \
        "jarvis.local.heartbeat"


def test_synonym_secret_refused():
    for bad in ("magic_link abcdefgh12345678",
                "reset_code abcdefgh12345678",
                "invite_code abcdefgh12345678",
                "magic-link abcdefgh12345678",
                "magic link abcdefgh12345678"):
        assert p(bad) is None, bad
    assert p("password manager") == "password manager"
    assert p("token count is 3") == "token count is 3"
    assert p("alice smith") == "alice smith"


def test_lookalike_glyphs_mixed_ascii_refused():
    for bad in ("ɑlice", "ɡrace", "Ɩisa", "ɔscar", "əlice",
                "ʉser", "Ꮟlice", "ⲁlice", "ᐊlice"):
        assert p(bad) is None, bad
    assert p("café") == "café"
    assert p("Москва") == "Москва"
    assert p("中文名") == "中文名"
    assert p("AT&T") == "AT&T"


def test_combining_overlay_refused():
    for bad in ("a̵lice", "a̶lice", "a̷lice", "a̸lice",
                "a̲lice", "a̳lice", "a̅lice", "a̿lice"):
        assert p(bad) is None, bad
    assert p("café") == "café"
