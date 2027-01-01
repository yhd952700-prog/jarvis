"""Polars whole-official POC (Actions only, heavy).

Installs nothing itself: the workflow pip-installs the
exact pin polars==2.2.0 (official PyPI package, MIT).
Runs the official lazy API end to end on synthetic data:
DataFrame construction, lazy filter/group_by aggregation,
SQL context query, parquet write + scan_parquet
roundtrip, exact value assertions. No user data read.
"""
import tempfile
from pathlib import Path

import polars as pl

PINNED = "2.2.0"


def main():
    assert pl.__version__ == PINNED, pl.__version__
    df = pl.DataFrame({
        "model": ["a", "a", "b", "b", "b"],
        "tokens": [10, 30, 5, 15, 20],
    })
    agg = (df.lazy()
           .filter(pl.col("tokens") >= 10)
           .group_by("model")
           .agg(pl.col("tokens").sum().alias("total"),
                pl.len().alias("n"))
           .sort("model")
           .collect())
    assert agg.to_dicts() == [
        {"model": "a", "total": 40, "n": 2},
        {"model": "b", "total": 35, "n": 2},
    ], agg
    sql = pl.SQLContext(frame=df).execute(
        "SELECT model, SUM(tokens) AS total FROM frame "
        "GROUP BY model ORDER BY model").collect()
    assert sql.to_dicts() == [
        {"model": "a", "total": 40},
        {"model": "b", "total": 40},
    ], sql
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "poc.parquet"
        df.write_parquet(path)
        back = pl.scan_parquet(path).collect()
        assert back.equals(df), back
    print(f"POLARS_POC PASS version={pl.__version__} "
          f"agg={agg.to_dicts()} sql={sql.to_dicts()}")


if __name__ == "__main__":
    main()
