"""Evaluation Report — aggregate ``Evaluator`` history into metrics + a report.

The aggregation judgement (window filter, outcome and
feedback-type distributions, success / average-score / replan /
escalation / human-checkpoint rates, top failure feedback,
per-goal rollup, healthy flag) is owned ONLY by the TypeScript
core ``sidecar/src/evaluation-report.ts`` (dual-engine single
authority; the former Python judgement in this module was
deleted). This module is the adapter: it extracts typed facts
from ``EvaluationResult`` rows (feedback text and goal ids are
identity-encoded to integer codes, timestamps to epoch facts,
so only codes, epochs, scores and flags cross IPC -- never
feedback text, a goal id, user content or a credential), calls
the core, and decodes the result back into an
``EvaluationReport``. Core unavailable fails closed: the report
call raises, no report is fabricated locally.

The only side-effect entry point, ``generate_report``, merely
*reads* the existing ``Evaluator`` history via
``get_evaluation_history``. Prometheus emission / persistence
across processes is a Phase 7 (productionisation) concern; here
we emit a plain metric dict plus markdown. See
``docs/EVALUATION-KERNEL-DESIGN.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src._time import utc_now
from src.kernels.evaluation import (
    EvaluationOutcome,
    EvaluationResult,
    get_evaluator,
)


def _as_dt(value: Any) -> Optional[datetime]:
    """Coerce datetime | ISO string | None into a tz-aware datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value)
        except ValueError:
            return None
    else:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


@dataclass
class EvaluationReport:
    """Aggregated evaluation metrics over a window of results.

    Every judged field is filled from the TS core result;
    ``healthy`` is the core's healthy flag (``is_healthy`` reads
    it, it does not recompute the judgement in Python).
    """

    total: int = 0
    outcome_distribution: Dict[str, int] = field(default_factory=dict)
    success_rate: float = 0.0
    avg_score: float = 0.0
    replan_rate: float = 0.0
    escalation_rate: float = 0.0
    human_checkpoint_rate: float = 0.0
    feedback_by_type: Dict[str, int] = field(default_factory=dict)
    top_failures: List[Dict[str, Any]] = field(default_factory=list)
    by_goal: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    since: Optional[str] = None
    until: Optional[str] = None
    healthy: bool = True
    generated_at: str = field(default_factory=lambda: utc_now().isoformat())

    @property
    def is_healthy(self) -> bool:
        """The TS core's healthy flag for this report."""
        return self.healthy


def _encode(values: List[Any]) -> tuple[Dict[Any, int], List[Any]]:
    """Identity-encode values to codes in first-appearance order."""
    codes: Dict[Any, int] = {}
    decoded: List[Any] = []
    for value in values:
        if value not in codes:
            codes[value] = len(decoded)
            decoded.append(value)
    return codes, decoded


def build_evaluation_report(
    results: List[EvaluationResult],
    *,
    since: Any = None,
    until: Any = None,
    top_n: int = 5,
) -> EvaluationReport:
    """Aggregate a result list via the TS evaluation-report core."""
    from src.dual_engine.eval_report import (
        GLOBAL_SPACE,
        EvalReportRefusalError,
        default_client,
    )

    if isinstance(top_n, bool):
        top_n = int(top_n)
    elif not isinstance(top_n, int):
        raise TypeError("top_n must be an integer")
    since_dt, until_dt = _as_dt(since), _as_dt(until)

    outcome_codes, outcome_values = _encode(
        [r.outcome.value for r in results])
    feedback_type_codes, feedback_type_values = _encode(
        [getattr(r.feedback_type, "value", str(r.feedback_type))
         for r in results])
    goal_codes, goal_values = _encode([r.goal_id for r in results])
    feedback_codes, feedback_values = _encode(
        [r.feedback for r in results])

    rows = []
    for r in results:
        if not math.isfinite(float(r.overall_score)):
            raise ValueError("score must be a finite number")
        ts = _as_dt(getattr(r, "evaluated_at", None))
        rows.append({
            "outcome": outcome_codes[r.outcome.value],
            "score": float(r.overall_score),
            "feedback": feedback_codes[r.feedback],
            "feedback_type": feedback_type_codes[
                getattr(r.feedback_type, "value", str(r.feedback_type))],
            "goal": goal_codes[r.goal_id],
            "ts": ts.timestamp() if ts is not None else None,
            "replan": bool(r.replan_triggered),
            "escalation": bool(r.escalation_required),
            "human": bool(r.human_checkpoint),
        })
    params = {
        "rows": rows,
        "success_outcome": outcome_codes.get(
            EvaluationOutcome.SUCCESS.value, -1),
        "since": since_dt.timestamp() if since_dt is not None else None,
        "until": until_dt.timestamp() if until_dt is not None else None,
        "top_n": top_n,
    }
    try:
        result = default_client().call("report", GLOBAL_SPACE, params)
    except EvalReportRefusalError as exc:
        raise ValueError(str(exc)) from exc
    except Exception as exc:  # core unavailable: fail closed
        raise RuntimeError(f"eval report core unavailable: {exc}") from exc

    return EvaluationReport(
        total=int(result["total"]),
        outcome_distribution={
            outcome_values[item["code"]]: int(item["count"])
            for item in result["outcomes"]
        },
        success_rate=float(result["success_rate"]),
        avg_score=float(result["avg_score"]),
        replan_rate=float(result["replan_rate"]),
        escalation_rate=float(result["escalation_rate"]),
        human_checkpoint_rate=float(result["human_checkpoint_rate"]),
        feedback_by_type={
            feedback_type_values[item["code"]]: int(item["count"])
            for item in result["feedback_types"]
        },
        top_failures=[
            {"feedback": feedback_values[item["code"]],
             "count": int(item["count"])}
            for item in result["top_failures"]
        ],
        by_goal={
            goal_values[item["code"]]: {
                "total": int(item["total"]),
                "success": int(item["success"]),
                "avg_score": float(item["avg_score"]),
            }
            for item in result["by_goal"]
        },
        since=since_dt.isoformat() if since_dt else None,
        until=until_dt.isoformat() if until_dt else None,
        healthy=bool(result["healthy"]),
    )


def generate_report(
    evaluator: Optional[Any] = None,
    *,
    limit: int = 1000,
    since: Any = None,
    until: Any = None,
    top_n: int = 5,
) -> EvaluationReport:
    """Build a report from the (process-wide or injected) evaluator history."""
    ev = evaluator or get_evaluator()
    results = ev.get_evaluation_history(limit=limit)
    return build_evaluation_report(results, since=since, until=until, top_n=top_n)


def to_metrics(report: EvaluationReport) -> Dict[str, float]:
    """Flatten a report into gauge-friendly metrics (Phase 7 wires these to Prometheus)."""
    return {
        "evaluation_total": float(report.total),
        "evaluation_success_rate": report.success_rate,
        "evaluation_avg_score": report.avg_score,
        "evaluation_replan_rate": report.replan_rate,
        "evaluation_escalation_rate": report.escalation_rate,
        "evaluation_human_checkpoint_rate": report.human_checkpoint_rate,
    }


def render_report_markdown(report: EvaluationReport) -> str:
    """Human-readable Evaluation Report."""
    lines = [
        "# Evaluation Report",
        "",
        f"- generated_at: {report.generated_at}",
        f"- window: {report.since or '(all)'} → {report.until or '(now)'}",
        f"- total: {report.total}",
        f"- success_rate: {report.success_rate:.1%}",
        f"- avg_score: {report.avg_score:.3f}",
        f"- replan_rate: {report.replan_rate:.1%}  escalation_rate: {report.escalation_rate:.1%}"
        f"  human_checkpoint_rate: {report.human_checkpoint_rate:.1%}",
        f"- healthy: {report.is_healthy}",
        "",
        "## Outcomes",
    ]
    if report.outcome_distribution:
        for k, v in sorted(report.outcome_distribution.items()):
            lines.append(f"- {k}: {v}")
    else:
        lines.append("- (none)")
    lines += ["", "## Top failures"]
    if report.top_failures:
        for f in report.top_failures:
            lines.append(f"- [{f['count']}] {f['feedback']}")
    else:
        lines.append("- (none)")
    return "\n".join(lines)
