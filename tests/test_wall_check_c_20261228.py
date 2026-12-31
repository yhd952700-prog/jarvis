"""Wall check c 2026-12-28: reserved/homoglyph/joiner/filler
identities and unbounded read-face key scan.

登记: docs/WALL-CHECK-C-20261228.md
"""
from __future__ import annotations

import time


def test_wall_person_reserved_homoglyph_shadow():
    from src.common.wall_value import wall_person_or_none

    for bad in ("null", "none", "undefined", "n/a",
                "ｎｏｎｅ", "NULL", "human:alice", "agent:alice",
                "bot:alice", "user:alice", "owner:alice",
                "аlice", "alice\u20d0", "alice\u2800",
                "alice\u3164", "alice\ufffc",
                "\u200dalice", "alice\u200d"):
        assert wall_person_or_none(bad) is None, repr(bad)
    # Pure-script / accented / inner-ZWNJ names are real people.
    assert wall_person_or_none("анна") == "анна"
    assert wall_person_or_none("café 团队") == "café 团队"
    assert wall_person_or_none("null corp") == "null corp"
    assert wall_person_or_none("می\u200cخواهم") is not None


def test_wall_item_identity_shadow():
    from src.common.wall_value import wall_task_out

    def out(**kw):
        item = {"item_id": "t1", "title": "x", "status": "todo"}
        item.update(kw)
        return wall_task_out(item, space_id="sp", record_id="r")

    for bad_id in ("null", "undefined", "n/a", "human:t1",
                   "аlice", "t1\u200d", "t\u200c1", "t1\u20d0",
                   "t1\u2800"):
        assert out(item_id=bad_id) is None, repr(bad_id)
    assert out(item_id="анна")["item_id"] == "анна"
    assert out(assignee="null")["assignee"] == ""
    assert out(created_by="аlice")["created_by"] == ""


def test_wall_read_key_scan_bounded():
    from src.common.wall_value import wall_task_out

    base = {"item_id": "t1", "title": "x", "status": "done"}
    big = {**{f"k{i}": i for i in range(20000)}, **base}
    start = time.time()
    assert wall_task_out(big, space_id="sp",
                         record_id="r")["title"] == "x"
    assert time.time() - start < 0.1
    giant = {**base, "x" * 100000: 1}
    start = time.time()
    assert wall_task_out(giant, space_id="sp",
                         record_id="r")["title"] == "x"
    assert time.time() - start < 0.1
    # Shadow duplicate field still refuses the row.
    assert wall_task_out({**base, "title\u200b": "z"},
                         space_id="sp", record_id="r") is None
