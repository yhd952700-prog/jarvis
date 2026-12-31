"""Dual-engine benchmark judgement core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.benchmark_judgement import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.benchmark_judgement as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _seed(manager):
    from src.cli.benchmark_commands import (
        BenchmarkRun,
        BenchmarkStatus,
        BenchmarkType,
    )

    rows = [
        ("r1", "alpha", BenchmarkType.PERFORMANCE,
         BenchmarkStatus.COMPLETED, 10.0, 50.0, "2026-01-01"),
        ("r2", "beta", BenchmarkType.QUALITY,
         BenchmarkStatus.COMPLETED, 20.0, 30.0, "2026-01-03"),
        ("r3", "gamma", BenchmarkType.PERFORMANCE,
         BenchmarkStatus.FAILED, 20.0, 40.0, "2026-01-02"),
    ]
    for rid, name, btype, status, score, duration, started in rows:
        manager._runs[rid] = BenchmarkRun(
            run_id=rid, name=name, benchmark_type=btype, status=status,
            score=score, duration_ms=duration, started_at=started)


def test_benchmark_judgement_through_ts_core(ts_core):
    from src.cli.benchmark_commands import BenchmarkManager

    manager = BenchmarkManager()
    _seed(manager)
    listed = manager.list_benchmarks(benchmark_type="performance")
    assert listed["total"] == 2
    assert [i["run_id"] for i in listed["items"]] == ["r3", "r1"]
    compared = manager.compare_benchmarks(["r1", "r2", "r3"])
    assert compared["best_score"] == 20.0
    assert compared["fastest_ms"] == 30.0
    assert compared["winner"] == "r2"
    report = manager.generate_report()
    assert report["total_runs"] == 3
    assert report["by_type"]["performance"] == {
        "count": 2, "avg_score": 15.0}
    assert report["by_type"]["cost"] == {"count": 0, "avg_score": 0}
    assert manager.set_baseline("r2")["type"] == "quality"
    assert manager.get_baseline("quality")["baseline"]["run_id"] == "r2"
    assert manager.get_baseline("cost") == {
        "baseline": None, "type": "cost"}
    with pytest.raises(ValueError, match="Benchmark run not found"):
        manager.compare_benchmarks(["r1", "nope"])
    with pytest.raises(ValueError, match="max\\(\\) iterable argument is empty"):
        manager.compare_benchmarks([])


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.benchmark_judgement import (
        BenchmarkJudgementRefusalError,
    )

    with pytest.raises(BenchmarkJudgementRefusalError):
        ts_core.call("list", "global_legacy", {"space_id": "other-space"})
