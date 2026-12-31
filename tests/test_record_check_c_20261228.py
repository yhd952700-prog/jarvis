"""Record check c 2026-12-28: homoglyph/reserved/joiner/row shapes.

登记: docs/RECORD-CHECK-C-20261228.md
"""
from __future__ import annotations

import json


def _fw(s):
    return "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in s)


def test_homoglyph_and_reserved_token_refused():
    from src.common.record_value import record_id_or_none, record_kind_or_none

    # Cyrillic lookalikes are a second kind/id beside the real one.
    assert record_kind_or_none("sp\u0430ce_task") is None
    assert record_id_or_none("\u0430lice") is None
    # Reserved placeholders (incl. fullwidth) never pose as records.
    for bad in ("null", "none", "undefined", "n/a", _fw("null"),
                "NULL", "None"):
        assert record_kind_or_none(bad) is None, bad
        assert record_id_or_none(bad) is None, bad
    # Pure non-Latin / accented legit faces keep.
    assert record_kind_or_none("caf\u00e9") == "caf\u00e9"
    assert record_id_or_none("\u4e2d\u6587") == "\u4e2d\u6587"
    assert record_id_or_none(
        "\u041c\u043e\u0441\u043a\u0432\u0430") == \
        "\u041c\u043e\u0441\u043a\u0432\u0430"


def test_joiner_token_refused():
    from src.common.record_value import record_id_or_none, record_kind_or_none

    for bad in ("chat\u200d", "sp\u200d-abc", "sp-abc\u200c"):
        assert record_kind_or_none(bad) is None, repr(bad)
        assert record_id_or_none(bad) is None, repr(bad)
    assert record_kind_or_none("space_task") == "space_task"


def test_row_shadow_keys_dropped():
    from src.common.record_value import record_row_out

    # Homoglyph/filler/joiner spellings of a known field are that
    # field, never a second one beside it.
    out = record_row_out({"k\u0456nd": "chat", "kind": "real"})
    assert out == {"kind": "real"}
    out = record_row_out({"kind\u2800": "chat", "kind": "real"})
    assert out == {"kind": "real"}
    out = record_row_out({"kind\u200d": "chat"})
    assert out == {}
    # Shadow duplicate of an unknown key does not ride twice.
    out = record_row_out({"name": "a", _fw("name"): "b"})
    assert out == {"name": "a"}
    json.dumps(out)


def test_row_bounded_keys():
    from src.common.record_value import record_row_out

    # A megabyte key / secret-shaped key never rides the JSON face.
    assert record_row_out({"x" * 100000: "v"}) == {}
    assert record_row_out({"sk-" + "a" * 40: "v"}) == {}
    # Unbounded key count is bounded; known fields still read.
    row = {f"k{i}": "v" for i in range(5000)}
    row["kind"] = "chat"
    out = record_row_out(row)
    assert len(out) <= 128
    assert out["kind"] == "chat"
