"""archive-check-h: pipe/box variant separators and remaining
CJK wraps were second member/pattern identities, variant/
wrapped spellings rode marker values/keys, dotted shadow
duplicate marker key coexisted."""
import json

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_patterns_or_none,
    judged_archive_roots_or_none,
    package_marker_or_none,
)


def test_pipe_box_variant_member_pattern_refused():
    for name in ("src/alice\u00a6bob.txt",
                 "src/alice\u2016bob.txt",
                 "src/alice\u2502bob.txt",
                 "src/alice\u2503bob.txt",
                 "src/alice\u2758bob.txt"):
        assert archive_relpath_or_none(name) is None, name
    assert judged_archive_patterns_or_none(
        ["src/alice\u2502bob/**"]) is None
    for name in ("src/alice bob.txt", "src/Alice Smith.txt",
                 "src/modern \u2022 calm.txt",
                 "src/token count 5.txt"):
        assert archive_relpath_or_none(name) == name


def test_remaining_cjk_wrap_member_pattern_root_refused():
    for name in ("src/\u300aalice\u300b.txt",
                 "src/\u3016alice\u3017.txt",
                 "src/\u3018alice\u3019.txt",
                 "src/\u301aalice\u301b.txt"):
        assert archive_relpath_or_none(name) is None, name
    assert judged_archive_patterns_or_none(
        ["src/\u300aalice\u300b/**"]) is None
    assert judged_archive_roots_or_none(
        ["src/alice", "src/\u300aalice\u300b"]) is None
    assert archive_relpath_or_none("src/alice.txt") == "src/alice.txt"


def test_marker_variant_wrapped_value_key_refused():
    for value in ("alice\u2022bob", "alice\u00b7bob",
                  "alice\u2044bob", "alice\u2502bob",
                  "\u300aalice\u300b", "\u3010alice\u3011",
                  "\u3016alice\u3017"):
        raw = json.dumps({"note": value}).encode()
        assert package_marker_or_none(raw) is None, value
    raw = json.dumps({"alice\u2022bob": "x"}).encode()
    assert package_marker_or_none(raw) is None
    for value in ("Alice Smith", "a | b", "modern \u2022 calm",
                  "token count 5", "bank account explained",
                  "alice@example.com"):
        raw = json.dumps({"note": value}).encode()
        assert package_marker_or_none(raw) == {"note": value}


def test_marker_dotted_shadow_duplicate_key_refused():
    raw = json.dumps({"author": "a", "a.uthor": "b"}).encode()
    assert package_marker_or_none(raw) is None
    assert package_marker_or_none(
        b'{"author":"a","name":"b","token_count":3}') == {
            "author": "a", "name": "b", "token_count": 3}
