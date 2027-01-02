"""Batch 18 guard: polars + duckdb data engine division.

polars 2.2.0 (MIT, wheel licenses/LICENSE verbatim,
Copyright (c) 2025 Ritchie Vink; paid Nanook never taken)
is the dataframe/lazy query face (dataframe extra exact
pin); duckdb 2.0.1 (MIT, wheel licenses/LICENSE verbatim,
Copyright 2018-2026 Stichting DuckDB Foundation) is the
SQL analytics aggregation authority over the usage ledger
(analytics extra, sole import duckdb in analytics_query,
SQLite ledger only truth). Entries polars-check /
duckdb-check (added this batch) stay status-only. Zero
deletion honest.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_polars_single_exit_entry_and_extra_pin():
    src = (ROOT / "src/common/polars_status.py").read_text(
        encoding="utf-8")
    assert 'PINNED_VERSION = "2.2.0"' in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"polars-check": _run_polars_check' in gw
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"polars==2.2.0"' in pyproject


def test_duckdb_single_exit_entry_and_extra():
    src = (ROOT / "src/common/analytics_query.py").read_text(
        encoding="utf-8")
    assert "def duckdb_status" in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"duckdb-check": _run_duckdb_check' in gw
    assert '"duckdb-check": (' in gw
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"duckdb>=2.0.0,<3.0.0"' in pyproject
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    assert 'name = "duckdb"\nversion = "2.0.1"' in lock
    # sole import duckdb authority in src/
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"^\s*(import duckdb\b|from duckdb\b)",
                     text, re.M):
            hits.append(str(path.relative_to(ROOT)))
    assert hits == ["src/common/analytics_query.py"], hits


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/data_engine_poc.py").read_text(
        encoding="utf-8")
    assert "polars_status" in poc
    assert "duckdb_status" in poc
    assert "group_by" in poc
    assert "SQLContext" in poc
    assert "scan_parquet" in poc
    assert "quantile_cont" in poc
    assert "read_parquet" in poc
    assert "Ritchie Vink" in poc
    assert "Stichting DuckDB Foundation" in poc
    req = (ROOT / "packaging/ci-data-engine-poc-"
           "requirements.txt").read_text(encoding="utf-8")
    assert "polars==2.2.0" in req
    assert "duckdb==2.0.1" in req
    assert "--hash=sha256:" in req
    wf = (ROOT / ".github/workflows/tools-verify.yml"
          ).read_text(encoding="utf-8")
    assert "data_engine_poc.py" in wf
    assert "test_data_engine_batch18.py" in wf
    assert "ci-data-engine-poc-requirements.txt" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "polars" in class1
    assert "duckdb" in class1
    assert "批次18" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "Ritchie Vink" in notice
    assert "Stichting DuckDB Foundation" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert registry.count("batch 18") >= 2
    scheduler = (ROOT / "scripts/autonomous_scheduler.py"
                 ).read_text(encoding="utf-8")
    assert "winner batch 19" in scheduler
    assert "langgraph + langfuse" in scheduler
