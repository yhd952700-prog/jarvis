"""Dual-engine 299th batch A: backup path
rewrite judgement sole authority is the TS
core (backup.path_rewrite)."""
import json
import sqlite3

from src.backup.path_rewrite import (
    rewrite_json_text,
    rewrite_sqlite_json_column,
)


def test_contract_registered():
    from src.dual_engine import path_rewrite_judgement as contract
    from src.dual_engine.protocol import METHOD_SCHEMAS

    assert "backup.path_rewrite" in METHOD_SCHEMAS
    assert frozenset({"path_rewrite"}) == contract.METHODS


def test_rewrite_json_text_rules():
    raw = json.dumps({
        "exact": "D:\\JarvisData",
        "child": "D:\\JarvisData\\ws\\a.txt",
        "sibling": "D:\\JarvisData2\\ws",
        "slash_case": "d:/jarvisdata/ws/b.txt",
        "nested": ["D:\\JarvisData\\x", 3, None,
                   {"deep": "D:\\JarvisData"}],
        "key_only": "plain",
        "D:\\JarvisData\\inkey": "value untouched key",
    })
    out, count = rewrite_json_text(
        raw, "D:\\JarvisData\\", "E:\\NewHome/")
    assert count == 5
    data = json.loads(out)
    assert data["exact"] == "E:\\NewHome"
    assert data["child"] == "E:\\NewHome\\ws\\a.txt"
    assert data["sibling"] == "D:\\JarvisData2\\ws"
    assert data["slash_case"] == "E:\\NewHome/ws/b.txt"
    assert data["nested"][0] == "E:\\NewHome\\x"
    assert data["nested"][3]["deep"] == "E:\\NewHome"
    assert "D:\\JarvisData\\inkey" in data


def test_rewrite_json_text_unchanged_quirks():
    # Empty gates, parse failure and no-hit all return
    # the raw text verbatim (formatting preserved).
    assert rewrite_json_text('{"a": 1}', "", "E:\\X") == (
        '{"a": 1}', 0)
    assert rewrite_json_text('{"a": 1}', "D:\\A", "///") == (
        '{"a": 1}', 0)
    assert rewrite_json_text("", "D:\\A", "E:\\X") == ("", 0)
    assert rewrite_json_text("not json", "D:\\A", "E:\\X") == (
        "not json", 0)
    spaced = '{  "a" : "D:\\\\Other\\\\x" }'
    assert rewrite_json_text(spaced, "D:\\A", "E:\\X") == (
        spaced, 0)
    # Top-level string / list shapes rewrite too.
    out, count = rewrite_json_text(
        json.dumps("D:\\A\\f"), "D:\\A", "E:\\X")
    assert (json.loads(out), count) == ("E:\\X\\f", 1)
    out, count = rewrite_json_text(
        json.dumps([True, 1.5, "D:\\A"]), "D:\\A", "E:\\X")
    assert (json.loads(out), count) == ([True, 1.5, "E:\\X"], 1)


def test_rewrite_sqlite_json_column(tmp_path):
    db = tmp_path / "journal.db"
    conn = sqlite3.connect(str(db))
    conn.execute(
        "CREATE TABLE journal_events (payload TEXT)")
    rows = [
        json.dumps({"p": "D:\\JarvisData\\a"}),
        json.dumps({"p": "D:/JarvisData/b"}),
        json.dumps({"p": "elsewhere"}),
        "not json D:\\JarvisData",
        None,
        42,
    ]
    conn.executemany(
        "INSERT INTO journal_events VALUES (?)",
        [(row,) for row in rows])
    conn.commit()
    conn.close()
    changed = rewrite_sqlite_json_column(
        str(db), "journal_events", "payload",
        "D:\\JarvisData", "E:\\NewHome")
    assert changed == 2
    conn = sqlite3.connect(str(db))
    got = [r[0] for r in conn.execute(
        "SELECT payload FROM journal_events ORDER BY rowid")]
    conn.close()
    assert json.loads(got[0])["p"] == "E:\\NewHome\\a"
    assert json.loads(got[1])["p"] == "E:\\NewHome/b"
    assert got[2] == rows[2]
    assert got[3] == rows[3]
    assert got[4] is None
    # Missing file / empty roots are quiet zeroes.
    assert rewrite_sqlite_json_column(
        str(tmp_path / "nope.db"), "t", "c",
        "D:\\A", "E:\\X") == 0
    assert rewrite_sqlite_json_column(
        str(db), "journal_events", "payload",
        "", "E:\\X") == 0
    assert rewrite_sqlite_json_column(
        str(db), "missing_table", "payload",
        "D:\\A", "E:\\X") == 0
