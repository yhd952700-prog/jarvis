"""Principal-check-n guards (2026-12-28).

Residual shapes probe-proven beside the bare principal while
agent/space/invite/owner faces already refused them: entity
spellings without the semicolon, injection separators, unicode
dot/hyphen spellings, quoted-printable identity, small-caps /
regional / Cherokee / Lisu lookalikes mixed into an ASCII name,
and role/actor namespace synonyms (chief:/viewer:/...).
Ordinary names keep: AT&T, fish & chips, cafe, llama3:8b,
humanity:alice, alice smith, o'brien, alice-bob, star names,
alice.bob and dotted system ids.
"""
from src.common.principal_names import principal_or_none as p


def test_entity_without_semicolon_refused():
    for bad in ("alice&ampbob", "alice&copybob", "&#97lice",
                "&#x61lice", "alice&ampl"):
        assert p(bad) is None, bad
    assert p("AT&T") == "AT&T"
    assert p("fish & chips") == "fish & chips"


def test_injection_separators_refused():
    for bad in ("alice;bob", "alice|bob", "alice,bob",
                "alice?bob", "alice#bob"):
        assert p(bad) is None, bad
    assert p("alice smith") == "alice smith"
    assert p("o'brien") == "o'brien"


def test_unicode_dot_hyphen_refused():
    for bad in ("alice\u3002bob", "alice\u2010bob",
                "alice\u2011bob", "alice\u2013bob",
                "alice\u2014bob"):
        assert p(bad) is None, bad
    assert p("alice.bob") == "alice.bob"
    assert p("alice-bob") == "alice-bob"


def test_quoted_printable_identity_refused():
    assert p("alice=20bob") is None
    assert p("=61lice") is None


def test_lookalike_glyphs_mixed_ascii_refused():
    for bad in ("\u1d00lice", "\U0001f1e6lice", "\u13aalice",
                "\ua4ee" + "lice"):
        assert p(bad) is None, bad
    assert p("caf\u00e9") == "caf\u00e9"


def test_namespace_synonyms_refused():
    for bad in ("subject:alice", "login:alice",
                "chief:alice", "guest:alice",
                "viewer:alice", "assistant:alice",
                "chief.alice", "chief;alice"):
        assert p(bad) is None, bad
    assert p("humanity:alice") == "humanity:alice"
    assert p("llama3:8b") == "llama3:8b"
    assert p("jarvis.local.heartbeat") == "jarvis.local.heartbeat"
