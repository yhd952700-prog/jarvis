"""Db guard judgement TS sole authority (dual317 A)."""
from __future__ import annotations

import sqlite3

import pytest

import src.dual_engine.tech_db_guard_judgement as contract
from src.tech_ops import db_guard


@pytest.fixture(autouse=True)
def _resident_core(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


@pytest.fixture()
def base(tmp_path):
    (tmp_path / "sp-a").mkdir()
    con = sqlite3.connect(tmp_path / "sp-a" / "app.db")
    con.execute("create table t(id int)")
    con.executemany("insert into t values(?)",
                    [(i,) for i in range(5)])
    con.commit()
    con.close()
    return tmp_path


def test_readonly_query_and_clamp(base):
    out = db_guard.query("sp-a", "app.db",
                         "SELECT id FROM t ORDER BY id",
                         base_dir=base, max_rows=2)
    assert out["row_count"] == 2
    assert out["truncated"] is True
    out = db_guard.query("sp-a", "app.db", "SELECT 1",
                         base_dir=base)
    assert out["rows"] == [[1]]


def test_refusal_texts_backfilled(base):
    cases = [
        ("DELETE FROM t", "只许只读查询（SELECT），拒绝: delete"),
        ("SELECT drop FROM t", "只读守卫拒绝关键字: drop"),
        ("SELECT 1; SELECT 2", "只许单条语句"),
        ("", "SQL 为空"),
        ("WITH x AS (VALUES(1)) DELETE FROM t",
         "只读守卫拒绝关键字: delete"),
        ("EXPLAIN DELETE FROM t",
         "只许只读查询（SELECT），拒绝: delete"),
    ]
    for sql, text in cases:
        with pytest.raises(db_guard.DbGuardError) as err:
            db_guard.query("sp-a", "app.db", sql, base_dir=base)
        assert str(err.value) == text


def test_space_and_path_gates(base):
    with pytest.raises(db_guard.DbGuardError):
        db_guard.query("sp-a", "../sp-b/app.db", "SELECT 1",
                       base_dir=base)
    with pytest.raises(db_guard.DbGuardError) as err:
        db_guard.query("sp-a", "nope.db", "SELECT 1",
                       base_dir=base)
    assert str(err.value) == "数据库文件不存在: nope.db"
    with pytest.raises(db_guard.DbGuardError) as err:
        db_guard.query("a/b", "app.db", "SELECT 1",
                       base_dir=base)
    assert str(err.value) == "space_id 不合规"
