"""Evaluation Kernel — Outcome Evaluation + Feedback Loop

The Evaluation Kernel evaluates execution outcomes against intended goals,
provides feedback for improvement, triggers replanning when needed,
and supports escalation to human operators.

依据 Definition Lock §112: Evaluation Kernel 必须能够
- Evaluate outcomes against success criteria
- Generate structured feedback (success/partial/off_track/failed)
- Trigger replanning when criteria not met
- Escalate to human when off-track or failed
- Track evaluation history for learning
"""
from __future__ import annotations
from src.kernels._base import Kernel, KernelLifecycle

from dataclasses import dataclass, field
from datetime import datetime
from src._time import utc_now
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid
import threading

from src.common.feedback_value import (
    entry_fields_judged, entry_row_or_none, exact_id_or_none,
    history_limit_or_none, replan_fields_judged,
    replan_row_or_none, safe_value_summary)
from src.common.money_amount import finite_nonnegative
from src.common.ratio_value import unit_ratio
from src.common.retry_value import max_retries_or_default
from src.kernels._crosscutting import kernel_action


#: The ONLY re-execution state that counts as a successful replan.
#:
#: Deliberately a whitelist. A blacklist ("anything that is not FAILED") cannot
#: distinguish "succeeded" from "was cancelled by a human" or "is a state this
#: kernel has never heard of", and conflating those is how a re-plan reports
#: success while nothing was achieved.
REPLAN_SUCCESS_STATE = "completed"


def _state_value(state: Any) -> Optional[str]:
    """Reduce a run-state to its comparable string, or ``None`` if unknowable.

    ``AgentRunResult.state`` is ``AgentRunState``, a ``str``-mixin Enum. Two
    facts make the obvious comparison wrong in opposite directions:

    * ``str(AgentRunState.FAILED)`` is ``"AgentRunState.FAILED"`` because
      ``Enum`` supplies ``__str__`` — so ``str(state) == "failed"`` never
      matches a real runtime failure;
    * ``AgentRunState.FAILED == "failed"`` *is* ``True`` thanks to the ``str``
      mixin — so a direct ``==`` happens to work but silently depends on the
      mixin, and would break for a plain ``Enum``.

    Reading ``.value`` when present and comparing the raw value otherwise makes
    both shapes agree and keeps this kernel from importing the ``ai`` layer
    (layering stays clean). Anything without a usable value returns ``None``,
    which the caller's whitelist comparison treats as failure — fail closed.
    """
    if state is None:
        return None
    value = getattr(state, "value", None)
    if isinstance(value, str):
        return value
    if isinstance(state, str):
        return state
    return None


class EvaluationOutcome(str, Enum):
    """Evaluation outcome categories."""
    SUCCESS = "success"          # All criteria met
    PARTIAL = "partial"          # Most criteria met, minor gaps
    OFF_TRACK = "off_track"      # Significant deviation, needs replan
    FAILED = "failed"            # Critical failure, needs human
    NEEDS_HUMAN = "needs_human"  # Explicit human decision required


class EvaluationScope(str, Enum):
    """Evaluation scope L0-L7."""
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"
    L6 = "L6"
    L7 = "L7"


class FeedbackType(str, Enum):
    """Types of feedback."""
    POSITIVE = "positive"      # Reinforce behavior
    CORRECTIVE = "corrective"  # Adjust approach
    WARNING = "warning"        # Potential issue
    CRITICAL = "critical"      # Immediate action needed


@dataclass
class EvaluationCriteria:
    """Criteria for evaluating outcomes."""
    success_threshold: float = 0.9      # Score >= this = SUCCESS
    partial_threshold: float = 0.7      # Score >= this = PARTIAL
    off_track_threshold: float = 0.4    # Score >= this = OFF_TRACK
    # Below off_track_threshold = FAILED
    max_retries: int = 3
    require_all_critical: bool = True   # All critical criteria must pass
    custom_weights: Dict[str, float] = field(default_factory=dict)  # criterion -> weight

    def __post_init__(self) -> None:
        self.max_retries = max_retries_or_default(self.max_retries)
        for name in ("success_threshold", "partial_threshold",
                     "off_track_threshold"):
            value = unit_ratio(getattr(self, name))
            if value is None:
                raise ValueError(f"{name} must be a finite ratio in [0, 1]")
            setattr(self, name, value)
        weights: Dict[str, float] = {}
        for name, raw in dict(self.custom_weights or {}).items():
            weight = finite_nonnegative(raw)
            if weight is None:
                raise ValueError(
                    f"custom weight {name!r} must be finite and >= 0")
            weights[str(name)] = weight
        self.custom_weights = weights


@dataclass
class CriterionResult:
    """Result for a single evaluation criterion."""
    name: str
    description: str
    expected: Any
    actual: Any
    passed: bool
    score: float  # 0.0 - 1.0
    weight: float = 1.0
    critical: bool = False
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvaluationResult:
    """Complete evaluation result."""
    evaluation_id: str
    goal_id: str
    task_id: Optional[str]
    outcome: EvaluationOutcome
    overall_score: float  # 0.0 - 1.0
    criteria_results: List[CriterionResult]
    feedback: str
    feedback_type: FeedbackType
    replan_triggered: bool = False
    escalation_required: bool = False
    human_checkpoint: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    #: User-facing conclusion synthesized from the REAL task outputs. Empty
    #: means "not synthesized yet"; consumers must not invent one in that case.
    summary: str = ""
    evaluated_at: datetime = field(default_factory=utc_now)
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def is_success(self) -> bool:
        return self.outcome == EvaluationOutcome.SUCCESS

    @property
    def is_failure(self) -> bool:
        return self.outcome in (EvaluationOutcome.FAILED, EvaluationOutcome.NEEDS_HUMAN)


@dataclass
class FeedbackEntry:
    """Structured feedback for learning."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    evaluation_id: str = ""
    goal_id: str = ""
    task_id: Optional[str] = None
    feedback_type: FeedbackType = FeedbackType.CORRECTIVE
    message: str = ""
    suggested_actions: List[str] = field(default_factory=list)
    priority: int = 0  # Higher = more urgent
    applied: bool = False
    applied_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        judged = entry_fields_judged(vars(self), FeedbackType)
        if judged is None:
            raise ValueError("invalid feedback entry")
        for name, value in judged.items():
            object.__setattr__(self, name, value)


@dataclass
class ReplanRequest:
    """Request for replanning."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    evaluation_id: str = ""
    goal_id: str = ""
    reason: str = ""
    failed_criteria: List[str] = field(default_factory=list)
    suggested_changes: List[str] = field(default_factory=list)
    priority: int = 0
    status: str = "pending"  # pending, approved, rejected, executed
    created_at: datetime = field(default_factory=utc_now)
    executed_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        judged = replan_fields_judged(vars(self))
        if judged is None:
            raise ValueError("invalid replan request")
        for name, value in judged.items():
            object.__setattr__(self, name, value)


class Evaluator(Kernel):
    """Evaluates outcomes against criteria."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(
        self,
        criteria: Optional[EvaluationCriteria] = None,
        replan_executor: Optional[Callable[[str], Any]] = None,
    ) -> None:
        self.criteria = criteria or EvaluationCriteria()
        self._evaluation_history: List[EvaluationResult] = []
        self._feedback_history: List[FeedbackEntry] = []
        self._replan_requests: List[ReplanRequest] = []
        self._replan_executor = replan_executor
        self._lock = threading.RLock()

    def set_replan_executor(self, executor: Optional[Callable[[str], Any]]) -> None:
        """Wire the real re-execution path (AgentRuntime.replan) into this kernel.

        Without it ``execute_replan`` cannot re-run anything and must report
        failure honestly instead of flipping status. This mirrors the
        ``capability_executor`` injection seam on ``ExecutionEngine``: the
        evaluation kernel stays layering-clean and depends only on a callable.
        """
        self._replan_executor = executor

    @kernel_action("evaluation.evaluate")
    def evaluate(
        self,
        intended_goal: Dict[str, Any],
        actual_outcome: Dict[str, Any],
        criteria: Optional[EvaluationCriteria] = None,
        scope: str = "L1",
        correlation_id: Optional[str] = None,
        task_id: Optional[str] = None
    ) -> EvaluationResult:
        """Evaluate actual outcome against intended goal."""
        if type(intended_goal) is not dict \
                or type(actual_outcome) is not dict:
            raise ValueError("invalid evaluation input")
        eval_criteria = self._judged_criteria(
            criteria if criteria is not None else self.criteria)
        goal_id = exact_id_or_none(intended_goal.get("id")) \
            or str(uuid.uuid4())[:8]
        task_id = exact_id_or_none(task_id)
        correlation_id = exact_id_or_none(correlation_id)

        # Compute criterion results
        criterion_results = self._evaluate_criteria(
            intended_goal, actual_outcome, eval_criteria
        )

        # Calculate overall score
        overall_score = self._calculate_overall_score(criterion_results, eval_criteria)

        # Determine outcome
        outcome = self._determine_outcome(overall_score, criterion_results, eval_criteria)

        # Alignment reality-check. The criteria comparison above knows nothing
        # about whether the work actually executed. A goal with no declared
        # success criteria is "trivially SUCCESS" by _determine_outcome (an
        # empty criterion set means nothing was violated), but if the actual
        # execution reported failed tasks the goal did NOT succeed. Reporting
        # SUCCESS there is exactly the "reports success, did nothing / failed"
        # failure class this kernel must not have. Reconcile the verdict with
        # what actually happened -- only when the caller supplied it, so
        # generic callers that pass no execution state are unaffected.
        failed = self._task_list(actual_outcome.get("failed"))
        completed = self._task_list(actual_outcome.get("completed"))
        if failed and outcome == EvaluationOutcome.SUCCESS:
            outcome = (
                EvaluationOutcome.FAILED if not completed
                else EvaluationOutcome.PARTIAL
            )

        # Generate feedback
        feedback, feedback_type = self._generate_feedback(
            outcome, overall_score, criterion_results, eval_criteria
        )

        # Check for replan/escalation
        replan_triggered = outcome in (EvaluationOutcome.OFF_TRACK, EvaluationOutcome.FAILED)
        escalation_required = outcome in (EvaluationOutcome.FAILED, EvaluationOutcome.NEEDS_HUMAN)
        human_checkpoint = outcome == EvaluationOutcome.NEEDS_HUMAN or (
            outcome == EvaluationOutcome.FAILED and eval_criteria.require_all_critical
        )

        # Create result
        result = EvaluationResult(
            evaluation_id=str(uuid.uuid4())[:8],
            goal_id=goal_id,
            task_id=task_id,
            outcome=outcome,
            overall_score=overall_score,
            criteria_results=criterion_results,
            feedback=feedback,
            feedback_type=feedback_type,
            replan_triggered=replan_triggered,
            escalation_required=escalation_required,
            human_checkpoint=human_checkpoint,
            correlation_id=correlation_id or str(uuid.uuid4()),
        )

        # Store
        with self._lock:
            self._evaluation_history.append(result)
            # Keep last 1000 evaluations
            if len(self._evaluation_history) > 1000:
                self._evaluation_history = self._evaluation_history[-1000:]

        # Generate feedback entries
        self._create_feedback_entries(result, criterion_results)

        # Create replan request if needed
        if replan_triggered:
            self._create_replan_request(result, criterion_results)

        return result

    @staticmethod
    def _task_list(value: Any) -> list:
        # Exact list/tuple counts; a bare exact string is one task;
        # garbage containers never fabricate a downgrade.
        if type(value) in (list, tuple):
            return list(value)
        if type(value) is str and value:
            return [value]
        return []

    @staticmethod
    def _judged_criteria(criteria: Any) -> EvaluationCriteria:
        # Re-judge at use: a tampered criteria object (threshold
        # flipped to "false", evil weights) refuses neutrally
        # instead of crashing or silently changing the verdict.
        if type(criteria) is not EvaluationCriteria:
            raise ValueError("invalid evaluation criteria")
        values = vars(criteria)
        thresholds = {}
        for name in ("success_threshold", "partial_threshold",
                     "off_track_threshold"):
            raw = values.get(name)
            if type(raw) not in (int, float) \
                    or not 0.0 <= float(raw) <= 1.0:
                raise ValueError("invalid evaluation criteria")
            thresholds[name] = float(raw)
        weights = values.get("custom_weights")
        if type(weights) is not dict or len(weights) > 1000:
            raise ValueError("invalid evaluation criteria")
        judged_weights = {}
        for name, raw in weights.items():
            if exact_id_or_none(name) is None \
                    or type(raw) not in (int, float) \
                    or not 0.0 <= float(raw) < float("inf"):
                raise ValueError("invalid evaluation criteria")
            judged_weights[name] = float(raw)
        if type(values.get("require_all_critical")) is not bool:
            raise ValueError("invalid evaluation criteria")
        judged = object.__new__(EvaluationCriteria)
        judged.success_threshold = thresholds["success_threshold"]
        judged.partial_threshold = thresholds["partial_threshold"]
        judged.off_track_threshold = thresholds[
            "off_track_threshold"]
        judged.max_retries = max_retries_or_default(
            values.get("max_retries"))
        judged.require_all_critical = values["require_all_critical"]
        judged.custom_weights = judged_weights
        return judged

    def _evaluate_criteria(
        self,
        intended: Dict[str, Any],
        actual: Dict[str, Any],
        criteria: EvaluationCriteria
    ) -> List[CriterionResult]:
        """Evaluate each criterion."""
        results = []

        # Default criteria from intended goal
        expected_outputs = intended.get("expected_outputs", {})
        success_criteria = intended.get("success_criteria", {})
        if type(expected_outputs) is not dict \
                or type(success_criteria) is not dict \
                or len(expected_outputs) + len(success_criteria) > 1000:
            raise ValueError("invalid evaluation criteria")

        # Combine all criteria
        all_criteria = {**expected_outputs, **success_criteria}
        for name in all_criteria:
            if exact_id_or_none(name) is None:
                raise ValueError("invalid evaluation criteria")

        for name, expected in all_criteria.items():
            actual_value = actual.get(name)
            weight = criteria.custom_weights.get(name, 1.0)
            # Criticality is derived from the explicit "critical_" naming
            # convention, NOT from require_all_critical (which only governs
            # whether failed critical criteria force a FAILED outcome).
            critical = name.startswith("critical_")

            passed, score = self._compare_values(expected, actual_value)

            result = CriterionResult(
                name=name,
                description=f"Check {name}",
                expected=expected,
                actual=actual_value,
                passed=passed,
                score=score,
                weight=weight,
                critical=critical,
            )
            results.append(result)

        return results

    def _compare_values(self, expected: Any, actual: Any,
                        _depth: int = 0) -> tuple:
        """Compare expected vs actual. Returns (passed, score).

        Exact types only (feedback-check): bool is not a numeric
        pass, NaN/inf never score, and evil __eq__/str/container
        hooks never run -- garbage simply fails the criterion.
        """
        if actual is None or _depth > 8:
            return False, 0.0
        if type(expected) is bool or type(actual) is bool:
            same = type(expected) is type(actual) \
                and expected is actual
            return same, 1.0 if same else 0.0
        if type(expected) in (int, float) \
                and type(actual) in (int, float):
            exp, act = float(expected), float(actual)
            if exp != exp or act != act \
                    or exp in (float("inf"), float("-inf")) \
                    or act in (float("inf"), float("-inf")):
                return False, 0.0
            if exp == act:
                return True, 1.0
            if exp == 0:
                return False, 0.0
            diff = abs(exp - act) / abs(exp)
            score = max(0.0, 1.0 - diff)
            return score >= 0.9, score
        if type(expected) is str and type(actual) is str:
            if len(expected) > 100000 or len(actual) > 100000:
                return False, 0.0
            if expected.lower() == actual.lower():
                return True, 1.0
            expected_words = set(expected.lower().split())
            actual_words = set(actual.lower().split())
            if expected_words:
                overlap = len(expected_words & actual_words) \
                    / len(expected_words)
                return overlap >= 0.8, overlap
            return False, 0.0
        if type(expected) in (list, tuple, set, frozenset) \
                and type(actual) in (list, tuple, set, frozenset):
            if len(expected) > 10000 or len(actual) > 10000:
                return False, 0.0

            def _scalars(items):
                out = set()
                for item in items:
                    if type(item) not in (str, int, float, bool) \
                            or (type(item) is float
                                and item != item):
                        return None
                    out.add((type(item).__name__, item))
                return out
            expected_set = _scalars(expected)
            actual_set = _scalars(actual)
            if expected_set is None or actual_set is None:
                return False, 0.0
            if not expected_set:
                return True, 1.0
            overlap = len(expected_set & actual_set) \
                / len(expected_set)
            return overlap >= 0.8, overlap
        if type(expected) is dict and type(actual) is dict:
            if len(expected) > 1000 or len(actual) > 1000:
                return False, 0.0
            matched = 0
            for key, value in expected.items():
                if type(key) is not str:
                    return False, 0.0
                if key in actual:
                    passed, _ = self._compare_values(
                        value, actual[key], _depth + 1)
                    if passed:
                        matched += 1
            score = matched / len(expected) if expected else 1.0
            return score >= 0.9, score
        if type(expected) is type(actual) \
                and type(expected) in (str, int, float):
            same = expected == actual
            return same, 1.0 if same else 0.0
        return False, 0.0

    def _calculate_overall_score(
        self,
        criterion_results: List[CriterionResult],
        criteria: EvaluationCriteria
    ) -> float:
        """Calculate weighted overall score."""
        if not criterion_results:
            return 0.0

        total_weight = sum(c.weight for c in criterion_results)
        if total_weight == 0:
            return 0.0

        weighted_sum = sum(c.score * c.weight for c in criterion_results)
        score = weighted_sum / total_weight
        if score != score or score in (float("inf"), float("-inf")):
            return 0.0
        return max(0.0, min(1.0, score))

    def _determine_outcome(
        self,
        overall_score: float,
        criterion_results: List[CriterionResult],
        criteria: EvaluationCriteria
    ) -> EvaluationOutcome:
        """Determine evaluation outcome from score and criteria."""
        # An empty criteria set means nothing was violated: trivially SUCCESS.
        if not criterion_results:
            return EvaluationOutcome.SUCCESS

        # Check critical criteria
        critical_failed = any(
            c.critical and not c.passed
            for c in criterion_results
        )

        # Any explicitly-marked critical criterion that fails forces a FAILED
        # outcome with escalation, regardless of require_all_critical.
        if critical_failed:
            return EvaluationOutcome.FAILED

        if overall_score >= criteria.success_threshold:
            return EvaluationOutcome.SUCCESS
        elif overall_score >= criteria.partial_threshold:
            return EvaluationOutcome.PARTIAL
        elif overall_score >= criteria.off_track_threshold:
            return EvaluationOutcome.OFF_TRACK
        else:
            return EvaluationOutcome.FAILED

    def _generate_feedback(
        self,
        outcome: EvaluationOutcome,
        score: float,
        criterion_results: List[CriterionResult],
        criteria: EvaluationCriteria
    ) -> tuple:
        """Generate human-readable feedback."""
        passed = sum(1 for c in criterion_results if c.passed)
        total = len(criterion_results)
        failed_criteria = [c.name for c in criterion_results if not c.passed]

        if outcome == EvaluationOutcome.SUCCESS:
            feedback = f"✅ Success: {passed}/{total} criteria met (score: {score:.2f})"
            feedback_type = FeedbackType.POSITIVE
        elif outcome == EvaluationOutcome.PARTIAL:
            feedback = f"⚠️ Partial: {passed}/{total} criteria met (score: {score:.2f}). Failed: {', '.join(failed_criteria)}"
            feedback_type = FeedbackType.CORRECTIVE
        elif outcome == EvaluationOutcome.OFF_TRACK:
            feedback = f"🔄 Off-track: {passed}/{total} criteria met (score: {score:.2f}). Failed: {', '.join(failed_criteria)}. Replan recommended."
            feedback_type = FeedbackType.WARNING
        else:  # FAILED or NEEDS_HUMAN
            feedback = f"❌ Failed: {passed}/{total} criteria met (score: {score:.2f}). Failed: {', '.join(failed_criteria)}. Human intervention required."
            feedback_type = FeedbackType.CRITICAL

        return feedback, feedback_type

    def _create_feedback_entries(self, result: EvaluationResult, criterion_results: List[CriterionResult]) -> None:
        """Create structured feedback entries."""
        with self._lock:
            # Overall feedback
            fb = FeedbackEntry(
                evaluation_id=result.evaluation_id,
                goal_id=result.goal_id,
                task_id=result.task_id,
                feedback_type=result.feedback_type,
                message=result.feedback,
                priority=10 if result.escalation_required else (5 if result.replan_triggered else 1),
            )
            self._feedback_history.append(fb)

            # Per-criterion feedback for failures
            for c in criterion_results:
                if not c.passed:
                    fb = FeedbackEntry(
                        evaluation_id=result.evaluation_id,
                        goal_id=result.goal_id,
                        task_id=result.task_id,
                        feedback_type=FeedbackType.CORRECTIVE,
                        message=(
                            f"Criterion '{c.name}' failed: expected "
                            f"{safe_value_summary(c.expected)}, got "
                            f"{safe_value_summary(c.actual)}"),
                        suggested_actions=[f"Adjust {c.name} to match expected value"],
                        priority=8 if c.critical else 3,
                    )
                    self._feedback_history.append(fb)
            if len(self._feedback_history) > 1000:
                self._feedback_history = \
                    self._feedback_history[-1000:]

    def _create_replan_request(self, result: EvaluationResult, criterion_results: List[CriterionResult]) -> None:
        """Create replan request for off-track/failed evaluations."""
        with self._lock:
            failed = [c.name for c in criterion_results if not c.passed]

            replan = ReplanRequest(
                evaluation_id=result.evaluation_id,
                goal_id=result.goal_id,
                reason=f"Evaluation {result.outcome.value}: {result.feedback}",
                failed_criteria=failed,
                suggested_changes=self._suggest_changes(result, criterion_results),
                priority=10 if result.escalation_required else 5,
            )
            self._replan_requests.append(replan)
            if len(self._replan_requests) > 1000:
                self._replan_requests = self._replan_requests[-1000:]

    def _suggest_changes(
        self,
        result: EvaluationResult,
        criterion_results: List[CriterionResult]
    ) -> List[str]:
        """Suggest changes for replanning."""
        suggestions = []

        if result.outcome == EvaluationOutcome.OFF_TRACK:
            suggestions.append("Review task decomposition - may need finer granularity")
            suggestions.append("Consider alternative capabilities for failed criteria")
            suggestions.append("Increase resource allocation for struggling tasks")

        if result.outcome == EvaluationOutcome.FAILED:
            suggestions.append("Escalate to human operator for decision")
            suggestions.append("Review goal feasibility - may need scope reduction")
            suggestions.append("Check capability availability and versions")

        return suggestions

    def _feedback_rows(self) -> List[FeedbackEntry]:
        # Judged copies only; tampered rows skipped, never
        # rewritten or deleted (feedback-check).
        if type(self._feedback_history) is not list:
            return []
        rows = []
        for row in list(self._feedback_history):
            judged = entry_row_or_none(row, FeedbackEntry,
                                       FeedbackType)
            if judged is not None:
                rows.append(FeedbackEntry(**judged))
        return rows

    def _replan_rows(self) -> List[ReplanRequest]:
        if type(self._replan_requests) is not list:
            return []
        rows = []
        for row in list(self._replan_requests):
            judged = replan_row_or_none(row, ReplanRequest)
            if judged is not None:
                rows.append(ReplanRequest(**judged))
        return rows

    def get_evaluation_history(
        self,
        goal_id: Optional[str] = None,
        outcome: Optional[EvaluationOutcome] = None,
        limit: int = 100
    ) -> List[EvaluationResult]:
        """Get evaluation history with filters."""
        judged_limit = history_limit_or_none(limit)
        if judged_limit is None or judged_limit == 0:
            return []
        if goal_id is not None and exact_id_or_none(goal_id) is None:
            return []
        if outcome is not None \
                and type(outcome) is not EvaluationOutcome:
            if type(outcome) is str:
                try:
                    outcome = EvaluationOutcome(outcome)
                except ValueError:
                    return []
            else:
                return []
        with self._lock:
            if type(self._evaluation_history) is not list:
                return []
            results = [r for r in self._evaluation_history
                       if type(r) is EvaluationResult
                       and type(r.goal_id) is str
                       and type(r.outcome) is EvaluationOutcome]
            if goal_id:
                results = [r for r in results
                           if r.goal_id == goal_id]
            if outcome:
                results = [r for r in results
                           if r.outcome == outcome]
            return results[-judged_limit:]

    def get_feedback_history(
        self,
        goal_id: Optional[str] = None,
        feedback_type: Optional[FeedbackType] = None,
        unapplied_only: bool = False,
        limit: int = 100
    ) -> List[FeedbackEntry]:
        """Get feedback history with filters (judged copies)."""
        judged_limit = history_limit_or_none(limit)
        if judged_limit is None or judged_limit == 0:
            return []
        if goal_id is not None and exact_id_or_none(goal_id) is None:
            return []
        if feedback_type is not None \
                and type(feedback_type) is not FeedbackType:
            if type(feedback_type) is str:
                try:
                    feedback_type = FeedbackType(feedback_type)
                except ValueError:
                    return []
            else:
                return []
        with self._lock:
            feedback = self._feedback_rows()
            if goal_id:
                feedback = [f for f in feedback
                            if f.goal_id == goal_id]
            if feedback_type:
                feedback = [f for f in feedback
                            if f.feedback_type == feedback_type]
            if unapplied_only is True:
                feedback = [f for f in feedback if not f.applied]
            return feedback[-judged_limit:]

    def get_replan_requests(
        self,
        goal_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[ReplanRequest]:
        """Get replan requests with filters (judged copies)."""
        judged_limit = history_limit_or_none(limit)
        if judged_limit is None or judged_limit == 0:
            return []
        if goal_id is not None and exact_id_or_none(goal_id) is None:
            return []
        if status is not None and status not in (
                "pending", "approved", "rejected", "executed"):
            return []
        with self._lock:
            requests = self._replan_rows()
            if goal_id:
                requests = [r for r in requests
                            if r.goal_id == goal_id]
            if status:
                requests = [r for r in requests
                            if r.status == status]
            return requests[-judged_limit:]

    @kernel_action("evaluation.apply_feedback")
    def apply_feedback(self, feedback_id: str) -> bool:
        """Mark feedback as applied (once; repeat is a no-op)."""
        wanted = exact_id_or_none(feedback_id)
        if wanted is None:
            return False
        with self._lock:
            if type(self._feedback_history) is not list:
                return False
            for fb in self._feedback_history:
                judged = entry_row_or_none(fb, FeedbackEntry,
                                           FeedbackType)
                if judged is not None and judged["id"] == wanted:
                    if judged["applied"]:
                        return False
                    fb.applied = True
                    fb.applied_at = utc_now()
                    return True
        return False

    @kernel_action("evaluation.approve_replan")
    def approve_replan(self, replan_id: str) -> bool:
        """Approve a replan request (pending only)."""
        wanted = exact_id_or_none(replan_id)
        if wanted is None:
            return False
        with self._lock:
            if type(self._replan_requests) is not list:
                return False
            for r in self._replan_requests:
                judged = replan_row_or_none(r, ReplanRequest)
                if judged is not None and judged["id"] == wanted:
                    if judged["status"] != "pending":
                        return False
                    r.status = "approved"
                    return True
        return False

    @kernel_action("evaluation.execute_replan")
    def execute_replan(self, replan_id: str) -> bool:
        """Actually re-execute the failed goal through the wired runtime.

        Previously this only flipped ``r.status = "executed"`` (a status-flip
        stub that never re-ran the goal). Now it routes to ``_replan_executor``
        (set by :meth:`set_replan_executor`, normally wired to
        ``AgentRuntime.replan`), and only marks the request executed — and
        returns ``True`` — when the re-execution genuinely succeeds. If no
        executor is wired, or the re-execution fails, it returns ``False``
        honestly and leaves the status untouched (never claims success while
        failing).
        """
        wanted = exact_id_or_none(replan_id)
        if wanted is None:
            return False
        with self._lock:
            target: Optional[ReplanRequest] = None
            if type(self._replan_requests) is not list:
                return False
            for r in self._replan_requests:
                judged = replan_row_or_none(r, ReplanRequest)
                if judged is not None and judged["id"] == wanted:
                    target = r
                    break
            if target is None:
                return False

            executor = self._replan_executor
            if executor is None:
                # No runtime wired: re-execution is impossible. Honest failure.
                return False

            try:
                result = executor(target.goal_id)
            except Exception:
                return False

            # Success is a WHITELIST, not a blacklist.
            #
            # The previous test was ``str(state) == "failed"`` with a comment
            # claiming a str-Enum compares robustly. It does not:
            # ``str(AgentRunState.FAILED)`` is ``"AgentRunState.FAILED"`` (Enum
            # defines ``__str__``), while ``AgentRunState.FAILED == "failed"`` is
            # True (str mixin). So the real runtime's FAILED result sailed past
            # the check and ``execute_replan`` returned True with
            # ``status="executed"`` for a goal that failed again and did no
            # work -- the exact "reports success, did nothing" class this method
            # was written to prevent. The regression test missed it because it
            # fed a bare string ``"failed"``, never the enum the runtime
            # actually returns.
            #
            # A blacklist also cannot express the other half of the contract:
            # CANCELLED means a human stopped the goal, so re-running it would
            # override a sovereign decision, and it must not read as success.
            # Only an explicit COMPLETED -- extracted via ``.value`` so a
            # str-Enum and a plain string agree -- counts, and anything this
            # kernel does not recognise fails closed.
            state = getattr(result, "state", None)
            if _state_value(state) != REPLAN_SUCCESS_STATE:
                return False

            target.status = "executed"
            target.executed_at = utc_now()
            return True

    def stats(self) -> Dict[str, Any]:
        """Get evaluator statistics (judged rows only)."""
        with self._lock:
            by_outcome = {}
            evaluations = []
            if type(self._evaluation_history) is list:
                evaluations = [
                    r for r in self._evaluation_history
                    if type(r) is EvaluationResult
                    and type(r.outcome) is EvaluationOutcome]
            for r in evaluations:
                by_outcome[r.outcome.value] = \
                    by_outcome.get(r.outcome.value, 0) + 1
            feedback = self._feedback_rows()
            replans = self._replan_rows()
            return {
                "total_evaluations": len(evaluations),
                "by_outcome": by_outcome,
                "total_feedback": len(feedback),
                "unapplied_feedback": sum(
                    1 for f in feedback if not f.applied),
                "total_replan_requests": len(replans),
                "pending_replans": sum(
                    1 for r in replans if r.status == "pending"),
            }


# Global evaluator instance
_global_evaluator: Optional[Evaluator] = None
_global_lock = threading.Lock()


def get_evaluator(criteria: Optional[EvaluationCriteria] = None) -> Evaluator:
    """Get or create the global evaluator."""
    global _global_evaluator
    if _global_evaluator is None:
        with _global_lock:
            if _global_evaluator is None:
                _global_evaluator = Evaluator(criteria)
                _global_evaluator.initialize()  # 存在即 READY：构造完成即视为就绪
    return _global_evaluator


# Convenience functions
def evaluate_outcome(
    intended_goal: Dict[str, Any],
    actual_outcome: Dict[str, Any],
    criteria: Optional[EvaluationCriteria] = None,
    scope: str = "L1",
    correlation_id: Optional[str] = None,
    task_id: Optional[str] = None
) -> EvaluationResult:
    """Evaluate an outcome."""
    return get_evaluator(criteria).evaluate(
        intended_goal, actual_outcome, criteria, scope, correlation_id, task_id
    )


def create_evaluation_criteria(
    success_threshold: float = 0.9,
    partial_threshold: float = 0.7,
    off_track_threshold: float = 0.4,
    max_retries: int = 3,
    require_all_critical: bool = True,
    custom_weights: Optional[Dict[str, float]] = None
) -> EvaluationCriteria:
    """Create evaluation criteria."""
    return EvaluationCriteria(
        success_threshold=success_threshold,
        partial_threshold=partial_threshold,
        off_track_threshold=off_track_threshold,
        max_retries=max_retries,
        require_all_critical=require_all_critical,
        custom_weights=custom_weights or {},
    )


def get_evaluation_history(
    goal_id: Optional[str] = None,
    outcome: Optional[EvaluationOutcome] = None,
    limit: int = 100
) -> List[EvaluationResult]:
    """Get evaluation history."""
    return get_evaluator().get_evaluation_history(goal_id, outcome, limit)


def get_feedback_history(
    goal_id: Optional[str] = None,
    feedback_type: Optional[FeedbackType] = None,
    unapplied_only: bool = False,
    limit: int = 100
) -> List[FeedbackEntry]:
    """Get feedback history."""
    return get_evaluator().get_feedback_history(goal_id, feedback_type, unapplied_only, limit)
