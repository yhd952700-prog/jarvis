"""SQL dialect transpilation via sqlglot (MIT).

Single exit point: parsing SQL in one dialect and rendering it in
another delegates to the mature ``sqlglot`` library (MIT, Copyright
2026 Toby Mao) instead of hand-written string rewriting at call
sites. Added 2026-12-30 patrol takeover88; verified by real
install/run (30.41.0 isolated target, LICENSE read, zero runtime
dependencies). SQL formatting/summary stays with sqlparse
(``sql_summary``); this exit is dialect conversion only, no dual
authority.

Fail-closed pitfalls measured upstream and blocked here: empty input
parses to ``[None]`` rather than raising, and multi-statement input
parses to a list whose tail a naive ``parse_one`` caller can silently
drop -- both return None here, never a partial statement. Unknown
dialects and oversized input likewise return None, never a guess.
"""
from __future__ import annotations

_MAX_CHARS = 16384

_DIALECTS = frozenset(
    {
        "athena",
        "bigquery",
        "clickhouse",
        "databricks",
        "dax",
        "doris",
        "dremio",
        "drill",
        "druid",
        "duckdb",
        "dune",
        "exasol",
        "fabric",
        "hive",
        "materialize",
        "mysql",
        "oracle",
        "postgres",
        "presto",
        "prql",
        "redshift",
        "risingwave",
        "singlestore",
        "snowflake",
        "solr",
        "spark",
        "spark2",
        "sqlite",
        "starrocks",
        "tableau",
        "teradata",
        "trino",
        "tsql",
    }
)


def transpile_sql(sql: object, read: object, write: object) -> str | None:
    """One SQL statement in dialect ``read`` rendered in ``write``.

    Returns the transpiled statement, or None for garbage, empty,
    multi-statement, oversized input, or an unknown dialect.
    """
    if type(sql) is not str or not sql.strip() or len(sql) > _MAX_CHARS:
        return None
    if read not in _DIALECTS or write not in _DIALECTS:
        return None
    try:
        import sqlglot
    except Exception:
        return None
    try:
        parsed = sqlglot.parse(
            sql, read=read, error_level=sqlglot.ErrorLevel.RAISE
        )
    except Exception:
        return None
    if len(parsed) != 1 or parsed[0] is None:
        return None
    try:
        rendered = parsed[0].sql(dialect=write)
    except Exception:
        return None
    return rendered or None
