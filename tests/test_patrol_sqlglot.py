from src.common.sql_transpile import transpile_sql


def test_transpile_dialects():
    assert (
        transpile_sql("SELECT `a` FROM `t` LIMIT 5", "mysql", "postgres")
        == 'SELECT "a" FROM "t" LIMIT 5'
    )
    assert transpile_sql("SELECT NOW()", "postgres", "duckdb") == (
        "SELECT CURRENT_TIMESTAMP"
    )
    assert transpile_sql("SELECT a FROM t WHERE x = 1", "sqlite", "sqlite") == (
        "SELECT a FROM t WHERE x = 1"
    )


def test_garbage_fail_closed():
    for bad in ("", "   ", "SELEC oops FROM", None, 123):
        assert transpile_sql(bad, "postgres", "mysql") is None
    # Multi-statement input must not silently drop the second statement.
    assert transpile_sql("SELECT 1; DROP TABLE t", "postgres", "mysql") is None
    assert transpile_sql("SELECT 1", "not-a-dialect", "mysql") is None
    assert transpile_sql("SELECT 1", "postgres", None) is None
    assert transpile_sql("SELECT " + "x" * 20000, "postgres", "mysql") is None
