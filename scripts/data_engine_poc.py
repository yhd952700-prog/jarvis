"""Batch 18 POC: polars + duckdb data engine division.

Division ruling (no second authority on either face):
polars 2.2.0 (MIT, wheel licenses/LICENSE verbatim,
Copyright (c) 2025 Ritchie Vink, Copyright (c) 2024
(Some portions) NVIDIA CORPORATION & AFFILIATES; paid
Nanook layer never taken) is the dataframe / lazy query
face -- optional dataframe extra exact pin, status single
exit src/common/polars_status.py, entry polars-check.
duckdb 2.0.1 (MIT, wheel licenses/LICENSE verbatim,
Copyright 2018-2026 Stichting DuckDB Foundation) is the
SQL analytics aggregation authority over the usage ledger
-- analytics extra, single exit
src/common/analytics_query.py (sole import duckdb),
entry duckdb-check added this batch; SQLite ledger stays
the only truth, duckdb aggregates in memory and never
writes a ledger. Neither replaces the other: polars owns
dataframe transforms, duckdb owns SQL report aggregation.
This POC runs both official packages (hash-pinned install
by the workflow) on one synthetic fixture and cross-checks
the same totals through both engines. Exit 0 only if both
really run and agree.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.analytics_query import duckdb_status  # noqa: E402
from src.common.polars_status import polars_status  # noqa: E402

ROWS = [("a", 10), ("a", 30), ("b", 5), ("b", 15), ("b", 20)]
EXPECTED = [("a", 40, 2), ("b", 40, 3)]


def run_polars(tmp: Path):
    import polars as pl

    status = polars_status()
    assert status["provider"] == "polars"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "2.2.0"
    assert status["bundled"] is False
    assert status["runs_polars"] is False
    assert status["approval_required"] is True
    assert pl.__version__ == "2.2.0", pl.__version__

    df = pl.DataFrame({"model": [r[0] for r in ROWS],
                       "tokens": [r[1] for r in ROWS]})
    agg = (df.lazy().group_by("model")
           .agg(pl.col("tokens").sum().alias("total"),
                pl.len().alias("n"))
           .sort("model").collect())
    got = [(r["model"], r["total"], r["n"])
           for r in agg.to_dicts()]
    assert got == EXPECTED, got
    sql = pl.SQLContext(frame=df).execute(
        "SELECT model, SUM(tokens) AS total, COUNT(*) AS n "
        "FROM frame GROUP BY model ORDER BY model").collect()
    got_sql = [(r["model"], r["total"], r["n"])
               for r in sql.to_dicts()]
    assert got_sql == EXPECTED, got_sql
    path = tmp / "poc.parquet"
    df.write_parquet(path)
    back = pl.scan_parquet(path).collect()
    assert back.equals(df), back
    try:
        df.lazy().select(pl.col("missing")).collect()
    except Exception:
        pass
    else:
        raise AssertionError("bad column must raise")
    print("polars version=2.2.0 lazy+sql agg="
          f"{got} parquet=roundtrip bad=raised")
    print("PASS polars official dataframe usage "
          "(dataframe/lazy query face)")
    return got


def run_duckdb(tmp: Path):
    import duckdb

    status = duckdb_status()
    assert status["engine"] == "duckdb"
    assert status["available"] is True, status
    assert duckdb.__version__ == "2.0.1", duckdb.__version__

    con = duckdb.connect(":memory:")
    try:
        con.execute("CREATE TABLE usage_rows "
                    "(model VARCHAR, tokens BIGINT)")
        con.executemany("INSERT INTO usage_rows VALUES (?, ?)",
                        ROWS)
        got = con.execute(
            "SELECT model, SUM(tokens) AS total, COUNT(*) AS n "
            "FROM usage_rows GROUP BY model ORDER BY model"
        ).fetchall()
        assert [tuple(r) for r in got] == EXPECTED, got
        p95 = con.execute(
            "SELECT quantile_cont(tokens, 0.95) "
            "FROM usage_rows").fetchone()[0]
        assert p95 is not None, p95
        assert 20 < p95 <= 30, p95
        path = tmp / "duck.parquet"
        con.execute(
            "COPY usage_rows TO ? (FORMAT PARQUET)",
            [str(path)])
        back = con.execute(
            "SELECT model, SUM(tokens) FROM read_parquet(?) "
            "GROUP BY model ORDER BY model",
            [str(path)]).fetchall()
        assert [tuple(r) for r in back] == \
            [("a", 40), ("b", 40)], back
        try:
            con.execute("SELECT missing FROM usage_rows")
        except Exception:
            pass
        else:
            raise AssertionError("bad column must raise")
    finally:
        con.close()
    print("duckdb version=2.0.1 sql agg="
          f"{[tuple(r) for r in got]} p95={p95} "
          "parquet=roundtrip bad=raised")
    print("PASS duckdb official SQL analytics usage "
          "(usage-ledger aggregation authority)")
    return [tuple(r) for r in got]


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        polars_got = run_polars(tmp)
        duckdb_got = run_duckdb(tmp)
    assert polars_got == duckdb_got == EXPECTED
    print("PASS data engine division cross-check "
          "polars==duckdb totals")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
