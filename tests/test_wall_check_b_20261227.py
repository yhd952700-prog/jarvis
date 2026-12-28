"""Wall check b 2026-12-27: shadow/invisible/consistency shapes.

登记: docs/WALL-CHECK-B-20261227.md
"""
from __future__ import annotations

import time

TOK = "sk-" + "A" * 40


def test_wall_secret_invisible_no_substance():
    from src.common.wall_value import (
        wall_intro_or_none, wall_intro_out, wall_person_or_none,
        wall_title_or_none)

    for bad in ("do " + TOK, "do sk- " + "A" * 40,
                "do sk-\u0301" + "A" * 40, "a\ufdd0b", "a\ufffeb",
                "!!!", "\u0301\u0301", "a\u2028b", "a\u034fb",
                "a\ufe0fb"):
        assert wall_title_or_none(bad) is None, repr(bad)[:40]
    assert wall_title_or_none("café ★ 写报告") == "café ★ 写报告"
    assert wall_title_or_none("cafe\u0301") == "café"
    for bad in (TOK, "sk- " + "A" * 40, "!!!", "role:admin",
                "principal:alice", "global_legacy", "__unassigned__",
                "ｒｏｌｅ：admin"):
        assert wall_person_or_none(bad) is None, repr(bad)[:40]
    # One person identity: NBSP/multi-space/NFD/fullwidth fold.
    assert wall_person_or_none("alice\u00a0smith") == "alice smith"
    assert wall_person_or_none("alice  smith") == "alice smith"
    assert wall_person_or_none("cafe\u0301") == "café"
    assert wall_person_or_none("ａｌｉｃｅ") == "alice"
    assert wall_person_or_none("") == ""
    assert wall_intro_or_none("hi " + TOK) is None
    assert wall_intro_or_none("hi sk- " + "A" * 40) is None
    assert wall_intro_or_none("介绍 café") == "介绍 café"
    assert wall_intro_out("a\ufdd0 " + TOK) == ""
    assert wall_intro_out("介绍\ufdd0x") == "介绍x"


def test_wall_status_and_id_shadow():
    from src.common.wall_value import wall_status_or_none, wall_task_out

    for shadow in ("done\u200b", "ｄｏｎｅ", "d\u0301one", " DONE "):
        assert wall_status_or_none(shadow) == "done", repr(shadow)
    assert wall_status_or_none("pwned") is None

    def out(**kw):
        item = {"item_id": "t1", "title": "x", "status": "todo",
                "created_at": 1, "updated_at": 2}
        item.update(kw)
        return wall_task_out(item, space_id="sp", record_id="r")

    assert out(item_id="ｔ１")["item_id"] == "t1"
    for bad_id in (TOK, "global_legacy", "!!!", "role:admin",
                   "a\ufdd0b", "a b"):
        assert out(item_id=bad_id) is None, repr(bad_id)[:40]
    assert out(status="done\u200b")["status"] == "done"
    assert out(title="do " + TOK)["title"] == ""
    assert out(assignee="alice\u00a0smith")["assignee"] == "alice smith"
    assert out(created_by="role:admin")["created_by"] == ""


def test_wall_epoch_evil_unbounded():
    from src.common.wall_value import (
        wall_intro_out, wall_task_out, wall_title_or_none)

    def out(**kw):
        item = {"item_id": "t1", "title": "x", "status": "todo",
                "created_at": 1, "updated_at": 2}
        item.update(kw)
        return wall_task_out(item, space_id="sp", record_id="r")

    assert out(created_at=10 ** 400)["created_at"] == 0.0
    assert out(created_at=time.time() + 86400)["created_at"] == 0.0
    assert out(created_at=-0.0)["created_at"] == 0.0
    assert repr(out(created_at=-0.0)["created_at"]) == "0.0"
    fixed = out(created_at=100, updated_at=1)
    assert fixed["updated_at"] >= fixed["created_at"]

    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError("hook")

    assert wall_task_out(EvilDict(item_id="t1", title="x"),
                         space_id="sp", record_id="r") is None

    class EvilKey(str):
        def __eq__(self, other):
            raise RuntimeError("eq hook")

        def __hash__(self):
            return hash("title")

    assert wall_task_out({EvilKey("title"): "x", "item_id": "t1"},
                         space_id="sp", record_id="r") is None
    # Shadow duplicate field beside the exact field: refuse row.
    assert wall_task_out({"item_id": "t1", "title": "y",
                          "title\u200b": "z"},
                         space_id="sp", record_id="r") is None

    class EvilStr(str):
        def strip(self, *args):
            raise RuntimeError("strip hook")

    assert wall_title_or_none(EvilStr("hi")) is None
    # Megabyte padding / stored intro never scanned whole.
    assert wall_title_or_none(" " * 2_000_000 + "hi") is None
    start = time.time()
    assert len(wall_intro_out("x" * 2_000_000)) == 2000
    assert time.time() - start < 1.0
