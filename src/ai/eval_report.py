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

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src._time import utc_now
from src.common.quality_value import (
    MAX_LIMIT,
    MAX_TOP_N,
    bounded_count,
    finite_metric,
    markdown_line,
    score_or_raise,
)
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
    """Identity-encode values to codes in first-appearance order.

    Unhashable garbage values get their own code by identity and
    decode back as-is; they never crash the report or repr-ride.
    """
    codes: Dict[Any, int] = {}
    decoded: List[Any] = []
    for value in values:
        try:
            key = ("v", value)
            hash(key)
        except TypeError:
            key = ("id", id(value))
        if key not in codes:
            codes[key] = len(decoded)
            decoded.append(value)
    return codes, decoded


def _code(codes: Dict[Any, int], value: Any) -> int:
    try:
        key = ("v", value)
        hash(key)
    except TypeError:
        key = ("id", id(value))
    return codes[key]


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

    if not isinstance(results, (list, tuple)):
        raise TypeError("results must be a list")
    results = list(results)
    top_n = bounded_count(top_n, maximum=MAX_TOP_N, name="top_n")
    since_dt, until_dt = _as_dt(since), _as_dt(until)

    outcome_codes, outcome_values = _encode(
        [
            getattr(r.outcome, "value", None)
            if isinstance(getattr(r.outcome, "value", None), str)
            else ""
            for r in results
        ]
    )
    feedback_type_codes, feedback_type_values = _encode(
        [
            getattr(r.feedback_type, "value", None)
            if isinstance(getattr(r.feedback_type, "value", None), str)
            else ""
            for r in results
        ]
    )
    goal_codes, goal_values = _encode([r.goal_id for r in results])
    feedback_codes, feedback_values = _encode([r.feedback for r in results])

    rows = []
    for r in results:
        score = score_or_raise(r.overall_score)
        ts = _as_dt(getattr(r, "evaluated_at", None))
        rows.append({
            "outcome": _code(outcome_codes, getattr(
                r.outcome, "value", None) if isinstance(
                getattr(r.outcome, "value", None), str) else ""),
            "score": score,
            "feedback": _code(feedback_codes, r.feedback),
            "feedback_type": _code(feedback_type_codes, getattr(
                r.feedback_type, "value", None) if isinstance(
                getattr(r.feedback_type, "value", None), str) else ""),
            "goal": _code(goal_codes, r.goal_id),
            "ts": ts.timestamp() if ts is not None else None,
            "replan": r.replan_triggered is True,
            "escalation": r.escalation_required is True,
            "human": r.human_checkpoint is True,
        })
    params = {
        "rows": rows,
        "success_outcome": outcome_codes.get(
            ("v", EvaluationOutcome.SUCCESS.value), -1),
        "since": since_dt.timestamp() if since_dt is not None else None,
        "until": until_dt.timestamp() if until_dt is not None else None,
        "top_n": top_n,
    }
    try:
        result = default_client().call("report", GLOBAL_SPACE, params)
    except EvalReportRefusalError as exc:
        raise ValueError(str(exc)) from exc
    except Exception as exc:  # core unavailable: fail closed
        raise RuntimeError(
            "eval report core unavailable: "
            f"{type(exc).__name__}") from exc
    from src.common.report_value import judged_eval_report
    result = judged_eval_report(
        result, outcomes=len(outcome_values),
        feedback_types=len(feedback_type_values),
        feedbacks=len(feedback_values), goals=len(goal_values),
        staged_total=len(results))
    if result is None:
        raise RuntimeError("eval report core returned invalid verdict")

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
        healthy=result["healthy"],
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
    limit = bounded_count(limit, maximum=MAX_LIMIT, name="limit")
    ev = evaluator if evaluator is not None else get_evaluator()
    results = ev.get_evaluation_history(limit=limit)
    return build_evaluation_report(results, since=since, until=until, top_n=top_n)


def to_metrics(report: EvaluationReport) -> Dict[str, float]:
    """Flatten a report into gauge-friendly metrics (Phase 7 wires these to Prometheus)."""
    return {
        "evaluation_total": finite_metric(report.total),
        "evaluation_success_rate": finite_metric(report.success_rate),
        "evaluation_avg_score": finite_metric(report.avg_score),
        "evaluation_replan_rate": finite_metric(report.replan_rate),
        "evaluation_escalation_rate": finite_metric(report.escalation_rate),
        "evaluation_human_checkpoint_rate": finite_metric(
            report.human_checkpoint_rate),
    }


def render_report_markdown(report: EvaluationReport) -> str:
    """Human-readable Evaluation Report."""
    lines = [
        "# Evaluation Report",
        "",
        f"- generated_at: {markdown_line(report.generated_at)}",
        f"- window: {markdown_line(report.since) or '(all)'}"
        f" → {markdown_line(report.until) or '(now)'}",
        f"- total: {report.total}",
        f"- success_rate: {finite_metric(report.success_rate):.1%}",
        f"- avg_score: {finite_metric(report.avg_score):.3f}",
        f"- replan_rate: {finite_metric(report.replan_rate):.1%}  escalation_rate: {finite_metric(report.escalation_rate):.1%}"
        f"  human_checkpoint_rate: {finite_metric(report.human_checkpoint_rate):.1%}",
        f"- healthy: {report.is_healthy}",
        "",
        "## Outcomes",
    ]
    if report.outcome_distribution:
        for k, v in sorted(report.outcome_distribution.items()):
            lines.append(f"- {markdown_line(k)}: {finite_metric(v):.0f}")
    else:
        lines.append("- (none)")
    lines += ["", "## Top failures"]
    if report.top_failures:
        for f in report.top_failures:
            lines.append(
                f"- [{finite_metric(f.get('count')):.0f}] "
                f"{markdown_line(f.get('feedback'))}")
    else:
        lines.append("- (none)")
    return "\n".join(lines)
