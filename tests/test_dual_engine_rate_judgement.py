"""Dual-engine rate judgement core: TS sole authority, fail closed."""
from __future__ import annotations

import math
import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.rate_judgement import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route rate-judgement adapter calls to the one-shot TS core."""
    import src.dual_engine.rate_judgement as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_verdicts_and_posterior(ts_core):
    from src.common.rate_judgement import MIN_TRIALS, judge_rate

    assert MIN_TRIALS == 10
    small = judge_rate(2, 3, 0.5)
    assert small["verdict"] == "insufficient"
    assert small["rate"] == pytest.approx(2 / 3)
    assert small["posterior_mean"] == pytest.approx(0.6)
    assert small["ci_low"] == pytest.approx(0.1941, abs=1e-9)
    assert small["ci_high"] == pytest.approx(0.9324, abs=1e-9)
    assert judge_rate(0, 0, 0.5)["rate"] is None
    assert judge_rate(90, 100, 0.5)["verdict"] == "improved"
    assert judge_rate(10, 100, 0.5)["verdict"] == "regressed"
    assert judge_rate(50, 100, 0.5)["verdict"] == "inconclusive"
    assert judge_rate(37, 80, 0.4) == judge_rate(37, 80, 0.4)


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ((-1, 10), "successes must be >= 0"),
        ((11, 10), "successes must be <= trials"),
        ((True, 10), "successes must be int, got bool"),
        ((3.0, 10), "successes must be int, got float"),
        (("3", 10), "successes must be int, got str"),
        ((5, 10, True), "baseline must be a number"),
        ((5, 10, "x"), "baseline must be a number"),
        ((5, 10, math.nan), "baseline must be within [0, 1]"),
        ((5, 10, math.inf), "baseline must be within [0, 1]"),
        ((5, 10, 1.5), "baseline must be within [0, 1]"),
        ((5, 10, -0.1), "baseline must be within [0, 1]"),
    ],
)
def test_fail_closed_inputs(ts_core, args, message):
    from src.common.rate_judgement import judge_rate

    pattern = message.replace("[", "\\[").replace("]", "\\]")
    with pytest.raises(ValueError, match=pattern):
        judge_rate(*args)


def test_huge_counts_overflow(ts_core):
    from src.common.rate_judgement import judge_rate

    with pytest.raises(OverflowError):
        judge_rate(10**400, 10**400)
    with pytest.raises(OverflowError):
        judge_rate(5, 10, 10**400)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.rate_judgement as contract
    from src.common.rate_judgement import judge_rate
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *args, **kwargs):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        judge_rate(90, 100, 0.5)


def test_python_judgement_deleted():
    text = (ROOT / "src/common/rate_judgement.py").read_text(encoding="utf-8")
    for marker in ("numpy", "log_pdf", "cumsum", "searchsorted", "_GRID"):
        assert marker not in text
    ts = (ROOT / "sidecar/src/rate-judgement.ts").read_text(encoding="utf-8")
    assert "insufficient" in ts
    assert "prob_above_baseline" in ts
