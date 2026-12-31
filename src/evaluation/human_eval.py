"""Human Evaluation Interface for the evaluation framework.

Provides human evaluation task creation, annotation assignment,
inter-annotator agreement calculation, quality control, and
adjudication workflows.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from src.common.descriptive_stats import mean_sample_std


class AnnotationStatus(str, Enum):
    """Annotation task status."""

    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    REVIEWED = "reviewed"
    ADJUDICATED = "adjudicated"
    REJECTED = "rejected"


class AnnotationPriority(str, Enum):
    """Annotation priority levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AnnotationGuidelines:
    """Annotation guidelines document.

    Attributes:
        guideline_id: Unique guideline identifier
        title: Guideline title
        content: Full guideline text/content
        criteria: List of evaluation criteria
        examples: Annotated examples for reference
        version: Guideline version
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    guideline_id: str = field(default_factory=lambda: str(uuid4()))
    title: str = ""
    content: str = ""
    criteria: List[str] = field(default_factory=list)
    examples: List[Dict[str, Any]] = field(default_factory=list)
    version: str = "1.0.0"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class AnnotationTask:
    """A single human annotation task.

    Attributes:
        task_id: Unique task identifier
        evaluation_id: Parent evaluation ID
        item_id: Item being annotated
        item_data: Data for the item to annotate
        criteria: List of evaluation criteria
        assigned_to: Annotator assigned to this task
        status: Current status
        priority: Task priority
        annotations: List of submitted annotations
        deadline: Deadline for completion
        created_at: Creation timestamp
        submitted_at: Submission timestamp
        metadata: Additional metadata
    """

    task_id: str = field(default_factory=lambda: str(uuid4()))
    evaluation_id: str = ""
    item_id: str = ""
    item_data: Dict[str, Any] = field(default_factory=dict)
    criteria: List[str] = field(default_factory=list)
    assigned_to: Optional[str] = None
    status: AnnotationStatus = AnnotationStatus.PENDING
    priority: AnnotationPriority = AnnotationPriority.MEDIUM
    annotations: List[Dict[str, Any]] = field(default_factory=list)
    deadline: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    submitted_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_complete(self) -> bool:
        """Whether all required annotations are submitted."""
        return self.status in (
            AnnotationStatus.SUBMITTED,
            AnnotationStatus.REVIEWED,
            AnnotationStatus.ADJUDICATED,
        )


@dataclass
class Annotation:
    """A single annotation submission.

    Attributes:
        annotation_id: Unique annotation identifier
        task_id: Task this annotation belongs to
        annotator_id: Annotator who submitted
        ratings: Dictionary of criterion -> rating
        comments: Free-text comments
        flags: List of flagged issues
        time_spent_seconds: Time spent on annotation
        submitted_at: Submission timestamp
        is_gold: Whether this is a gold standard annotation
    """

    annotation_id: str = field(default_factory=lambda: str(uuid4()))
    task_id: str = ""
    annotator_id: str = ""
    ratings: Dict[str, float] = field(default_factory=dict)
    comments: str = ""
    flags: List[str] = field(default_factory=list)
    time_spent_seconds: float = 0.0
    submitted_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    is_gold: bool = False


@dataclass
class AnnotatorProfile:
    """Profile of a human annotator.

    Attributes:
        annotator_id: Unique annotator identifier
        name: Annotator name
        email: Annotator email
        expertise: List of areas of expertise
        tasks_completed: Number of tasks completed
        tasks_assigned: Number of tasks assigned
        avg_time_per_task: Average time per task in seconds
        agreement_score: Average agreement with other annotators
        quality_score: Overall quality score
        status: Annotator status (active, inactive, etc.)
        joined_at: Join timestamp
    """

    annotator_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    email: str = ""
    expertise: List[str] = field(default_factory=list)
    tasks_completed: int = 0
    tasks_assigned: int = 0
    avg_time_per_task: float = 0.0
    agreement_score: float = 0.0
    quality_score: float = 0.0
    status: str = "active"
    joined_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ======================================================================
# Inter-Annotator Agreement / Consensus: TS core sole authority
# ======================================================================
# Cohen's kappa / Fleiss' kappa / Krippendorff's alpha /
# majority-vote judgement lives ONLY in
# sidecar/src/agreement-metrics.ts (dual-engine twenty-ninth
# batch A true port, Paperclip MIT validator form). The
# functions below are fact extraction + adaptation only: labels
# are identity-encoded to integer codes here in first-appearance
# order (equality and majority-tie semantics preserved, label
# text never crosses IPC), numeric ratings cross as numbers,
# and the Python formulas are deleted. Fail-closed: core
# unavailable raises RuntimeError, core refusal raises
# ValueError (unhashable labels keep raising TypeError, as the
# deleted Counter operations did); no score is fabricated and
# no Python fallback formula runs. Registered tightenings vs
# the deleted Python: non-numeric / non-finite Krippendorff
# ratings are refused instead of incidental TypeErrors / NaN
# propagation, and unsized iterables are refused instead of
# being consumed.


class _LabelEncoder:
    """Identity-encode labels to integer codes (fact extraction,
    not judgement): equal values share a code, codes follow
    first appearance, so only codes cross IPC and label content
    never does."""

    def __init__(self) -> None:
        self._codes: dict[Any, int] = {}
        self.labels: list[Any] = []

    def encode(self, value: Any) -> int:
        # Dict lookup keeps the deleted Counter semantics:
        # unhashable labels raise TypeError, True/1 share a code,
        # a NaN label matches only itself.
        code = self._codes.get(value)
        if code is None:
            code = len(self.labels)
            self._codes[value] = code
            self.labels.append(value)
        return code

    def encode_all(self, values: list[Any]) -> list[int]:
        return [self.encode(value) for value in values]


def _sized_list(values: Any, name: str) -> list[Any]:
    if isinstance(values, (str, bytes)):
        return list(values)
    try:
        len(values)
    except TypeError:
        raise TypeError(f"{name} must be a sized sequence") from None
    return list(values)


def _rating_fact(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise TypeError(
            "data ratings must be numeric or None, got bool")
    if isinstance(value, (int, float)):
        try:
            number = float(value)
        except OverflowError:
            raise ValueError(
                "data ratings must be finite numbers or None") from None
        if number != number or number in (float("inf"), float("-inf")):
            raise ValueError("data ratings must be finite numbers or None")
        return number
    raise TypeError(
        f"data ratings must be numeric or None, got {type(value).__name__}")


def _agreement_call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.agreement_metrics import (
        GLOBAL_SPACE,
        AgreementMetricsRefusalError,
        default_client,
    )

    try:
        result = default_client().call(method, GLOBAL_SPACE, params)
    except AgreementMetricsRefusalError as exc:
        raise ValueError(str(exc)) from exc
    except Exception as exc:  # core unavailable: fail closed
        raise RuntimeError(f"agreement metrics core unavailable: {exc}") from exc
    # metrics-check-d: verdict backfill judged, tampered
    # value/code/confidence never accepted or crash raw.
    if method == "majority_vote":
        return result
    from src.common.metrics_value import metric_value_verdict_or_none
    low, high = (None, 1.0) if method == "krippendorffs_alpha" \
        else (-1.0, 1.0)
    value = metric_value_verdict_or_none(result, low, high)
    if value is None:
        raise RuntimeError(
            "agreement metrics core returned an invalid verdict")
    return {"value": value}


def cohens_kappa(
    annotations_a: list[Any],
    annotations_b: list[Any],
) -> float:
    """Cohen's Kappa for two annotators (-1 to 1); judgement in
    the TS agreement core. Length mismatch / empty scores 0."""
    encoder = _LabelEncoder()
    result = _agreement_call(
        "cohens_kappa",
        {
            "annotations_a": encoder.encode_all(
                _sized_list(annotations_a, "annotations_a")),
            "annotations_b": encoder.encode_all(
                _sized_list(annotations_b, "annotations_b")),
        },
    )
    return float(result["value"])


def fleiss_kappa(
    annotations_matrix: List[list[Any]],
) -> float:
    """Fleiss' Kappa for multiple annotators (-1 to 1);
    judgement in the TS agreement core. Rows are items, cells
    are category labels."""
    encoder = _LabelEncoder()
    matrix = [
        encoder.encode_all(_sized_list(row, "annotations_matrix row"))
        for row in _sized_list(annotations_matrix, "annotations_matrix")
    ]
    result = _agreement_call(
        "fleiss_kappa", {"annotations_matrix": matrix})
    return float(result["value"])


def krippendorffs_alpha(
    data: List[List[float | None]],
    *,
    level_of_measurement: str = "interval",
) -> float:
    """Krippendorff's Alpha (interval squared-difference form
    for every level name, as before); judgement in the TS
    agreement core. None = missing rating."""
    del level_of_measurement  # the deleted Python ignored it too
    matrix = [
        [_rating_fact(value)
         for value in _sized_list(row, "data row")]
        for row in _sized_list(data, "data")
    ]
    result = _agreement_call("krippendorffs_alpha", {"data": matrix})
    return float(result["value"])


def majority_vote(annotations: list[Any]) -> tuple[Any, float]:
    """Majority-vote consensus (value, confidence); judgement in
    the TS agreement core. Empty input is ``(None, 0.0)``; ties
    go to the earliest-appearing label, as before."""
    encoder = _LabelEncoder()
    codes = encoder.encode_all(_sized_list(annotations, "annotations"))
    result = _agreement_call("majority_vote", {"annotations": codes})
    from src.common.metrics_value import majority_verdict_or_none
    judged = majority_verdict_or_none(result, len(encoder.labels))
    if judged is None:
        raise RuntimeError(
            "agreement metrics core returned an invalid verdict")
    code, confidence = judged
    value = encoder.labels[code] if code >= 0 else None
    return value, confidence


def mean_aggregation(values: List[float]) -> Tuple[float, float]:
    """Aggregate numerical annotations using mean and std.

    Delegates to the TS descriptive-statistics core
    (``src.common.descriptive_stats``): sample std (n-1), empty input
    ``(0.0, 0.0)``, non-finite/non-numeric samples fail closed.
    """
    return mean_sample_std(values)


# ======================================================================
# Human Evaluation Manager
# ======================================================================


class HumanEvaluationManager:
    """Manager for human evaluation workflows.

    Evaluator-check 20261227: every shape judged fail-closed via
    src.common.evaluator_value (sole authority); duplicate
    registration never overwrites, ghost annotators cannot
    submit, one submission per annotator per task, tampered
    stored rows are skipped on read, never crash or ride.
    Evaluator-check-b 20261228: second-identity/labelled
    spellings refused, wrapped/leet status reads the true
    word, returned tasks/guidelines are copies (live
    references poisoned stored rows), tampered duplicate
    annotation rows count once, duplicate gold keeps first,
    terminal/inactive gates hold.
    """

    def __init__(self) -> None:
        self._tasks: Dict[str, AnnotationTask] = {}
        self._annotators: Dict[str, AnnotatorProfile] = {}
        self._guidelines: Dict[str, AnnotationGuidelines] = {}
        self._evaluations: Dict[str, Dict[str, Any]] = {}
        self._gold_standards: Dict[str, Dict[str, Any]] = {}
        self._quality_checks: Dict[str, Dict[str, Any]] = {}

    # -- judged row helpers -------------------------------------------
    @staticmethod
    def _profile_or_none(profile: Any) -> Optional[AnnotatorProfile]:
        from src.common.evaluator_value import (
            _identity_refused, judged_criteria, judged_id, judged_text)
        if type(profile) is not AnnotatorProfile:
            return None
        annotator_id = judged_id(profile.annotator_id)
        name = judged_text(profile.name, 512)
        email = judged_text(profile.email, 512)
        # Wrapped/leet status vocabulary reads the true word
        # (evaluator-b): 【active】/act1ve read phantom
        # non-active and assignment silently refused; shadow
        # folding delegates to retention (1 respells l and i).
        status = None
        if type(profile.status) is str:
            from src.common.retention_value import shadow_word
            folded = {shadow_word(profile.status),
                      shadow_word(profile.status.replace("1", "i"))}
            status = next((w for w in ("active", "inactive")
                           if w in folded), None) \
                or judged_id(profile.status)
        joined = judged_text(profile.joined_at, 128)
        if None in (annotator_id, name, email, status, joined) \
                or (name and _identity_refused(name)) \
                or (email and _identity_refused(email)):
            return None
        expertise = judged_criteria(profile.expertise) \
            if profile.expertise else []
        if expertise is None:
            return None
        counts = (profile.tasks_completed, profile.tasks_assigned)
        if any(type(c) is not int or not 0 <= c <= 10 ** 9 for c in counts):
            return None
        # Giant-int scores crashed float() (evaluator-b).
        scores = []
        for raw in (profile.avg_time_per_task,
                    profile.agreement_score, profile.quality_score):
            if type(raw) not in (int, float):
                return None
            try:
                number = float(raw)
            except OverflowError:
                return None
            if number != number or number in (
                    float("inf"), float("-inf")) or number < 0:
                return None
            scores.append(number + 0.0)
        return AnnotatorProfile(
            annotator_id=annotator_id, name=name, email=email,
            expertise=list(expertise), tasks_completed=counts[0],
            tasks_assigned=counts[1],
            avg_time_per_task=scores[0],
            agreement_score=scores[1],
            quality_score=scores[2], status=status,
            joined_at=joined)

    @staticmethod
    def _task_or_none(task: Any) -> Optional[AnnotationTask]:
        from src.common.evaluator_value import (
            judged_criteria, judged_id, judged_text)
        if type(task) is not AnnotationTask:
            return None
        if judged_id(task.task_id) is None \
                or judged_id(task.item_id) is None \
                or (task.evaluation_id
                    and judged_id(task.evaluation_id) is None) \
                or (task.assigned_to is not None
                    and judged_id(task.assigned_to) is None) \
                or judged_criteria(task.criteria) is None \
                or type(task.status) is not AnnotationStatus \
                or type(task.priority) is not AnnotationPriority \
                or type(task.annotations) is not list \
                or type(task.metadata) is not dict \
                or type(task.item_data) is not dict \
                or judged_text(task.created_at, 128) is None \
                or (task.deadline is not None
                    and judged_text(task.deadline, 128) is None) \
                or (task.submitted_at is not None
                    and judged_text(task.submitted_at, 128) is None):
            return None
        return task

    @staticmethod
    def _task_copy(task: AnnotationTask) -> AnnotationTask:
        """External copy (evaluator-b): returned live tasks let
        callers poison stored item_data/criteria/metadata/
        status beside the profile copy already judged."""
        from src.common.evaluator_value import clean_item_data
        return AnnotationTask(
            task_id=task.task_id, evaluation_id=task.evaluation_id,
            item_id=task.item_id,
            item_data=clean_item_data(task.item_data) or {},
            criteria=list(task.criteria),
            assigned_to=task.assigned_to, status=task.status,
            priority=task.priority,
            annotations=[clean_item_data(row) for row in task.annotations
                         if type(row) is dict],
            deadline=task.deadline, created_at=task.created_at,
            submitted_at=task.submitted_at,
            metadata=clean_item_data(task.metadata) or {})

    @staticmethod
    def _annotation_rows(task: AnnotationTask) -> List[Dict[str, Any]]:
        """Judged rows, one per annotator, first wins
        (evaluator-b): tampered duplicate rows inflated
        quality/consensus/agreement counts beside the
        one-submission submit gate."""
        from src.common.evaluator_value import annotation_row_or_none
        rows = []
        seen = set()
        for raw in task.annotations:
            row = annotation_row_or_none(raw)
            if row is None or row["annotator_id"] in seen:
                continue
            seen.add(row["annotator_id"])
            rows.append(row)
        return rows

    def _live_task(self, task_id: Any) -> Optional[AnnotationTask]:
        from src.common.evaluator_value import lookup_id
        key = lookup_id(task_id)
        if key is None or type(self._tasks) is not dict:
            return None
        return self._task_or_none(self._tasks.get(key))

    def _live_annotator(self, annotator_id: Any) -> Optional[AnnotatorProfile]:
        from src.common.evaluator_value import lookup_id
        key = lookup_id(annotator_id)
        if key is None or type(self._annotators) is not dict:
            return None
        return self._profile_or_none(self._annotators.get(key))

    def _judged_tasks(self) -> List[AnnotationTask]:
        if type(self._tasks) is not dict:
            return []
        return [t for t in (self._task_or_none(v)
                            for v in list(self._tasks.values()))
                if t is not None]

    # -- annotators ----------------------------------------------------
    def register_annotator(self, profile: AnnotatorProfile) -> None:
        judged = self._profile_or_none(profile)
        if judged is None:
            raise ValueError("invalid annotator profile")
        if judged.annotator_id not in self._annotators:
            self._annotators[judged.annotator_id] = judged

    def get_annotator(self, annotator_id: str) -> Optional[AnnotatorProfile]:
        found = self._live_annotator(annotator_id)
        return self._profile_or_none(found) if found else None

    def list_annotators(self) -> List[AnnotatorProfile]:
        if type(self._annotators) is not dict:
            return []
        return [p for p in (self._profile_or_none(v)
                            for v in list(self._annotators.values()))
                if p is not None]

    # -- guidelines ------------------------------------------------------
    def add_guidelines(self, guidelines: AnnotationGuidelines) -> None:
        from src.common.evaluator_value import (
            clean_item_data, judged_criteria, judged_id, judged_text)
        if type(guidelines) is not AnnotationGuidelines:
            raise ValueError("invalid guidelines")
        gid = judged_id(guidelines.guideline_id)
        title = judged_text(guidelines.title, 512)
        content = judged_text(guidelines.content, 100000)
        version = judged_text(guidelines.version, 64)
        criteria = judged_criteria(guidelines.criteria) \
            if guidelines.criteria else []
        examples = guidelines.examples
        if None in (gid, title, content, version) or criteria is None \
                or type(examples) not in (list, tuple) \
                or len(examples) > 128:
            raise ValueError("invalid guidelines")
        cleaned = []
        for example in examples:
            row = clean_item_data(example)
            if row is None:
                raise ValueError("invalid guidelines")
            cleaned.append(row)
        if gid not in self._guidelines:
            self._guidelines[gid] = AnnotationGuidelines(
                guideline_id=gid, title=title, content=content,
                criteria=criteria, examples=cleaned, version=version,
                created_at=judged_text(guidelines.created_at, 128) or "",
                updated_at=judged_text(guidelines.updated_at, 128) or "")

    @staticmethod
    def _guideline_or_none(
            found: Any) -> Optional[AnnotationGuidelines]:
        from src.common.evaluator_value import (
            clean_item_data, judged_criteria, judged_id, judged_text)
        if type(found) is not AnnotationGuidelines:
            return None
        gid = judged_id(found.guideline_id)
        title = judged_text(found.title, 512)
        content = judged_text(found.content, 100000)
        version = judged_text(found.version, 64)
        criteria = judged_criteria(found.criteria) \
            if found.criteria else []
        if None in (gid, title, content, version) or criteria is None \
                or type(found.examples) not in (list, tuple) \
                or len(found.examples) > 128:
            return None
        examples = []
        for example in found.examples:
            row = clean_item_data(example)
            if row is None:
                return None
            examples.append(row)
        # Copy out (evaluator-b): live guideline poisoned
        # stored examples/criteria beside the profile copy.
        return AnnotationGuidelines(
            guideline_id=gid, title=title, content=content,
            criteria=criteria, examples=examples, version=version,
            created_at=judged_text(found.created_at, 128) or "",
            updated_at=judged_text(found.updated_at, 128) or "")

    def get_guidelines(self, guideline_id: str) -> Optional[AnnotationGuidelines]:
        from src.common.evaluator_value import lookup_id
        key = lookup_id(guideline_id)
        if key is None or type(self._guidelines) is not dict:
            return None
        return self._guideline_or_none(self._guidelines.get(key))

    # -- tasks -----------------------------------------------------------
    def create_task(
        self, item_id: str, item_data: Dict[str, Any], *,
        criteria: List[str], evaluation_id: str = "",
        priority: AnnotationPriority = AnnotationPriority.MEDIUM,
    ) -> AnnotationTask:
        from src.common.evaluator_value import (
            clean_item_data, judged_criteria, judged_id)
        judged_item = judged_id(item_id)
        cleaned = clean_item_data(item_data)
        judged_crit = judged_criteria(criteria)
        judged_eval = judged_id(evaluation_id) if evaluation_id else ""
        if judged_item is None or cleaned is None or judged_crit is None \
                or judged_eval is None \
                or type(priority) is not AnnotationPriority:
            raise ValueError("invalid annotation task")
        task = AnnotationTask(
            evaluation_id=judged_eval, item_id=judged_item,
            item_data=cleaned, criteria=judged_crit, priority=priority)
        self._tasks[task.task_id] = task
        return self._task_copy(task)

    def get_task(self, task_id: str) -> Optional[AnnotationTask]:
        """Judged external copy of one task, else None.

        create/assign return copies (callers cannot poison the
        stored row), so status transitions after submit need a
        re-read face; without it the submitted state was
        unobservable (test_model_mlops HumanEval)."""
        task = self._live_task(task_id)
        return self._task_copy(task) if task is not None else None

    def create_tasks(
        self, items: List[Dict[str, Any]], *, criteria: List[str],
        evaluation_id: str = "", item_id_key: str = "id",
    ) -> List[AnnotationTask]:
        from src.common.evaluator_value import judged_id
        if type(items) not in (list, tuple) or len(items) > 10000 \
                or judged_id(item_id_key) is None:
            raise ValueError("invalid annotation tasks")
        tasks = []
        for item in items:
            if type(item) is not dict:
                continue
            raw_id = item.get(item_id_key)
            item_id = judged_id(raw_id) if raw_id is not None \
                else str(uuid4())
            if item_id is None:
                continue
            tasks.append(self.create_task(
                item_id=item_id, item_data=item, criteria=criteria,
                evaluation_id=evaluation_id))
        return tasks

    def assign_task(
        self, task_id: str, annotator_id: str
    ) -> Optional[AnnotationTask]:
        task = self._live_task(task_id)
        annotator = self._live_annotator(annotator_id)
        if task is None or annotator is None \
                or annotator.status != "active" \
                or task.status in (AnnotationStatus.ADJUDICATED,
                                   AnnotationStatus.REJECTED):
            return None
        from src.common.evaluator_value import judged_id
        raw_assignees = task.metadata.get("assignees")
        assignees = []
        if type(raw_assignees) is list:
            for entry in raw_assignees:
                judged = judged_id(entry)
                if judged is not None and judged not in assignees:
                    assignees.append(judged)
        task.metadata["assignees"] = assignees
        if annotator.annotator_id not in assignees:
            assignees.append(annotator.annotator_id)
            stored = self._annotators[annotator.annotator_id]
            stored.tasks_assigned += 1
        task.assigned_to = annotator.annotator_id
        if task.status == AnnotationStatus.PENDING:
            task.status = AnnotationStatus.ASSIGNED
        return self._task_copy(task)

    def assign_tasks_auto(
        self, task_ids: List[str], *, num_annotators_per_task: int = 2,
    ) -> Dict[str, List[str]]:
        from src.common.evaluator_value import lookup_id, positive_count
        count = positive_count(num_annotators_per_task)
        if count is None or type(task_ids) not in (list, tuple) \
                or len(task_ids) > 10000:
            return {}
        active = [a.annotator_id for a in self.list_annotators()
                  if a.status == "active"]
        if not active:
            return {}
        assignments: Dict[str, List[str]] = {}
        idx = 0
        for raw_id in task_ids:
            task_id = lookup_id(raw_id)
            if task_id is None or self._live_task(task_id) is None:
                continue
            chosen = []
            for _ in range(min(count, len(active))):
                annotator_id = active[idx % len(active)]
                idx += 1
                if self.assign_task(task_id, annotator_id) is not None:
                    chosen.append(annotator_id)
            assignments[task_id] = chosen
        return assignments

    # -- submission --------------------------------------------------------
    def submit_annotation(
        self, task_id: str, annotator_id: str,
        ratings: Dict[str, float], *, comments: str = "",
        flags: Optional[List[str]] = None,
        time_spent_seconds: float = 0.0,
    ) -> Optional[Annotation]:
        from src.common.evaluator_value import (
            judged_criteria, judged_ratings, judged_text, nonneg_number)
        task = self._live_task(task_id)
        annotator = self._live_annotator(annotator_id)
        judged = judged_ratings(ratings)
        judged_comments = judged_text(comments)
        judged_flags = judged_criteria(flags) if flags else []
        judged_time = nonneg_number(time_spent_seconds)
        if task is None or annotator is None or judged is None \
                or judged_comments is None or judged_flags is None \
                or judged_time is None \
                or annotator.status != "active" \
                or task.status in (AnnotationStatus.ADJUDICATED,
                                   AnnotationStatus.REJECTED):
            return None
        if not set(judged) <= set(task.criteria):
            return None
        for existing in self._annotation_rows(task):
            if existing["annotator_id"] == annotator.annotator_id:
                return None
        annotation = Annotation(
            task_id=task.task_id, annotator_id=annotator.annotator_id,
            ratings=dict(judged), comments=judged_comments,
            flags=list(judged_flags), time_spent_seconds=judged_time)
        task.annotations.append({
            "annotation_id": annotation.annotation_id,
            "annotator_id": annotator.annotator_id,
            "ratings": dict(judged), "comments": judged_comments,
            "flags": list(judged_flags),
            "time_spent_seconds": judged_time,
            "submitted_at": annotation.submitted_at,
        })
        if task.status in (AnnotationStatus.PENDING,
                           AnnotationStatus.ASSIGNED,
                           AnnotationStatus.IN_PROGRESS):
            task.status = AnnotationStatus.SUBMITTED
            task.submitted_at = datetime.now(timezone.utc).isoformat()
        stored = self._annotators[annotator.annotator_id]
        stored.tasks_completed += 1
        if stored.tasks_completed == 1:
            stored.avg_time_per_task = judged_time
        else:
            stored.avg_time_per_task = (
                stored.avg_time_per_task * (stored.tasks_completed - 1)
                + judged_time) / stored.tasks_completed
        return annotation

    # -- quality -----------------------------------------------------------
    def add_gold_standard(
        self, item_id: str, gold_ratings: Dict[str, float], *,
        explanation: str = "",
    ) -> None:
        from src.common.evaluator_value import (
            judged_id, judged_ratings, judged_text)
        judged_item = judged_id(item_id)
        judged = judged_ratings(gold_ratings)
        judged_expl = judged_text(explanation)
        if judged_item is None or judged is None or judged_expl is None:
            raise ValueError("invalid gold standard")
        # Duplicate gold silently overwrote (evaluator-b)
        # beside duplicate registration keeping first; a
        # tampered existing row does not block a judged one.
        existing = self._gold_standards.get(judged_item) \
            if type(self._gold_standards) is dict else None
        if type(existing) is dict \
                and judged_ratings(existing.get("ratings")) is not None:
            return
        self._gold_standards[judged_item] = {
            "ratings": judged, "explanation": judged_expl}

    def check_annotator_quality(self, annotator_id: str) -> Dict[str, Any]:
        from src.common.evaluator_value import (
            judged_ratings, lookup_id)
        key = lookup_id(annotator_id)
        gold_matches = gold_total = 0
        total_deviation = 0.0
        if key is not None and type(self._gold_standards) is dict:
            for task in self._judged_tasks():
                gold_row = self._gold_standards.get(task.item_id)
                gold = judged_ratings(gold_row.get("ratings")) \
                    if type(gold_row) is dict else None
                if gold is None:
                    continue
                for row in self._annotation_rows(task):
                    if row["annotator_id"] != key:
                        continue
                    deviations = [abs(row["ratings"][c] - v)
                                  for c, v in gold.items()
                                  if c in row["ratings"]]
                    if not deviations:
                        continue
                    gold_total += 1
                    avg_dev = sum(deviations) / len(deviations)
                    total_deviation += avg_dev
                    if avg_dev < 0.5:
                        gold_matches += 1
        accuracy = gold_matches / gold_total if gold_total else 0.0
        avg_deviation = total_deviation / gold_total if gold_total else 0.0
        return {
            "annotator_id": key or "",
            "gold_standard_accuracy": accuracy,
            "avg_deviation": avg_deviation,
            "gold_items_evaluated": gold_total,
            "quality_score": max(0.0, 1.0 - avg_deviation / 5.0),
        }

    # -- consensus / adjudication -------------------------------------------
    def get_consensus(self, task_id: str) -> Dict[str, Dict[str, Any]]:
        task = self._live_task(task_id)
        if task is None:
            return {}
        criterion_values: Dict[str, List[float]] = defaultdict(list)
        for row in self._annotation_rows(task):
            for criterion, rating in row["ratings"].items():
                criterion_values[criterion].append(rating)
        consensus: Dict[str, Dict[str, Any]] = {}
        for criterion, values in criterion_values.items():
            mean_val, std_val = mean_aggregation(values)
            consensus[criterion] = {
                "mean": mean_val, "std_dev": std_val,
                "num_annotations": len(values),
                "agreement": max(0.0, 1.0 - std_val / 5.0),
                "values": list(values),
            }
        return consensus

    def get_disagreements(
        self, *, threshold: float = 1.0,
    ) -> List[Dict[str, Any]]:
        from src.common.evaluator_value import (
            nonneg_number)
        judged = nonneg_number(threshold)
        if judged is None:
            return []
        disagreements = []
        for task in self._judged_tasks():
            rows = self._annotation_rows(task)
            if len(rows) < 2:
                continue
            consensus = self.get_consensus(task.task_id)
            max_disagreement = max(
                (d["std_dev"] for d in consensus.values()), default=0.0)
            if max_disagreement >= judged:
                disagreements.append({
                    "task_id": task.task_id, "item_id": task.item_id,
                    "max_disagreement": max_disagreement,
                    "num_annotations": len(rows),
                    "consensus": consensus,
                })
        disagreements.sort(key=lambda x: x["max_disagreement"],
                           reverse=True)
        return disagreements

    def adjudicate(
        self, task_id: str, final_ratings: Dict[str, float], *,
        adjudicator_id: str, comments: str = "",
    ) -> Optional[AnnotationTask]:
        from src.common.evaluator_value import (
            judged_id, judged_ratings, judged_text)
        task = self._live_task(task_id)
        judged = judged_ratings(final_ratings)
        adjudicator = judged_id(adjudicator_id)
        judged_comments = judged_text(comments)
        if task is None or judged is None or adjudicator is None \
                or judged_comments is None \
                or task.status in (AnnotationStatus.ADJUDICATED,
                                   AnnotationStatus.REJECTED) \
                or not set(judged) <= set(task.criteria):
            return None
        task.status = AnnotationStatus.ADJUDICATED
        task.metadata["adjudication"] = {
            "final_ratings": judged, "adjudicator_id": adjudicator,
            "comments": judged_comments,
            "adjudicated_at": datetime.now(timezone.utc).isoformat(),
        }
        return self._task_copy(task)

    def compute_inter_annotator_agreement(
        self, *, criterion: Optional[str] = None,
    ) -> Dict[str, Any]:
        from src.common.evaluator_value import (
            judged_id)
        judged_crit = judged_id(criterion) if criterion is not None else None
        if criterion is not None and judged_crit is None:
            return {}
        per_criterion: Dict[str, List[List[float]]] = defaultdict(list)
        for task in self._judged_tasks():
            by_crit: Dict[str, List[float]] = defaultdict(list)
            for row in self._annotation_rows(task):
                for crit, rating in row["ratings"].items():
                    if judged_crit and crit != judged_crit:
                        continue
                    by_crit[crit].append(rating)
            for crit, values in by_crit.items():
                if len(values) >= 2:
                    per_criterion[crit].append(values)
        results: Dict[str, Any] = {}
        for crit, rows in per_criterion.items():
            alpha = krippendorffs_alpha(rows)
            pairwise = []
            for row in rows:
                mean_val = sum(row) / len(row)
                mad = sum(abs(v - mean_val) for v in row) / len(row)
                pairwise.append(max(0.0, 1.0 - mad / 5.0))
            results[crit] = {
                "krippendorffs_alpha": alpha,
                "avg_agreement": sum(pairwise) / len(pairwise)
                if pairwise else 0.0,
                "num_tasks": len(rows),
            }
        return results

    def _judged_gold_count(self) -> int:
        from src.common.evaluator_value import judged_id, judged_ratings
        if type(self._gold_standards) is not dict:
            return 0
        return sum(
            1 for key, row in self._gold_standards.items()
            if judged_id(key) is not None and type(row) is dict
            and judged_ratings(row.get("ratings")) is not None)

    def get_stats(self) -> Dict[str, Any]:
        tasks = self._judged_tasks()
        annotators = self.list_annotators()
        status_counts = Counter(task.status.value for task in tasks)
        return {
            "total_tasks": len(tasks),
            "tasks_by_status": dict(status_counts),
            "total_annotators": len(annotators),
            "active_annotators": sum(
                1 for a in annotators if a.status == "active"),
            "gold_standards": self._judged_gold_count(),
            "guidelines": sum(
                1 for v in self._guidelines.values()
                if self._guideline_or_none(v) is not None)
            if type(self._guidelines) is dict else 0,
        }

    def __repr__(self) -> str:
        return (f"HumanEvaluationManager(tasks={len(self._judged_tasks())}, "
                f"annotators={len(self.list_annotators())})")
