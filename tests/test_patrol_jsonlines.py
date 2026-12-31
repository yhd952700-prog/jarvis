"""Patrol takeover79 guard: jsonlines single exit."""
from src.common.jsonl_codec import dump_jsonl, parse_jsonl


def test_jsonl_roundtrip_real():
    rows = [{"a": 1}, {"b": [2, 3]}, "s", 4, True]
    text = dump_jsonl(rows)
    assert text is not None
    assert text.endswith("\n")
    assert parse_jsonl(text) == rows
    assert parse_jsonl("") == []
    assert dump_jsonl([]) == ""


def test_jsonl_fail_closed():
    assert parse_jsonl('{"a":1}\nnotjson\n') is None
    assert parse_jsonl("\n\n") is None  # blank lines raise upstream
    assert parse_jsonl("null\n") is None  # top-level null raises upstream
    assert parse_jsonl(None) is None
    assert dump_jsonl([None]) is None  # would be unreadable
    assert dump_jsonl([{"x": object()}]) is None
    assert dump_jsonl([float("nan")]) is None
    assert dump_jsonl("ab") is None
