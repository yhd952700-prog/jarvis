"""Wall check 2026-12-26: task/intro wall judgement surfaces.

登记: docs/WALL-CHECK-20261226.md
"""
from __future__ import annotations

import json
import os

import pytest


def _adapter(tmp_path):
    from src.company_space.store import CompanySpaceStore
    from src.spaces.adapter import ConvergedSpaces
    auth = CompanySpaceStore(str(tmp_path / "c.db"))
    company = auth.create_company("墙公司", "alice")
    return auth, ConvergedSpaces(auth), company["space_id"]


def _raw(auth, sid, payload, kind="space_task"):
    auth._conn.execute(
        "INSERT INTO space_records VALUES(?,?,?,?,?,?)",
        (os.urandom(8).hex(), sid, kind, "", payload, 1.0))
    auth._conn.commit()


def test_wall_value_authority():
    from src.common.wall_value import (
        wall_intro_or_none, wall_person_or_none, wall_status_or_none,
        wall_task_out, wall_title_or_none)

    assert wall_title_or_none(" 写报告 ") == "写报告"
    for bad in ("", "  ", None, ["x"], 1, "a\nb", "a\x00b", "x" * 501):
        assert wall_title_or_none(bad) is None, repr(bad)[:40]
    assert wall_status_or_none(" Done ") == "done"
    for bad in ("", None, ["done"], "pwned"):
        assert wall_status_or_none(bad) is None, repr(bad)[:40]
    assert wall_person_or_none("") == ""
    assert wall_person_or_none(" bob ") == "bob"
    for bad in (None, ["bob"], "a b\nc", "x" * 129):
        assert wall_person_or_none(bad) is None, repr(bad)[:40]
    assert wall_intro_or_none(" 介绍 ") == "介绍"
    assert wall_intro_or_none("") == ""
    for bad in (None, ["x"], "a\x00b", "x" * 2001):
        assert wall_intro_or_none(bad) is None, repr(bad)[:40]
    out = wall_task_out(
        {"item_id": "t1", "title": "x", "status": "DONE",
         "space_id": "other", "created_at": "soon",
         "updated_at": float("inf"), "evil": [1]},
        space_id="sp-1", record_id="r1")
    assert out == {"item_id": "t1", "space_id": "sp-1", "title": "x",
                   "status": "done", "assignee": "", "created_by": "",
                   "created_at": 0.0, "updated_at": 0.0,
                   "_record_id": "r1"}
    for bad in ([1], "hi", 42, None, {}, {"item_id": ["x"]},
                {"item_id": "a b"}, {"item_id": ""}):
        assert wall_task_out(bad, space_id="sp-1",
                             record_id="r1") is None, repr(bad)[:40]


def test_stored_bad_wall_rows_do_not_crash_view(tmp_path):
    auth, ad, sid = _adapter(tmp_path)
    for payload in ("[1,2]", '"hi"', "42", "{bad json",
                    json.dumps({"item_id": "t1", "title": ["y"],
                                "status": "pwned", "assignee": {"a": 1},
                                "created_by": None,
                                "created_at": "soon",
                                "updated_at": "later", "evil": [1] * 99}),
                    json.dumps({"item_id": "dup", "title": "a",
                                "status": "todo", "created_at": 1,
                                "updated_at": 1}),
                    json.dumps({"item_id": "dup", "title": "b",
                                "status": "done", "created_at": 2,
                                "updated_at": 2}),
                    json.dumps({"item_id": "t9", "title": "x" * 100000,
                                "status": "todo",
                                "space_id": "other-space",
                                "created_at": 3, "updated_at": 3})):
        _raw(auth, sid, payload)
    _raw(auth, sid, "y" * 100000, kind="space_intro")
    view = ad.get_space(sid, ["alice"])
    json.dumps(view)
    assert [t["item_id"] for t in view["tasks"]] == ["t1", "dup", "t9"]
    t1 = view["tasks"][0]
    assert t1["title"] == "" and t1["status"] == "todo"
    assert t1["assignee"] == "" and "evil" not in t1
    assert view["tasks"][2]["space_id"] == sid
    assert len(view["tasks"][2]["title"]) <= 500
    assert len(view["intro"]) <= 2000
    assert isinstance(view["updated_at"], float)
    # Duplicate shadow row is not a second wall task.
    assert ad.update_task("dup", sid, status="doing")["title"] == "a"
    assert ad.delete_task("dup", sid) is True
    assert [t["item_id"] for t in
            ad.get_space(sid, ["alice"])["tasks"]] == ["t1", "t9"]


def test_wall_write_faces_judge(tmp_path):
    auth, ad, sid = _adapter(tmp_path)
    item = ad.add_task(sid, " 写报告 ", "alice", assignee="bob")
    assert item["title"] == "写报告" and item["assignee"] == "bob"
    for args, kw in ((["x"], {}), ("a\nb", {}), ("x" * 501, {}),
                     ("ok", {"assignee": ["bob"]}),
                     ("ok", {"assignee": "x" * 129})):
        with pytest.raises(ValueError):
            ad.add_task(sid, args, "alice", **kw)
    with pytest.raises(ValueError):
        ad.add_task(sid, "ok", ["alice"])
    with pytest.raises(ValueError):
        ad.update_task(item["item_id"], sid, title=["x"])
    with pytest.raises(ValueError):
        ad.update_task(item["item_id"], sid, assignee=["bob"])
    assert ad.update_task(item["item_id"], sid,
                          status=" Done ")["status"] == "done"
    assert len(ad.get_space(sid, ["alice"])["tasks"]) == 1
    with pytest.raises(ValueError):
        ad.create_space("bob", "墙2", intro="y" * 100000)
    with pytest.raises(ValueError):
        ad.create_space("bob", "墙3", intro=["x"])
