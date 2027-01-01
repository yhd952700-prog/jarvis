"""Polars data face single exit (SBOM winner batch 3).

Polars 2.2.0 (pola-rs/polars, MIT whole repo; paid
distributed layer Polars Nanook is a separate product,
never taken) is the dataframe/query-engine winner.
Whole official usage: official PyPI package pinned
exactly in the optional `dataframe` extra (heavy native
runtime wheel, not in the default bundle, same tiering
as the duckdb analytics extra); Actions POC
(scripts/polars_poc.py) installs polars==2.2.0 and runs
the official lazy API end to end (scan/group_by/SQL/
parquet roundtrip) on synthetic data. DuckDB stays the
analytics aggregation exit over the usage ledger;
Polars is the general dataframe face, neither replaces
the SQLite ledger truth. Status only here: import probe
for presence/version, no query executed, no user data
read. Zero self-built deleted honestly: no self-built
dataframe engine existed to delete. Real user datasets
NOT_VERIFIED.
"""
from __future__ import annotations

import importlib.util
from typing import Any

__all__ = ["PINNED_VERSION", "polars_status"]

PINNED_VERSION = "2.2.0"


def polars_status() -> dict[str, Any]:
    installed = importlib.util.find_spec("polars") is not None
    return {
        "provider": "polars",
        "licence": "MIT",
        "pinned_version": PINNED_VERSION,
        "installed": installed,
        "bundled": False,
        "runs_polars": False,
        "approval_required": True,
        "note": (
            "status only; MIT whole official PyPI package "
            "2.2.0 exact pin in optional dataframe extra, "
            "Actions lazy/SQL/parquet POC only, no query "
            "run here, real datasets NOT_VERIFIED, "
            "zero self-built deleted"),
    }
