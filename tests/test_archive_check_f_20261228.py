"""archive-check-f: variant/wrapped/overlay member second
identities, synonym/leet sensitive marker keys, leet shadow
duplicate marker keys, labelled PII member names."""
import json

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_patterns_or_none,
    package_marker_or_none,
)


def test_variant_wrapped_overlay_member_refused():
    for name in ("alice\u2022bob.txt", "[alice].txt",
                 "\u00abalice\u00bb.txt", "a\u0336lice.txt",
                 "human\u2022alice.txt", "src/[a].txt",
                 "src/a\u2022.txt"):
        assert archive_relpath_or_none(name) is None, name
    for name in ("alice.txt", "mary-ann.txt", "caf\u00e9.txt",
                 "alice.bob.txt", "src/a.txt"):
        assert archive_relpath_or_none(name) == name


def test_variant_wrapped_overlay_pattern_refused():
    for pat in ("alice\u2022bob/**", "[alice]/**",
                "a\u0336lice/**"):
        assert judged_archive_patterns_or_none([pat]) is None, pat
    assert judged_archive_patterns_or_none(["src/**"]) == ("src/**",)


def test_synonym_leet_sensitive_marker_key_refused():
    for key in ("magic_link", "invite_code", "reset_code",
                "verification_code", "p@ssword", "passw0rd",
                "s3cret", "t0ken"):
        raw = json.dumps({key: "x"}).encode()
        assert package_marker_or_none(raw) is None, key
    for key in ("author", "token_count", "country_code"):
        raw = json.dumps({key: "x"}).encode()
        assert package_marker_or_none(raw) == {key: "x"}


def test_leet_shadow_duplicate_marker_key_refused():
    assert package_marker_or_none(
        b'{"author":"a","4uthor":"b"}') is None
    assert package_marker_or_none(
        b'{"version":"1","v3rsion":"2"}') is None
    assert package_marker_or_none(
        b'{"author":"a","name":"b"}') == {"author": "a",
                                           "name": "b"}


def test_labelled_pii_member_name_refused():
    name = "src/\u8eab\u4efd\u8bc1\u53f7-110101199001011234.txt"
    assert archive_relpath_or_none(name) is None
    assert archive_relpath_or_none("src/notes.txt") == "src/notes.txt"
