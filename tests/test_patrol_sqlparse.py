from src.common.sql_summary import sql_summary


def test_sql_summary_counts_statements_and_types():
    info = sql_summary(
        "SELECT a FROM t WHERE x='a;b'; INSERT INTO u VALUES (1);"
        " -- note\nDELETE FROM v"
    )
    assert info is not None
    assert info["statement_count"] == 3
    assert info["types"] == ("SELECT", "INSERT", "DELETE")
    assert info["comment_count"] == 1
    assert info["string_literal_count"] == 1
    assert info["token_count"] > 0
    # Summary only: literal / identifier values never exported.
    assert "a;b" not in repr(info)


def test_sql_summary_fail_closed():
    assert sql_summary("") is None
    assert sql_summary("   \n") is None
    assert sql_summary("-- only a comment") is None
    assert sql_summary(";") is None
    assert sql_summary(None) is None
    assert sql_summary(12345) is None
    assert sql_summary(b"SELECT 1") is None
    assert sql_summary("SELECT " + "x" * (1024 * 1024)) is None


def test_sql_summary_unknown_type_kept_honest():
    info = sql_summary("PRAGMA foreign_keys=ON")
    assert info is not None
    assert info["types"] == ("UNKNOWN",)
