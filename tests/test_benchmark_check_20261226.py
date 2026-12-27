"""benchmark-check guards: benchmark residual shapes fail closed.

Probe-proven: bool/string scores read as numbers, container scores
crashed raw, tampered verdict specials KeyError'd, a bare-string
run_ids widened compare to single characters, unhashable ids crashed
get/set/report, a tampered run crashed fact building, a container
envelope space repr-rode, list params/method crashed or converted,
non-mapping/error-string responses crashed unwrap and container
error name/message repr-rode, missing CLI attrs crashed dispatch.
Sizing counts were eval-check; TS judgement stays sole authority.
"""
import argparse

import pytest


def _manager():
    from src.cli.benchmark_commands import (
        BenchmarkManager, BenchmarkRun, BenchmarkStatus, BenchmarkType)
    m = BenchmarkManager()
    m._runs["r1"] = BenchmarkRun(
        "r1", "n", BenchmarkType.PERFORMANCE, BenchmarkStatus.COMPLETED,
        10.0, 90.0, {"a": 1}, "2026-01-01")
    return m


def test_num_facts_reject_garbage():
    from src.cli import benchmark_commands as bc
    assert bc._num_fact(1.5) == 1.5
    assert bc._num_fact(float("inf")) == {"special": "inf"}
    for bad in (True, "12", {"token": "x"}, [1], None):
        with pytest.raises((TypeError, ValueError)):
            bc._num_fact(bad)
    assert bc._num_out({"special": "nan"}) != bc._num_out({"special": "nan"})
    for bad in ({"special": "evil"}, [1], "x", True, None, {}):
        with pytest.raises((TypeError, ValueError)):
            bc._num_out(bad)


def test_compare_ids_not_widened_or_crash():
    m = _manager()
    with pytest.raises(ValueError):
        m.compare_benchmarks("r1")
    with pytest.raises(ValueError):
        m.compare_benchmarks([["r1"]])
    with pytest.raises(ValueError):
        m.compare_benchmarks([{"token": "x"}])


def test_baseline_report_unhashable_fail_closed():
    m = _manager()
    with pytest.raises(ValueError):
        m.set_baseline(["r1"])
    assert m.get_baseline(["x"]) == {"baseline": None, "type": None}
    with pytest.raises(ValueError):
        m.generate_report(run_id=["r1"])


def test_tampered_run_fact_fails_closed():
    from src.cli import benchmark_commands as bc
    from src.cli.benchmark_commands import BenchmarkRun
    # Direct construction already fails closed (shape validation in
    # __post_init__); a run tampered after construction must also be
    # refused by _run_fact instead of riding into the TS judgement.
    with pytest.raises((TypeError, ValueError)):
        BenchmarkRun(["id"], {"n": 1}, "perf", "done",
                     "fast", "high", [1], 123)
    bad = _manager()._runs["r1"]
    bad.benchmark_type = "perf"
    bad.status = "done"
    bad.score = "high"
    bad.duration_ms = "fast"
    bad.started_at = 123
    with pytest.raises((TypeError, ValueError)):
        bc._run_fact(bad)


def test_wrapper_envelope_params_method():
    from src.dual_engine.benchmark_judgement import (
        BenchmarkJudgementContractError, build_request, envelope_space_id)
    assert envelope_space_id(None) == "global_legacy"
    assert envelope_space_id(" s1 ") == "s1"
    with pytest.raises(BenchmarkJudgementContractError):
        envelope_space_id({"token": "x"})
    with pytest.raises(BenchmarkJudgementContractError):
        build_request(["list"], "global_legacy", {})
    with pytest.raises(BenchmarkJudgementContractError):
        build_request("list", "global_legacy", [("a", 1)])
    with pytest.raises(BenchmarkJudgementContractError):
        build_request("list", {"token": "x"}, {})


def test_unwrap_garbage_no_repr_ride():
    from src.dual_engine.benchmark_judgement import (
        BenchmarkJudgementContractError, unwrap_response)
    assert unwrap_response({"ok": True, "result": 3}) == 3
    for bad in ("ok", {"ok": False, "error": "boom"},
                {"ok": False, "error": {"name": {"t": 1},
                                        "message": {"token": "x"}}}):
        with pytest.raises(BenchmarkJudgementContractError) as exc:
            unwrap_response(bad)
        assert "token" not in str(exc.value)


def test_handle_missing_attrs_no_crash(capsys):
    from src.cli.benchmark_commands import handle_benchmark_command
    rc = handle_benchmark_command(
        argparse.Namespace(benchmark_command="bogus"), _manager())
    assert rc == 1
    rc = handle_benchmark_command(
        argparse.Namespace(benchmark_command="baseline"), _manager())
    assert rc == 1
