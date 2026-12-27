"""microsoft-check 守卫：Teams 链接提取 + 会后整理存储形状（离线）。"""
import json
import sqlite3
import tempfile

import pytest

from src.gateway.meetings import WrapupStore, _extract_links


def _store():
    return WrapupStore(tempfile.mktemp(suffix=".db"))


def test_extract_links_container_repr_not_searched():
    assert _extract_links({"u": "https://teams.microsoft.com/l/x",
                           "token": "S"}, None)["teams"] == ""
    assert _extract_links(None, ["https://teams.microsoft.com/l/x"])["teams"] == ""
    assert _extract_links(123, b"https://teams.microsoft.com/l/x")["teams"] == ""


def test_extract_links_trailing_punct_and_real_teams():
    out = _extract_links("join (https://teams.microsoft.com/l/meetup-join/abc).", None)
    assert out["teams"] == "https://teams.microsoft.com/l/meetup-join/abc"
    out = _extract_links("https://teams.microsoft.com/l/x?ctx=%7B%22a%22%3A1%7D", "note")
    assert out["teams"].startswith("https://teams.microsoft.com/l/x")
    assert _extract_links("https://teams.microsoft.com.evil.com/l/x", None)["teams"] == ""
    assert _extract_links("https://teams.microsoft.com@evil.com/l/x", None)["teams"] == ""


def test_wrapup_save_garbage_rejected_no_crash():
    s = _store()
    base = dict(title="t", decisions=[], follow_ups=[], task_ids=[],
                notes="", account_id="a")
    for kwargs in (dict(event_id={"id": 1}), dict(event_id=""),
                   dict(event_id="e", title={"token": "S"}),
                   dict(event_id="e", decisions="bare"),
                   dict(event_id="e", decisions=[{"token": "S"}]),
                   dict(event_id="e", follow_ups={"title": "x"}),
                   dict(event_id="e", follow_ups=[{"title": {"token": "S"}}]),
                   dict(event_id="e", task_ids="t1"),
                   dict(event_id="e", task_ids=[123]),
                   dict(event_id="e", account_id=["a"])):
        call = dict(base); call.update(kwargs)
        with pytest.raises(ValueError):
            s.save(**call)
    ok = s.save("e1", title="t", decisions=["d"], follow_ups=[
        {"title": "f", "assignee": "a", "task_id": "t1", "token": "S"}],
        task_ids=["t1"], notes="n", account_id="a")
    assert ok["decisions"] == ["d"] and "token" not in str(ok["follow_ups"])


def test_wrapup_get_garbage_and_stored_bad_row_cleaned():
    s = _store()
    assert s.get({"id": 1}) is None
    assert s.get("") is None
    with sqlite3.connect(s.path) as c:
        c.execute("INSERT INTO meeting_wrapups VALUES(?,?,?,?,?,?,?,?,?,?)",
                  ("bad", "t", json.dumps({"token": "S"}), json.dumps("bare"),
                   json.dumps([{"token": "S"}, 123, "ok"]), "n", "a", 1, 1.0, 1.0))
        c.execute("INSERT INTO meeting_wrapups VALUES(?,?,?,?,?,?,?,?,?,?)",
                  ("bad2", "t", "[]",
                   json.dumps([{"title": {"token": "S"}, "task_id": ["x"]},
                               {"title": "f", "task_id": "t9"}]),
                   "[]", "n", "a", 0, 1.0, 1.0))
    bad = s.get("bad")
    assert bad["decisions"] == [] and bad["follow_ups"] == []
    assert bad["task_ids"] == ["ok"] and bad["bot_attended"] is False
    assert s.get("bad2")["follow_ups"] == [{"title": "f", "task_id": "t9"}]


def test_wrapup_path_shape():
    for bad in (["x"], 123, {"p": 1}):
        with pytest.raises(ValueError):
            WrapupStore(bad)
