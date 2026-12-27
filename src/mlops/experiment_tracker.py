"""Experiment Tracker for MLOps.

Provides experiment tracking with:
- Experiment creation and management
- Hyperparameter logging
- Metric tracking over time
- Artifact management
- Experiment comparison
- Run nesting
- Tagging and filtering
- Experiment reproduction
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4
from src.common.iso_time import parse_iso_datetime
from src.common import mlops_value as mv


class RunStatus(str, Enum):
    """Experiment run status."""

    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    KILLED = "killed"
    CRASHED = "crashed"


class ArtifactType(str, Enum):
    """Types of experiment artifacts."""

    MODEL = "model"
    DATASET = "dataset"
    CONFIG = "config"
    CHECKPOINT = "checkpoint"
    LOG = "log"
    IMAGE = "image"
    PLOT = "plot"
    METRICS = "metrics"
    OTHER = "other"


@dataclass
class Artifact:
    """An experiment artifact.

    Attributes:
        artifact_id: Unique artifact identifier
        name: Artifact name
        artifact_type: Type of artifact
        path: Path to the artifact
        size_bytes: Size in bytes
        metadata: Additional metadata
        created_at: Creation timestamp
    """

    artifact_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    artifact_type: ArtifactType = ArtifactType.OTHER
    path: str = ""
    size_bytes: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self):
        self.artifact_id = mv.identity(self.artifact_id) or str(uuid4())
        self.name = mv.text(self.name)
        self.artifact_type = mv.enum_or(
            self.artifact_type, ArtifactType, ArtifactType.OTHER)
        self.path = mv.text(self.path)
        self.size_bytes = mv.count_or(self.size_bytes, 0)
        self.metadata = mv.params_map(self.metadata) \
            if isinstance(self.metadata, dict) else {}
        self.created_at = mv.text(
            self.created_at, datetime.now(timezone.utc).isoformat())


@dataclass
class MetricLog:
    """A single metric log entry.

    Attributes:
        metric_name: Name of the metric
        value: Metric value
        step: Training/evaluation step
        epoch: Epoch number
        timestamp: Log timestamp
    """

    metric_name: str
    value: float
    step: int = 0
    epoch: int = 0
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self):
        self.metric_name = mv.identity(self.metric_name)
        self.step = mv.count_or(self.step, 0)
        self.epoch = mv.count_or(self.epoch, 0)
        self.timestamp = mv.text(
            self.timestamp, datetime.now(timezone.utc).isoformat())


@dataclass
class ExperimentRun:
    """A single experiment run.

    Attributes:
        run_id: Unique run identifier
        experiment_id: Parent experiment ID
        name: Run name
        status: Run status
        hyperparameters: Hyperparameters for this run
        metrics: Metric history keyed by metric name
        artifacts: List of artifacts produced
        tags: Tags for categorization
        parent_run_id: Parent run ID (for nested runs)
        child_run_ids: Child run IDs
        start_time: Start timestamp
        end_time: End timestamp
        duration_seconds: Total duration
        notes: Free-form notes
        metadata: Additional metadata
    """

    run_id: str = field(default_factory=lambda: str(uuid4()))
    experiment_id: str = ""
    name: str = ""
    status: RunStatus = RunStatus.CREATED
    hyperparameters: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, List[MetricLog]] = field(default_factory=dict)
    artifacts: List[Artifact] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    parent_run_id: Optional[str] = None
    child_run_ids: List[str] = field(default_factory=list)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration_seconds: float = 0.0
    notes: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.run_id = mv.identity(self.run_id) or str(uuid4())
        self.experiment_id = mv.identity(self.experiment_id)
        self.name = mv.text(self.name)
        self.status = mv.enum_or(self.status, RunStatus, RunStatus.CREATED)
        self.hyperparameters = mv.params_map(self.hyperparameters) \
            if isinstance(self.hyperparameters, dict) else {}
        if not isinstance(self.metrics, dict):
            self.metrics = {}
        self.artifacts = [a for a in self.artifacts
                          if isinstance(a, Artifact)] \
            if isinstance(self.artifacts, list) else []
        self.tags = mv.text_list(self.tags)
        self.parent_run_id = mv.lookup_key(self.parent_run_id)
        self.child_run_ids = mv.text_list(self.child_run_ids)
        self.start_time = mv.text(self.start_time) or None
        self.end_time = mv.text(self.end_time) or None
        duration = mv.finite_or_none(self.duration_seconds)
        self.duration_seconds = duration if duration and duration > 0 else 0.0
        self.notes = mv.text(self.notes)
        self.metadata = mv.params_map(self.metadata) \
            if isinstance(self.metadata, dict) else {}

    @property
    def is_running(self) -> bool:
        """Whether the run is currently running."""
        return self.status == RunStatus.RUNNING

    @property
    def is_finished(self) -> bool:
        """Whether the run has finished (completed/failed/killed)."""
        return self.status in (
            RunStatus.COMPLETED,
            RunStatus.FAILED,
            RunStatus.KILLED,
            RunStatus.CRASHED,
        )

    def get_latest_metric(self, metric_name: str) -> Optional[MetricLog]:
        """Get the latest value of a metric.

        Args:
            metric_name: Metric name

        Returns:
            Latest metric log, or None if not found
        """
        name = mv.lookup_key(metric_name)
        logs = self.metrics.get(name, []) if name else []
        for log in reversed(logs if isinstance(logs, list) else []):
            if mv.finite_or_none(getattr(log, "value", None)) is not None:
                return log
        return None

    def get_metric_values(self, metric_name: str) -> List[float]:
        """Get all values of a metric.

        Args:
            metric_name: Metric name

        Returns:
            List of metric values
        """
        name = mv.lookup_key(metric_name)
        logs = self.metrics.get(name, []) if name else []
        return [float(log.value) for log in
                (logs if isinstance(logs, list) else [])
                if mv.finite_or_none(getattr(log, "value", None))
                is not None]


@dataclass
class Experiment:
    """An experiment containing multiple runs.

    Attributes:
        experiment_id: Unique experiment identifier
        name: Experiment name
        description: Experiment description
        run_ids: List of run IDs in this experiment
        tags: Tags for categorization
        created_at: Creation timestamp
        created_by: Creator identifier
        metadata: Additional metadata
    """

    experiment_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    description: str = ""
    run_ids: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    created_by: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.experiment_id = mv.identity(self.experiment_id) or str(uuid4())
        self.name = mv.text(self.name)
        self.description = mv.text(self.description)
        self.run_ids = mv.text_list(self.run_ids)
        self.tags = mv.text_list(self.tags)
        self.created_at = mv.text(
            self.created_at, datetime.now(timezone.utc).isoformat())
        self.created_by = mv.text(self.created_by)
        self.metadata = mv.params_map(self.metadata) \
            if isinstance(self.metadata, dict) else {}


class ExperimentTracker:
    """Tracker for experiments and runs.

    Manages experiment lifecycle, hyperparameter logging, metric tracking,
    artifact management, and experiment comparison.

    Usage:
        tracker = ExperimentTracker()
        with tracker.start_run("my-experiment") as run:
            run.log_params({"learning_rate": 0.001})
            run.log_metric("loss", 0.5, step=1)
    """

    def __init__(
        self,
        tracking_dir: Optional[str] = None,
    ) -> None:
        """Initialize the experiment tracker.

        Args:
            tracking_dir: Directory to store tracking data
        """
        self._experiments: Dict[str, Experiment] = {}
        self._runs: Dict[str, ExperimentRun] = {}
        self._active_run_id: Optional[str] = None
        if tracking_dir is not None and not isinstance(
                tracking_dir, (str, os.PathLike)):
            raise TypeError("tracking_dir must be a path or None")
        self._tracking_dir = tracking_dir
        self._tag_index: Dict[str, List[str]] = {}

        if tracking_dir:
            os.makedirs(tracking_dir, exist_ok=True)

    # ------------------------------------------------------------------
    # Experiment management
    # ------------------------------------------------------------------

    def create_experiment(
        self,
        name: str,
        *,
        description: str = "",
        tags: Optional[List[str]] = None,
        created_by: str = "",
    ) -> Experiment:
        """Create a new experiment.

        Args:
            name: Experiment name
            description: Experiment description
            tags: Tags for categorization
            created_by: Creator identifier

        Returns:
            Created experiment
        """
        experiment = Experiment(
            name=mv.identity_or_raise(name, "experiment name"),
            description=mv.text(description),
            tags=mv.text_list(tags),
            created_by=mv.text(created_by),
        )
        self._experiments[experiment.experiment_id] = experiment

        for tag in experiment.tags:
            if tag not in self._tag_index:
                self._tag_index[tag] = []
            self._tag_index[tag].append(experiment.experiment_id)

        return experiment

    def get_experiment(self, experiment_id: str) -> Optional[Experiment]:
        """Get an experiment by ID.

        Args:
            experiment_id: Experiment identifier

        Returns:
            Experiment if found, None otherwise
        """
        key = mv.lookup_key(experiment_id)
        return self._experiments.get(key) if key else None

    def get_experiment_by_name(self, name: str) -> Optional[Experiment]:
        """Get an experiment by name.

        Args:
            name: Experiment name

        Returns:
            Experiment if found, None otherwise
        """
        judged = mv.identity(name)
        for exp in self._experiments.values():
            if judged and exp.name == judged:
                return exp
        return None

    def list_experiments(
        self,
        *,
        tags: Optional[List[str]] = None,
    ) -> List[Experiment]:
        """List experiments, optionally filtered by tags.

        Args:
            tags: Filter by tags (all must match)

        Returns:
            List of matching experiments
        """
        experiments = list(self._experiments.values())

        judged_tags = mv.text_list(tags)
        if tags and not judged_tags:
            return []
        if judged_tags:
            for tag in judged_tags:
                exp_ids = set(self._tag_index.get(tag, []))
                experiments = [e for e in experiments if e.experiment_id in exp_ids]

        return experiments

    def delete_experiment(self, experiment_id: str) -> bool:
        """Delete an experiment and all its runs.

        Args:
            experiment_id: Experiment identifier

        Returns:
            True if deleted, False if not found
        """
        key = mv.lookup_key(experiment_id)
        experiment = self._experiments.pop(key, None) if key else None
        if not experiment:
            return False

        # Delete all runs
        for run_id in experiment.run_ids:
            self._runs.pop(run_id, None)

        # Remove from tag index
        for tag in experiment.tags:
            if tag in self._tag_index:
                self._tag_index[tag] = [
                    eid for eid in self._tag_index[tag]
                    if eid != key
                ]

        return True

    # ------------------------------------------------------------------
    # Run management
    # ------------------------------------------------------------------

    def start_run(
        self,
        experiment_name: str,
        *,
        run_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        parent_run_id: Optional[str] = None,
    ) -> ExperimentRun:
        """Start a new run.

        Args:
            experiment_name: Name of the experiment (created if not exists)
            run_name: Name of the run
            tags: Tags for the run
            parent_run_id: Parent run ID (for nesting)

        Returns:
            The started run
        """
        experiment_name = mv.identity_or_raise(
            experiment_name, "experiment name")
        # Get or create experiment
        experiment = self.get_experiment_by_name(experiment_name)
        if not experiment:
            experiment = self.create_experiment(experiment_name)

        # Create run
        run = ExperimentRun(
            experiment_id=experiment.experiment_id,
            name=mv.identity(run_name) or f"run-{int(time.time())}",
            status=RunStatus.RUNNING,
            tags=mv.text_list(tags),
            parent_run_id=mv.lookup_key(parent_run_id),
            start_time=datetime.now(timezone.utc).isoformat(),
        )

        self._runs[run.run_id] = run
        experiment.run_ids.append(run.run_id)
        self._active_run_id = run.run_id

        # Register as child of parent
        if run.parent_run_id and run.parent_run_id in self._runs:
            self._runs[run.parent_run_id].child_run_ids.append(run.run_id)

        return run

    def end_run(
        self,
        run_id: Optional[str] = None,
        *,
        status: RunStatus = RunStatus.COMPLETED,
    ) -> Optional[ExperimentRun]:
        """End a run.

        Args:
            run_id: Run identifier (None = current active run)
            status: Final status

        Returns:
            The ended run, or None if not found
        """
        status = mv.enum_or_raise(status, RunStatus, "run status")
        run_id = mv.lookup_key(run_id) or self._active_run_id
        if not run_id:
            return None

        run = self._runs.get(run_id)
        if not run:
            return None

        run.status = status
        run.end_time = datetime.now(timezone.utc).isoformat()

        if run.start_time:
            try:
                start = parse_iso_datetime(run.start_time)
                end = parse_iso_datetime(run.end_time)
                duration = (end - start).total_seconds()
            except Exception:
                duration = 0.0
            run.duration_seconds = duration if duration > 0 else 0.0

        if run_id == self._active_run_id:
            self._active_run_id = None

        return run

    def get_run(self, run_id: str) -> Optional[ExperimentRun]:
        """Get a run by ID.

        Args:
            run_id: Run identifier

        Returns:
            Run if found, None otherwise
        """
        key = mv.lookup_key(run_id)
        return self._runs.get(key) if key else None

    def list_runs(
        self,
        *,
        experiment_id: Optional[str] = None,
        status: Optional[RunStatus] = None,
        tags: Optional[List[str]] = None,
    ) -> List[ExperimentRun]:
        """List runs with optional filters.

        Args:
            experiment_id: Filter by experiment
            status: Filter by status
            tags: Filter by tags

        Returns:
            List of matching runs
        """
        runs = list(self._runs.values())

        if experiment_id is not None:
            key = mv.lookup_key(experiment_id)
            runs = [r for r in runs if key and r.experiment_id == key]

        if status is not None:
            judged_status = mv.enum_or(status, RunStatus, None)
            runs = [r for r in runs if judged_status is not None
                    and mv.enum_or(r.status, RunStatus, None)
                    is judged_status]

        judged_tags = mv.text_list(tags)
        if tags and not judged_tags:
            return []
        if judged_tags:
            runs = [r for r in runs
                    if all(t in mv.text_list(r.tags) for t in judged_tags)]

        return runs

    # ------------------------------------------------------------------
    # Hyperparameter logging
    # ------------------------------------------------------------------

    def log_params(
        self,
        params: Dict[str, Any],
        *,
        run_id: Optional[str] = None,
    ) -> None:
        """Log hyperparameters for a run.

        Args:
            params: Dictionary of hyperparameters
            run_id: Run identifier (None = current active run)
        """
        judged = mv.params_map(params)
        run = self._get_active_run(run_id)
        if run:
            run.hyperparameters.update(judged)

    def log_param(
        self,
        name: str,
        value: Any,
        *,
        run_id: Optional[str] = None,
    ) -> None:
        """Log a single hyperparameter.

        Args:
            name: Parameter name
            value: Parameter value
            run_id: Run identifier
        """
        self.log_params(
            {mv.identity_or_raise(name, "param name"): value},
            run_id=run_id)

    # ------------------------------------------------------------------
    # Metric logging
    # ------------------------------------------------------------------

    def log_metric(
        self,
        name: str,
        value: float,
        *,
        step: int = 0,
        epoch: int = 0,
        run_id: Optional[str] = None,
    ) -> None:
        """Log a metric value.

        Args:
            name: Metric name
            value: Metric value
            step: Training step
            epoch: Epoch number
            run_id: Run identifier
        """
        name = mv.identity_or_raise(name, "metric name")
        value = mv.metric_or_raise(value)
        step = mv.step_int(step, "step")
        epoch = mv.step_int(epoch, "epoch")
        run = self._get_active_run(run_id)
        if not run:
            return

        log_entry = MetricLog(
            metric_name=name,
            value=value,
            step=step,
            epoch=epoch,
        )

        if name not in run.metrics:
            run.metrics[name] = []
        run.metrics[name].append(log_entry)

    def log_metrics(
        self,
        metrics: Dict[str, float],
        *,
        step: int = 0,
        epoch: int = 0,
        run_id: Optional[str] = None,
    ) -> None:
        """Log multiple metrics at once.

        Args:
            metrics: Dictionary of metric_name -> value
            step: Training step
            epoch: Epoch number
            run_id: Run identifier
        """
        if not isinstance(metrics, dict):
            raise TypeError("metrics must be a mapping")
        judged = [(mv.identity_or_raise(name, "metric name"),
                   mv.metric_or_raise(value))
                  for name, value in metrics.items()]
        step = mv.step_int(step, "step")
        epoch = mv.step_int(epoch, "epoch")
        for name, value in judged:
            self.log_metric(name, value, step=step, epoch=epoch, run_id=run_id)

    # ------------------------------------------------------------------
    # Artifact management
    # ------------------------------------------------------------------

    def log_artifact(
        self,
        name: str,
        path: str,
        *,
        artifact_type: ArtifactType = ArtifactType.OTHER,
        metadata: Optional[Dict[str, Any]] = None,
        run_id: Optional[str] = None,
    ) -> Artifact:
        """Log an artifact.

        Args:
            name: Artifact name
            path: Path to the artifact
            artifact_type: Type of artifact
            metadata: Additional metadata
            run_id: Run identifier

        Returns:
            Created artifact
        """
        name = mv.identity_or_raise(name, "artifact name")
        path = mv.identity_or_raise(path, "artifact path")
        artifact_type = mv.enum_or_raise(
            artifact_type, ArtifactType, "artifact type")
        metadata = mv.params_map(metadata)
        run = self._get_active_run(run_id)
        if not run:
            raise ValueError("No active run")

        size = 0
        try:
            if os.path.exists(path):
                size = os.path.getsize(path)
        except Exception:
            pass

        artifact = Artifact(
            name=name,
            artifact_type=artifact_type,
            path=path,
            size_bytes=size,
            metadata=metadata,
        )

        run.artifacts.append(artifact)
        return artifact

    # ------------------------------------------------------------------
    # Run nesting
    # ------------------------------------------------------------------

    def start_child_run(
        self,
        name: str,
        *,
        parent_run_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> ExperimentRun:
        """Start a child run (nested run).

        Args:
            name: Child run name
            parent_run_id: Parent run ID (None = current active run)
            tags: Tags for the child run

        Returns:
            Started child run
        """
        name = mv.identity_or_raise(name, "child run name")
        parent_id = mv.lookup_key(parent_run_id) or self._active_run_id
        if not parent_id:
            raise ValueError("No parent run available")

        parent_run = self._runs.get(parent_id)
        if not parent_run:
            raise ValueError("Parent run not found")

        experiment = self._experiments.get(parent_run.experiment_id)
        if not experiment:
            raise ValueError("Parent experiment not found")

        child_run = ExperimentRun(
            experiment_id=experiment.experiment_id,
            name=name,
            status=RunStatus.RUNNING,
            tags=mv.text_list(tags),
            parent_run_id=parent_id,
            start_time=datetime.now(timezone.utc).isoformat(),
        )

        self._runs[child_run.run_id] = child_run
        parent_run.child_run_ids.append(child_run.run_id)
        experiment.run_ids.append(child_run.run_id)
        self._active_run_id = child_run.run_id

        return child_run

    def get_run_hierarchy(self, run_id: str) -> Dict[str, Any]:
        """Get the full hierarchy of a run (parents and children).

        Args:
            run_id: Run identifier

        Returns:
            Hierarchy information
        """
        key = mv.lookup_key(run_id)
        run = self._runs.get(key) if key else None
        if not run:
            return {}

        parent_chain: List[str] = []
        seen = set()
        current = mv.lookup_key(run.parent_run_id)
        while current and current not in seen:
            seen.add(current)
            parent_chain.append(current)
            parent = self._runs.get(current)
            current = mv.lookup_key(parent.parent_run_id) if parent else None

        def get_children(rid: str, path: frozenset) -> List[Dict[str, Any]]:
            r = self._runs.get(rid)
            if not r:
                return []
            children = []
            for child_id in mv.text_list(r.child_run_ids):
                children.append({
                    "run_id": child_id,
                    "name": mv.text(self._runs[child_id].name)
                    if child_id in self._runs else "",
                    "children": [] if child_id in path
                    else get_children(child_id, path | {child_id}),
                })
            return children

        return {
            "run_id": key,
            "name": mv.text(run.name),
            "parent_chain": list(reversed(parent_chain)),
            "children": get_children(key, frozenset({key})),
        }

    # ------------------------------------------------------------------
    # Experiment comparison
    # ------------------------------------------------------------------

    def compare_runs(
        self,
        run_ids: List[str],
        *,
        metrics: Optional[List[str]] = None,
        params: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compare multiple runs side by side.

        Args:
            run_ids: List of run IDs to compare
            metrics: Specific metrics to compare (None = all)
            params: Specific params to compare (None = all)

        Returns:
            Comparison data
        """
        runs = [self._runs[rid] for rid in mv.text_list(run_ids)
                if rid in self._runs]

        if not runs:
            return {"runs": {}}

        # Collect all metric names
        all_metric_names: Set[str] = set()
        all_param_names: Set[str] = set()

        for run in runs:
            if isinstance(run.metrics, dict):
                all_metric_names.update(
                    mv.text_list(list(run.metrics.keys())))
            if isinstance(run.hyperparameters, dict):
                all_param_names.update(
                    mv.text_list(list(run.hyperparameters.keys())))

        judged_metrics = mv.text_list(metrics)
        metric_names = [m for m in judged_metrics
                        if m in all_metric_names] if metrics \
            else sorted(all_metric_names)
        judged_params = mv.text_list(params)
        param_names = [p for p in judged_params
                       if p in all_param_names] if params \
            else sorted(all_param_names)

        comparison: Dict[str, Any] = {"runs": {}}

        for run in runs:
            duration = mv.finite_or_none(run.duration_seconds)
            run_data: Dict[str, Any] = {
                "name": mv.text(run.name),
                "status": mv.enum_text(run.status, RunStatus),
                "duration_seconds": duration if duration
                and duration > 0 else 0.0,
                "hyperparameters": {},
                "metrics": {},
            }

            judged_params_map = mv.params_map(run.hyperparameters) \
                if isinstance(run.hyperparameters, dict) else {}
            for param_name in param_names:
                run_data["hyperparameters"][param_name] = \
                    judged_params_map.get(param_name, None)

            for metric_name in metric_names:
                latest = run.get_latest_metric(metric_name)
                values = run.get_metric_values(metric_name)
                run_data["metrics"][metric_name] = {
                    "latest": float(latest.value) if latest else None,
                    "min": min(values) if values else None,
                    "max": max(values) if values else None,
                    "count": len(values),
                }

            comparison["runs"][run.run_id] = run_data

        # Find best run for each metric
        comparison["best_runs"] = {}
        for metric_name in metric_names:
            best_run = None
            best_value = None
            for run in runs:
                latest = run.get_latest_metric(metric_name)
                if latest and (best_value is None
                               or float(latest.value) > best_value):
                    best_value = float(latest.value)
                    best_run = run.run_id
            comparison["best_runs"][metric_name] = {
                "run_id": best_run,
                "value": best_value,
            }

        return comparison

    # ------------------------------------------------------------------
    # Experiment reproduction
    # ------------------------------------------------------------------

    def get_reproduction_config(self, run_id: str) -> Dict[str, Any]:
        """Get the configuration needed to reproduce a run.

        Args:
            run_id: Run identifier

        Returns:
            Reproduction configuration
        """
        key = mv.lookup_key(run_id)
        run = self._runs.get(key) if key else None
        if not run:
            return {}

        return {
            "run_id": key,
            "experiment_id": mv.identity(run.experiment_id),
            "hyperparameters": mv.params_map(run.hyperparameters)
            if isinstance(run.hyperparameters, dict) else {},
            "artifact_paths": mv.text_list(
                [getattr(a, "path", None) for a in run.artifacts]
                if isinstance(run.artifacts, list) else []),
            "tag": mv.text_list(run.tags),
            "metadata": mv.params_map(run.metadata)
            if isinstance(run.metadata, dict) else {},
            "python_version": "",
            "dependencies": [],
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_active_run(self, run_id: Optional[str] = None) -> Optional[ExperimentRun]:
        """Get the active run (specified or current)."""
        rid = mv.lookup_key(run_id) or self._active_run_id
        if not rid:
            return None
        return self._runs.get(rid)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get tracker statistics.

        Returns:
            Dictionary of statistics
        """
        status_counts: Dict[str, int] = {}
        for run in self._runs.values():
            key = mv.enum_text(run.status, RunStatus)
            status_counts[key] = status_counts.get(key, 0) + 1

        return {
            "experiments": len(self._experiments),
            "total_runs": len(self._runs),
            "runs_by_status": status_counts,
            "active_run": mv.lookup_key(self._active_run_id),
            "tags": len(self._tag_index),
        }

    def __repr__(self) -> str:
        return (
            f"ExperimentTracker(experiments={len(self._experiments)}, "
            f"runs={len(self._runs)})"
        )
