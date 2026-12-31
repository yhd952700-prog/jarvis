"""Dual-engine eval report core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil
from datetime import datetime, timedelta, timezone

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.eval_report import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route eval report adapter calls to the one-shot TS core."""
    import src.dual_engine.eval_report as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _mk(goal_id="g1", outcome=None, score=1.0, feedback="ok", **kw):
    from src.kernels.evaluation import (
        EvaluationOutcome,
        EvaluationResult,
        FeedbackType,
    )

    return EvaluationResult(
        evaluation_id="e-" + feedback + str(score),
        goal_id=goal_id,
        task_id=None,
        outcome=outcome or EvaluationOutcome.SUCCESS,
        overall_score=score,
        criteria_results=[],
        feedback=feedback,
        feedback_type=FeedbackType.CORRECTIVE,
        **kw,
    )


def test_report_judgement(ts_core):
    from src.ai.eval_report import build_evaluation_report
    from src.kernels.evaluation import EvaluationOutcome

    base = datetime(2026, 9, 14, tzinfo=timezone.utc)
    results = [
        _mk(score=1.0, evaluated_at=base),
        _mk(score=0.8, goal_id="g2", evaluated_at=base),
        _mk(outcome=EvaluationOutcome.FAILED, score=0.2, feedback="bad",
            evaluated_at=base),
        _mk(outcome=EvaluationOutcome.OFF_TRACK, score=0.5,
            feedback="drift", evaluated_at=base - timedelta(days=2)),
    ]
    report = build_evaluation_report(
        results, since=base - timedelta(hours=1))
    assert report.total == 3
    assert report.success_rate == pytest.approx(2 / 3)
    assert report.top_failures == [{"feedback": "bad", "count": 1}]
    assert report.by_goal["g1"]["total"] == 2
    assert report.is_healthy is False
    empty = build_evaluation_report([])
    assert empty.total == 0 and empty.is_healthy is True


def test_feedback_content_never_crosses_ipc(ts_core):
    from src.ai.eval_report import build_evaluation_report
    from src.kernels.evaluation import EvaluationOutcome

    report = build_evaluation_report([
        _mk(outcome=EvaluationOutcome.FAILED, score=0.1,
            feedback="secret-feedback"),
    ])
    assert report.top_failures == [
        {"feedback": "secret-feedback", "count": 1}]


def test_invalid_facts_fail_closed(ts_core):
    from src.ai.eval_report import build_evaluation_report

    with pytest.raises(ValueError, match="finite"):
        build_evaluation_report([_mk(score=float("nan"))])
    with pytest.raises(TypeError):
        build_evaluation_report([_mk()], top_n=1.5)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.eval_report as contract
    from src.ai.eval_report import build_evaluation_report
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *args, **kwargs):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        build_evaluation_report([_mk()])


def test_python_judgement_deleted():
    text = (ROOT / "src/ai/eval_report.py").read_text(encoding="utf-8")
    assert "evaluation-report.ts" in text
    for marker in ("success / total", "score_sum / total",
                   "success_rate >= 0.8"):
        assert marker not in text
    ts = (ROOT / "sidecar/src/evaluation-report.ts").read_text(encoding="utf-8")
    assert "dispatchEvalReport" in ts
