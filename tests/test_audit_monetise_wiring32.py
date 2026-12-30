"""Audit-monetise wiring32: sql-transpile entry.

sqlglot (MIT) single exit src.common.sql_transpile was library-layer
only (patrol takeover88); Hughes cannot click it. Priority useful
batch from the 155 countdown (given 3 / restricted 19 / pending 133):
paste one SQL statement, options.read/write pick dialects (defaults
mysql -> postgres). Invalid input fails closed 400.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_sql_transpile_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "sql-transpile" in tools
    tool = tools["sql-transpile"]
    assert tool["library"] == "sqlglot"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 53
    assert tool["frontend_entry"]["example_text"]


def test_sql_transpile_runs_blind_and_fails_closed():
    pytest.importorskip("sqlglot")
    from src.common.sql_transpile import transpile_sql

    ok = run_tool("sql-transpile", TextToolRunRequest(
        text="SELECT `id`, `name` FROM `users` LIMIT 10",
        options={"read": "mysql", "write": "postgres"}))
    assert ok["result"]["read"] == "mysql"
    assert ok["result"]["write"] == "postgres"
    assert ok["result"]["transpiled"] == transpile_sql(
        "SELECT `id`, `name` FROM `users` LIMIT 10", "mysql", "postgres")
    assert "`" not in ok["result"]["transpiled"]

    rng = random.Random(32)
    for _ in range(50):
        sql = "SELECT c%d FROM t%d WHERE x > %d LIMIT %d" % (
            rng.randint(0, 9), rng.randint(0, 9),
            rng.randint(0, 999), rng.randint(1, 99))
        read, write = rng.choice(
            [("mysql", "postgres"), ("postgres", "mysql"),
             ("sqlite", "duckdb"), ("mysql", "bigquery")])
        got = run_tool("sql-transpile", TextToolRunRequest(
            text=sql, options={"read": read, "write": write}))
        assert got["result"]["transpiled"] == transpile_sql(sql, read, write)

    from fastapi import HTTPException
    bad_calls = [
        ("", {}),
        ("   ", {}),
        ("SELECT 1; SELECT 2", {}),
        ("SELECT FROM WHERE", {}),
        ("SELECT 1", {"read": "klingon"}),
        ("SELECT 1", {"write": "klingon"}),
        ("SELECT 1", {"read": 3}),
        ("SELECT 1", {"write": None}),
    ]
    for bad_text, options in bad_calls:
        with pytest.raises(HTTPException) as exc:
            run_tool("sql-transpile",
                     TextToolRunRequest(text=bad_text, options=options))
        assert exc.value.status_code == 400
