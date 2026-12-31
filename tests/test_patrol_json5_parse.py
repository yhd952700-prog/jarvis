"""Patrol takeover101: json5 config parse single-exit guard."""
from src.common.json5_parse import parse_json5


def test_comments_unquoted_trailing_comma():
    assert parse_json5("{a: 1, /*c*/ b: [1, 2,], c: 'x'}") == {
        "a": 1, "b": [1, 2], "c": "x"}
    assert parse_json5('// line\n{"k": .5}') == {"k": 0.5}


def test_garbage_fail_closed():
    assert parse_json5(None) is None
    assert parse_json5(123) is None
    assert parse_json5(True) is None
    assert parse_json5(b"{a: 1}") is None
    assert parse_json5("") is None
    assert parse_json5("{a:}") is None
    assert parse_json5("x" * 10) is None


def test_non_finite_rejected():
    assert parse_json5("{a: Infinity}") is None
    assert parse_json5("[NaN]") is None
    assert parse_json5("{a: [1, -Infinity]}") is None
