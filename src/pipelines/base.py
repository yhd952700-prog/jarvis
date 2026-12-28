"""
Base pipeline components for Jarvis AI OS.

Provides the foundational abstractions for building data pipelines:
- Pipeline base class with DAG support
- PipelineStage abstract class for all pipeline stages
- PipelineContext for data passing between stages
- PipelineStatus enum for lifecycle management
- PipelineResult for execution results
- PipelineError for error handling
- Hook system for observability and extension points
"""

from __future__ import annotations

import codecs
import logging
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import (
    Any,
    Callable,
    Dict,
    Generator,
    Generic,
    List,
    Optional,
    Set,
    TypeVar,
)

from src.common.callback_value import (
    hook_name_or_none,
    judged_callbacks,
    register_callback,
    unregister_callback,
)
from src.common.pipeline_value import (
    PIPELINE_STREAM_CAP,
    pipeline_context_map,
    pipeline_count_or_none,
    pipeline_duration_or_zero,
    pipeline_error_text,
    pipeline_history_or_none,
    pipeline_identity_fold,
    pipeline_member_or_default,
    pipeline_name_or_default,
    pipeline_node_id_or_none,
    pipeline_node_refs_or_none,
    pipeline_result_verdict,
    pipeline_started_at_or_none,
    pipeline_stream_or_none,
    pipeline_warning_or_none,
)
from src.common.topo_sort import TopoCycleError, topological_order

logger = logging.getLogger(__name__)

T = TypeVar("T")
R = TypeVar("R")


class PipelineStatus(Enum):
    """Enumeration of pipeline lifecycle states."""

    IDLE = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    PAUSED = auto()


class PipelineError(Exception):
    """Base exception for pipeline-related errors.

    Attributes:
        message: Human-readable error description.
        stage_name: Name of the stage where the error occurred, if known.
        pipeline_name: Name of the pipeline that encountered the error.
        original_error: The underlying exception that caused this error.
    """

    def __init__(
        self,
        message: str,
        stage_name: Optional[str] = None,
        pipeline_name: Optional[str] = None,
        original_error: Optional[BaseException] = None,
    ) -> None:
        self.message = pipeline_error_text(message)
        super().__init__(self.message)
        self.stage_name = pipeline_node_id_or_none(stage_name)
        self.pipeline_name = pipeline_node_id_or_none(pipeline_name)
        self.original_error = (
            original_error if isinstance(original_error, BaseException)
            else None)

    def __str__(self) -> str:
        parts = [self.message]
        if self.stage_name:
            parts.append(f"[stage={self.stage_name}]")
        if self.pipeline_name:
            parts.append(f"[pipeline={self.pipeline_name}]")
        return " ".join(parts)


def validate_text_encoding(encoding: Any, stage_name: str) -> str:
    """Refuse unknown / non-text codecs at construction time.

    ``open(encoding="rot13")`` only fails deep inside a run with a
    bare LookupError; a configured encoding is user input and must
    be judged where it enters.
    """
    name = pipeline_node_id_or_none(encoding) or ""
    try:
        info = codecs.lookup(name)
        # Data-loss / escape codecs are not text encodings for
        # pipeline files: idna wrote café and read back empty,
        # unicode_escape mangled newlines (pipeline-check-d).
        if info.name in ("idna", "punycode", "unicode-escape",
                         "raw-unicode-escape", "utf-7") or not getattr(
                info, "_is_text_encoding", False):
            raise LookupError(name)
        "".encode(name)
        b"".decode(name)
    except (LookupError, UnicodeError) as exc:
        raise PipelineError(
            "Unsupported text encoding",
            stage_name=stage_name,
            original_error=exc,
        ) from exc
    return name


@dataclass
class PipelineContext:
    """Context object passed between pipeline stages.

    Provides shared state, metadata, and data flow tracking
    throughout pipeline execution.

    Attributes:
        data: The current data payload being processed.
        metadata: Dictionary of arbitrary metadata key-value pairs.
        stage_history: Ordered list of stage names that have been executed.
        errors: List of errors encountered during pipeline execution.
        warnings: List of warnings encountered during pipeline execution.
        started_at: Timestamp when the pipeline started (epoch seconds).
        variables: Mutable dict for passing arbitrary state between stages.
    """

    data: Any = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    stage_history: List[str] = field(default_factory=list)
    errors: List[PipelineError] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    started_at: float = field(default_factory=time.time)
    variables: Dict[str, Any] = field(default_factory=dict)
    _pipeline_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    _error_total: int = 0

    def __post_init__(self) -> None:
        self.metadata = pipeline_context_map(self.metadata)
        self.variables = pipeline_context_map(self.variables)
        history = pipeline_history_or_none(self.stage_history)
        self.stage_history = history if history is not None else []
        self.errors = ([e for e in list(self.errors)[:10000]
                        if isinstance(e, PipelineError)]
                       if type(self.errors) is list else [])
        self.warnings = ([w for w in
                          (pipeline_warning_or_none(w)
                           for w in list(self.warnings)[:10000]) if w]
                         if type(self.warnings) is list else [])
        # Monotonic error total: clearing the list after
        # add_error must not read fake success (pipeline-e).
        judged_total = pipeline_count_or_none(self._error_total)
        self._error_total = max(
            judged_total or 0, len(self.errors))
        started = pipeline_started_at_or_none(self.started_at)
        self.started_at = started if started is not None else time.time()
        if pipeline_node_id_or_none(self._pipeline_id) is None:
            self._pipeline_id = str(uuid.uuid4())

    @property
    def pipeline_id(self) -> str:
        """Unique identifier for this pipeline execution."""
        return self._pipeline_id

    @property
    def elapsed(self) -> float:
        """Elapsed time since pipeline start in seconds."""
        # Monotonic error total: clearing the list after
        # add_error must not read fake success (pipeline-e).
        judged_total = pipeline_count_or_none(self._error_total)
        self._error_total = max(
            judged_total or 0, len(self.errors))
        started = pipeline_started_at_or_none(self.started_at)
        return time.time() - started if started is not None else 0.0

    def mark_stage(self, stage_name: str) -> None:
        """Record that a stage has been executed.

        Args:
            stage_name: Name of the completed stage.
        """
        judged = pipeline_node_id_or_none(stage_name)
        if judged is not None:
            if not isinstance(self.stage_history, list):
                self.stage_history = []
            if len(self.stage_history) < 10000:
                self.stage_history.append(judged)

    def add_error(self, error: PipelineError) -> None:
        """Add an error to the context.

        Args:
            error: The pipeline error to record.
        """
        if not isinstance(self.errors, list):
            self.errors = []
        judged_total = pipeline_count_or_none(
            getattr(self, "_error_total", 0))
        self._error_total = min(
            max(judged_total or 0, len(self.errors)) + 1,
            10 ** 9)
        if len(self.errors) < 10000:
            self.errors.append(
                error if isinstance(error, PipelineError)
                else PipelineError("pipeline error"))

    def add_warning(self, warning: str) -> None:
        """Add a warning message to the context.

        Args:
            warning: The warning message to record.
        """
        judged = pipeline_warning_or_none(warning)
        if judged is not None:
            if not isinstance(self.warnings, list):
                self.warnings = []
            if len(self.warnings) < 10000:
                self.warnings.append(judged)

    def has_errors(self) -> bool:
        """Check if any errors have been recorded."""
        total = pipeline_count_or_none(
            getattr(self, "_error_total", 0))
        return (isinstance(self.errors, list)
                and len(self.errors) > 0) or bool(total)

    def set_variable(self, key: str, value: Any) -> None:
        """Set a variable in the context.

        Args:
            key: Variable name.
            value: Variable value.
        """
        judged = pipeline_node_id_or_none(key)
        if judged is not None:
            if type(self.variables) is not dict:
                self.variables = pipeline_context_map(self.variables)
            existing = next(
                (k for k in self.variables
                 if type(k) is str
                 and pipeline_identity_fold(k)
                 == pipeline_identity_fold(judged)), None)
            if existing is not None:
                self.variables[existing] = value
            elif len(self.variables) < 10000:
                self.variables[judged] = value

    def get_variable(self, key: str, default: Any = None) -> Any:
        """Get a variable from the context.

        Args:
            key: Variable name.
            default: Default value if key not found.

        Returns:
            The variable value, or default if not found.
        """
        judged = pipeline_node_id_or_none(key)
        if judged is None:
            return default
        if type(self.variables) is not dict:
            self.variables = pipeline_context_map(self.variables)
        existing = next(
            (k for k in self.variables
             if type(k) is str
             and pipeline_identity_fold(k)
             == pipeline_identity_fold(judged)), None)
        return (dict.get(self.variables, existing, default)
                if existing is not None else default)


@dataclass
class PipelineResult:
    """Result of a pipeline execution.

    Attributes:
        status: Final status of the pipeline.
        context: The pipeline context with all state after execution.
        output: The final output data.
        error_count: Number of errors encountered.
        warning_count: Number of warnings encountered.
        stages_completed: Number of stages successfully completed.
        total_stages: Total number of stages in the pipeline.
        duration_seconds: Total wall-clock time of execution.
    """

    status: PipelineStatus
    context: PipelineContext
    output: Any = None
    error_count: int = 0
    warning_count: int = 0
    stages_completed: int = 0
    total_stages: int = 0
    duration_seconds: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.status, PipelineStatus):
            self.status = PipelineStatus.FAILED
        errors = pipeline_count_or_none(self.error_count)
        # Garbage error count fails closed: never fake success.
        self.error_count = errors if errors is not None else 1
        for attr in ("warning_count", "stages_completed", "total_stages"):
            judged = pipeline_count_or_none(getattr(self, attr))
            setattr(self, attr, judged if judged is not None else 0)
        # Counts reconcile with the context they claim to sum:
        # a result hiding context errors read fake success.
        ctx = self.context
        if not isinstance(ctx, PipelineContext):
            # A context-free result read fake success (pipeline-e).
            self.status = PipelineStatus.FAILED
            self.error_count = max(self.error_count, 1)
        if isinstance(ctx, PipelineContext):
            if type(ctx.errors) is list:
                total = pipeline_count_or_none(
                    getattr(ctx, "_error_total", 0)) or 0
                self.error_count = max(
                    self.error_count,
                    min(max(len(ctx.errors), total), 10 ** 9))
            if type(ctx.warnings) is list:
                self.warning_count = max(
                    self.warning_count,
                    min(len(ctx.warnings), 10 ** 9))
        if self.stages_completed > self.total_stages:
            self.status = PipelineStatus.FAILED
            self.error_count = max(self.error_count, 1)
        elif (self.status is PipelineStatus.COMPLETED
              and self.stages_completed < self.total_stages):
            self.status = PipelineStatus.FAILED
            self.error_count = max(self.error_count, 1)
        self.duration_seconds = pipeline_duration_or_zero(
            self.duration_seconds)

    @property
    def success(self) -> bool:
        """Whether the pipeline completed successfully.

        Re-judged on read: post-construction tampering with
        counts/status must not fabricate success.
        """
        ctx = self.context
        if not isinstance(ctx, PipelineContext):
            return False
        if isinstance(ctx, PipelineContext):
            # Errors added after construction (or a tampered
            # error list) must not read fake success.
            total = pipeline_count_or_none(
                getattr(ctx, "_error_total", 0))
            if type(ctx.errors) is not list or ctx.errors \
                    or total is None or total > 0:
                return False
        return pipeline_result_verdict(
            self.status is PipelineStatus.COMPLETED,
            self.error_count, self.stages_completed,
            self.total_stages)

    @property
    def failed(self) -> bool:
        """Whether the pipeline failed."""
        return not self.success


class PipelineStage(ABC, Generic[T, R]):
    """Abstract base class for all pipeline stages.

    A stage represents a single processing step in a pipeline.
    Subclasses must implement the `process` method.

    Attributes:
        name: Human-readable name of the stage.
        description: Optional description of what the stage does.
    """

    def __init__(self, name: Optional[str] = None, description: Optional[str] = None) -> None:
        self.name = pipeline_name_or_default(
            name, self.__class__.__name__)
        self.description = (
            pipeline_error_text(description)
            if isinstance(description, str) and description.strip()
            and pipeline_error_text(description) != "pipeline error"
            else "")
        self._status: PipelineStatus = PipelineStatus.IDLE

    @property
    def status(self) -> PipelineStatus:
        """Current status; tampered values read IDLE (stage-check)."""
        return pipeline_member_or_default(
            self._status, tuple(PipelineStatus), PipelineStatus.IDLE)

    @property
    def stats(self) -> Any:
        """Statistics from the most recent operation.

        唯一权威（backend-five20 分片 B）：BaseSink/BaseSource/
        BaseTransform 此前各写一份相同的 stats 属性（返回各自
        ``_stats``）；统计类型仍归各基类初始化。
        """
        return self._stats

    @abstractmethod
    def process(self, data: T, context: PipelineContext) -> R:
        """Process the input data and return output.

        Args:
            data: Input data to process.
            context: Pipeline context for shared state.

        Returns:
            Processed output data.

        Raises:
            PipelineError: If processing fails.
        """
        ...

    def setup(self, context: PipelineContext) -> None:
        """Called once before the stage processes data.

        Override to perform initialization.

        Args:
            context: Pipeline context.
        """

    def teardown(self, context: PipelineContext) -> None:
        """Called once after the stage finishes processing.

        Override to perform cleanup.

        Args:
            context: Pipeline context.
        """

    def __call__(self, data: T, context: PipelineContext) -> R:
        """Make the stage callable for functional composition.

        Args:
            data: Input data to process.
            context: Pipeline context.

        Returns:
            Processed output data.
        """
        self._status = PipelineStatus.RUNNING
        try:
            self.setup(context)
            result = self.process(data, context)
            context.mark_stage(self.name)
            self._status = PipelineStatus.COMPLETED
            return result
        except PipelineError:
            self._status = PipelineStatus.FAILED
            raise
        except Exception as e:
            self._status = PipelineStatus.FAILED
            raise PipelineError(
                f"Stage '{self.name}' failed: {type(e).__name__}",
                stage_name=self.name,
                original_error=e,
            ) from e
        finally:
            try:
                self.teardown(context)
            except Exception as te:
                logger.warning(
                    "Teardown failed for stage '%s': %s",
                    self.name, type(te).__name__)

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name={self.name!r})>"


class PipelineHooks:
    """Hook system for pipeline lifecycle events.

    Provides callback hooks that are invoked at various points
    during pipeline execution. Multiple callbacks can be registered
    for each hook point.

    Hook points:
        - on_start: Called when pipeline starts execution.
        - on_stage_start: Called before each stage begins.
        - on_stage_end: Called after each stage completes.
        - on_end: Called when pipeline finishes (success or failure).
        - on_error: Called when an error occurs during execution.
        - on_pause: Called when pipeline is paused.
        - on_resume: Called when pipeline is resumed.
    """

    _VALID_HOOKS = (
        "on_start", "on_stage_start", "on_stage_end", "on_end",
        "on_error", "on_pause", "on_resume",
    )

    def __init__(self) -> None:
        self._hooks: Dict[str, List[Callable[..., None]]] = {
            name: [] for name in self._VALID_HOOKS
        }

    def _judged_hooks(self) -> Dict[str, List[Callable[..., None]]]:
        """Tampered _hooks reads judged buckets, never crashes."""
        raw = self._hooks if type(self._hooks) is dict else {}
        self._hooks = {
            name: judged_callbacks(raw.get(name))
            for name in self._VALID_HOOKS
        }
        return self._hooks

    def snapshot(self) -> Dict[str, List[Callable[..., None]]]:
        return {name: list(cbs)
                for name, cbs in self._judged_hooks().items()}

    def register(self, hook_name: str, callback: Callable[..., None]) -> None:
        """Register a callback for a hook point.

        Raises:
            ValueError: If hook_name is not a recognized hook, the
                callback is not callable, or the hook is full.
        """
        judged = hook_name_or_none(hook_name, self._VALID_HOOKS)
        if judged is None:
            raise ValueError(
                f"Unknown hook. Valid hooks: {list(self._VALID_HOOKS)}"
            )
        hooks = self._judged_hooks()
        hooks[judged] = register_callback(hooks[judged], callback)

    def unregister(self, hook_name: str, callback: Callable[..., None]) -> bool:
        """Unregister by identity; evil-eq never removes another."""
        judged = hook_name_or_none(hook_name, self._VALID_HOOKS)
        if judged is None:
            return False
        hooks = self._judged_hooks()
        hooks[judged], removed = unregister_callback(
            hooks[judged], callback)
        return removed

    def fire(self, hook_name: str, *args: Any, **kwargs: Any) -> None:
        """Fire a hook over a judged snapshot; errors never propagate."""
        judged = hook_name_or_none(hook_name, self._VALID_HOOKS)
        if judged is None:
            return
        for callback in judged_callbacks(self._judged_hooks()[judged]):
            try:
                callback(*args, **kwargs)
            except Exception as e:
                logger.error("Hook callback '%s' failed: %s",
                             judged, type(e).__name__)

    def _fluent(self, hook_name: str, callback) -> "PipelineHooks":
        """on_* 流式注册唯一判定（backend-five23）：五处此前逐字
        复制 register+return self。"""
        self.register(hook_name, callback)
        return self

    def on_start(self, callback: Callable[[PipelineContext], None]) -> "PipelineHooks":
        """Register an on_start callback (fluent style)."""
        return self._fluent("on_start", callback)

    def on_stage_start(
        self, callback: Callable[[str, PipelineContext], None]
    ) -> "PipelineHooks":
        """Register an on_stage_start callback (fluent style)."""
        return self._fluent("on_stage_start", callback)

    def on_stage_end(
        self, callback: Callable[[str, Any, PipelineContext], None]
    ) -> "PipelineHooks":
        """Register an on_stage_end callback (fluent style)."""
        return self._fluent("on_stage_end", callback)

    def on_end(self, callback: Callable[[PipelineResult], None]) -> "PipelineHooks":
        """Register an on_end callback (fluent style)."""
        return self._fluent("on_end", callback)

    def on_error(self, callback: Callable[[PipelineError, PipelineContext], None]) -> "PipelineHooks":
        """Register an on_error callback (fluent style)."""
        return self._fluent("on_error", callback)


class DAGNode:
    """A node in the pipeline DAG (Directed Acyclic Graph).

    Represents a stage and its connections to other stages.

    Attributes:
        stage: The pipeline stage for this node.
        predecessors: List of node IDs that must complete before this node.
        successors: List of node IDs that depend on this node.
    """

    def __init__(self, node_id: str, stage: PipelineStage) -> None:
        judged = pipeline_node_id_or_none(node_id)
        if judged is None or not isinstance(stage, PipelineStage):
            raise ValueError("Invalid pipeline node")
        self.node_id = judged
        self.stage = stage
        self.predecessors: List[str] = []
        self.successors: List[str] = []

    def __repr__(self) -> str:
        return f"<DAGNode(id={self.node_id!r}, stage={self.stage.name!r})>"


class Pipeline:
    """Base pipeline class with DAG-based execution support.

    Supports both linear pipelines and complex DAG-structured pipelines
    with branching and merging. Provides hooks for observability and
    a rich result object.

    Attributes:
        name: Name of the pipeline.
        status: Current pipeline status.
        hooks: PipelineHooks instance for lifecycle callbacks.
    """

    def __init__(
        self,
        name: str = "pipeline",
        hooks: Optional[PipelineHooks] = None,
    ) -> None:
        self.name = pipeline_name_or_default(name, "pipeline")
        self._status: PipelineStatus = PipelineStatus.IDLE
        self.hooks = hooks if isinstance(hooks, PipelineHooks) \
            else PipelineHooks()
        self._nodes: Dict[str, DAGNode] = {}
        self._entry_points: List[str] = []
        self._exit_points: List[str] = []

    @property
    def status(self) -> PipelineStatus:
        """Current status; tampered values read IDLE (stage-check)."""
        return pipeline_member_or_default(
            self._status, tuple(PipelineStatus), PipelineStatus.IDLE)

    @status.setter
    def status(self, value: PipelineStatus) -> None:
        self._status = value

    # --- DAG construction ---

    def add_stage(
        self,
        stage: PipelineStage,
        *,
        node_id: Optional[str] = None,
        after: Optional[List[str]] = None,
        before: Optional[List[str]] = None,
    ) -> str:
        """Add a stage to the pipeline DAG.

        Args:
            stage: The pipeline stage to add.
            node_id: Optional unique identifier for this node. Auto-generated if None.
            after: List of node IDs that must complete before this stage runs.
            before: List of node IDs that this stage must complete before.

        Returns:
            The node ID of the added stage.

        Raises:
            ValueError: If node_id already exists or would create a cycle.
        """
        if not isinstance(stage, PipelineStage):
            raise ValueError("Pipeline stage must be a PipelineStage")
        if any(node.stage is stage for node in self._nodes.values()):
            # One instance in two nodes shares status/stats and
            # silently overwrites its own first run (stage-check).
            raise ValueError("Stage instance already in pipeline")
        nid = (pipeline_node_id_or_none(node_id) if node_id is not None
               else pipeline_node_id_or_none(stage.name))
        if nid is None:
            raise ValueError("Invalid pipeline node id")
        if any(pipeline_identity_fold(existing)
               == pipeline_identity_fold(nid)
               for existing in self._nodes):
            raise ValueError(f"Node '{nid}' already exists in pipeline '{self.name}'")
        preds = pipeline_node_refs_or_none(after)
        succs = pipeline_node_refs_or_none(before)
        if preds is None or succs is None:
            raise ValueError("Invalid pipeline node references")
        # Case spellings resolve to the one canonical node,
        # never a second/ghost identity (pipeline-check-d).
        by_fold = {pipeline_identity_fold(existing): existing
                   for existing in self._nodes}
        preds = [by_fold.get(pipeline_identity_fold(ref), ref)
                 for ref in preds]
        succs = [by_fold.get(pipeline_identity_fold(ref), ref)
                 for ref in succs]
        for pred_id in preds:
            if pred_id == nid or pred_id not in self._nodes:
                raise ValueError(
                    f"Cannot add '{nid}' after '{pred_id}': node does not exist")
        for succ_id in succs:
            if succ_id == nid or succ_id not in self._nodes:
                raise ValueError(
                    f"Cannot add '{nid}' before '{succ_id}': node does not exist")
        # All validation before any mutation: a failed add must
        # leave no node or partial edges registered.
        node = DAGNode(nid, stage)
        node.predecessors = list(preds)
        node.successors = list(succs)
        self._nodes[nid] = node
        for pred_id in preds:
            self._nodes[pred_id].successors.append(nid)
        for succ_id in succs:
            self._nodes[succ_id].predecessors.append(nid)
        try:
            self._validate_no_cycles()
        except ValueError:
            for pred_id in preds:
                self._nodes[pred_id].successors.remove(nid)
            for succ_id in succs:
                self._nodes[succ_id].predecessors.remove(nid)
            del self._nodes[nid]
            self._recompute_entry_exit()
            raise
        self._recompute_entry_exit()
        return nid

    def connect(self, from_node: str, to_node: str) -> None:
        """Connect two existing nodes in the DAG.

        Args:
            from_node: Source node ID.
            to_node: Target node ID.

        Raises:
            ValueError: If either node doesn't exist or connection would create a cycle.
        """
        src = pipeline_node_id_or_none(from_node)
        dst = pipeline_node_id_or_none(to_node)
        by_fold = {pipeline_identity_fold(existing): existing
                   for existing in self._nodes}
        src = by_fold.get(
            pipeline_identity_fold(src), src) if src else None
        dst = by_fold.get(
            pipeline_identity_fold(dst), dst) if dst else None
        if src is None or src not in self._nodes:
            raise ValueError("Source node not found")
        if dst is None or dst not in self._nodes:
            raise ValueError("Target node not found")
        if src == dst:
            raise ValueError("Cannot connect a node to itself")
        if (pipeline_node_refs_or_none(
                self._nodes[src].successors) is None
                or pipeline_node_refs_or_none(
                    self._nodes[dst].predecessors) is None):
            raise ValueError("Invalid pipeline node references")
        if dst in self._nodes[src].successors:
            return  # already connected: no duplicate edges
        self._nodes[src].successors.append(dst)
        self._nodes[dst].predecessors.append(src)
        try:
            self._validate_no_cycles()
        except ValueError:
            self._nodes[src].successors.remove(dst)
            self._nodes[dst].predecessors.remove(src)
            raise
        self._recompute_entry_exit()

    def _recompute_entry_exit(self) -> None:
        """Recompute entry and exit point lists."""
        self._entry_points = [
            nid for nid, node in self._nodes.items() if not node.predecessors
        ]
        self._exit_points = [
            nid for nid, node in self._nodes.items() if not node.successors
        ]

    def _judged_predecessors(self) -> Dict[str, List[str]]:
        """Predecessor refs judged whole; ghosts fail closed.

        Filtering ghost refs silently rewrote the DAG shape
        (pipeline-check-c).
        """
        out: Dict[str, List[str]] = {}
        succ_map: Dict[str, List[str]] = {}
        for nid, node in self._nodes.items():
            refs = pipeline_node_refs_or_none(node.predecessors)
            succs = pipeline_node_refs_or_none(node.successors)
            # Asymmetric/duplicate edges and key/node mismatch
            # silently rewired inputs and exits (pipeline-check-d).
            if refs is None or succs is None or nid in refs \
                    or node.node_id != nid \
                    or not isinstance(node.stage, PipelineStage) \
                    or len(refs) != len(node.predecessors) \
                    or len(succs) != len(node.successors) \
                    or any(r not in self._nodes for r in refs) \
                    or any(r not in self._nodes for r in succs):
                raise ValueError(
                    f"Invalid pipeline node references in '{self.name}'")
            out[nid] = refs
            succ_map[nid] = succs
        for nid, refs in out.items():
            if any(nid not in succ_map[ref] for ref in refs) \
                    or any(nid not in out[succ]
                           for succ in succ_map[nid]):
                raise ValueError(
                    f"Invalid pipeline node references in '{self.name}'")
        return out

    def _validate_no_cycles(self) -> None:
        """Validate that the DAG has no cycles.

        Raises:
            ValueError: If a cycle is detected.
        """
        if not self._nodes:
            return
        # 环判定唯一权威 src.common.topo_sort（graphlib）；
        # 旧手写 Kahn 已删，错误文案不变。
        try:
            topological_order(
                list(self._nodes),
                self._judged_predecessors(),
            )
        except TopoCycleError as exc:
            raise ValueError(
                f"Cycle detected in pipeline '{self.name}' DAG"
            ) from exc

    def topological_order(self) -> List[str]:
        """Return node IDs in topological order.

        Returns:
            List of node IDs in valid execution order.

        Raises:
            ValueError: If a cycle is detected (旧面静默返部分序，
            现 fail-closed 与 _validate_no_cycles 同口径）。
        """
        if not self._nodes:
            return []
        try:
            return topological_order(
                list(self._nodes),
                self._judged_predecessors(),
            )
        except TopoCycleError as exc:
            raise ValueError(
                f"Cycle detected in pipeline '{self.name}' DAG"
            ) from exc

    # --- Execution ---

    def run(self, initial_data: Any = None) -> PipelineResult:
        """Execute the pipeline with the given initial data.

        Args:
            initial_data: Data to feed into the entry point(s) of the pipeline.

        Returns:
            PipelineResult with the outcome of the execution.
        """
        start_time = time.time()
        self.name = pipeline_name_or_default(self.name, "pipeline")
        if not isinstance(self.hooks, PipelineHooks):
            # Tampered hooks crashed run() and left status
            # RUNNING forever (stage-check).
            self.hooks = PipelineHooks()
        context = PipelineContext(data=initial_data)
        context.metadata["pipeline_name"] = self.name

        self.status = PipelineStatus.RUNNING
        self.hooks.fire("on_start", context)

        node_outputs: Dict[str, Any] = {}
        completed: Set[str] = set()
        stages_completed = 0

        try:
            order = self.topological_order()

            for nid in order:
                node = self._nodes[nid]
                stage = node.stage

                # Gather inputs from predecessors
                if not node.predecessors:
                    stage_input = initial_data
                elif len(node.predecessors) == 1:
                    stage_input = node_outputs[node.predecessors[0]]
                else:
                    # Merge multiple inputs into a dict keyed by predecessor node ID
                    stage_input = {
                        pred: node_outputs[pred] for pred in node.predecessors
                    }

                # Tampered stage.name must not ride hooks raw
                # (pipeline-e); the node id is canonical.
                judged_name = pipeline_node_id_or_none(
                    stage.name) or nid
                self.hooks.fire(
                    "on_stage_start", judged_name, context)

                try:
                    output = stage(stage_input, context)
                    stream = pipeline_stream_or_none(output)
                    if stream is not None:
                        # Consume inside the result: a generator
                        # stage read COMPLETED before its stream
                        # ran, and its error surfaced later
                        # outside the result (stage-check).
                        items = []
                        for item in stream:
                            items.append(item)
                            if len(items) > PIPELINE_STREAM_CAP:
                                raise PipelineError(
                                    "Stage stream exceeds cap",
                                    stage_name=judged_name)
                        output = items
                    node_outputs[nid] = output
                    completed.add(nid)
                    stages_completed += 1

                    self.hooks.fire(
                        "on_stage_end", judged_name, output,
                        context)

                except PipelineError as pe:
                    pe.pipeline_name = self.name
                    context.add_error(pe)
                    self.hooks.fire("on_error", pe, context)
                    raise

            # Collect final output from exit points (recomputed:
            # tampered entry/exit lists must not invent ghosts)
            self._recompute_entry_exit()
            if len(self._exit_points) == 1:
                final_output = node_outputs[self._exit_points[0]]
            elif len(self._exit_points) > 1:
                final_output = {ep: node_outputs[ep] for ep in self._exit_points}
            else:
                final_output = None

            self.status = PipelineStatus.COMPLETED
            result = PipelineResult(
                status=PipelineStatus.COMPLETED,
                context=context,
                output=final_output,
                error_count=max(len(context.errors), context._error_total),
                warning_count=len(context.warnings),
                stages_completed=stages_completed,
                total_stages=len(self._nodes),
                duration_seconds=time.time() - start_time,
            )

        except PipelineError:
            self.status = PipelineStatus.FAILED
            result = PipelineResult(
                status=PipelineStatus.FAILED,
                context=context,
                output=None,
                error_count=max(len(context.errors), context._error_total),
                warning_count=len(context.warnings),
                stages_completed=stages_completed,
                total_stages=len(self._nodes),
                duration_seconds=time.time() - start_time,
            )
        except Exception as e:
            self.status = PipelineStatus.FAILED
            pe = PipelineError(
                f"Pipeline '{self.name}' failed unexpectedly: {type(e).__name__}",
                pipeline_name=self.name,
                original_error=e,
            )
            context.add_error(pe)
            self.hooks.fire("on_error", pe, context)
            result = PipelineResult(
                status=PipelineStatus.FAILED,
                context=context,
                output=None,
                error_count=max(len(context.errors), context._error_total),
                warning_count=len(context.warnings),
                stages_completed=stages_completed,
                total_stages=len(self._nodes),
                duration_seconds=time.time() - start_time,
            )

        self.hooks.fire("on_end", result)
        return result

    def run_async(self, initial_data: Any = None) -> "PipelineResult":
        """Alias for run() — async variant reserved for future use.

        Args:
            initial_data: Data to feed into the pipeline.

        Returns:
            PipelineResult with the outcome.
        """
        return self.run(initial_data)

    # --- Convenience constructors ---

    @classmethod
    def from_stages(
        cls,
        stages: List[PipelineStage],
        name: str = "pipeline",
        hooks: Optional[PipelineHooks] = None,
    ) -> "Pipeline":
        """Create a linear pipeline from an ordered list of stages.

        Args:
            stages: Ordered list of stages (first runs first).
            name: Pipeline name.
            hooks: Optional hooks instance.

        Returns:
            A new Pipeline instance with the stages connected linearly.
        """
        if not isinstance(stages, (list, tuple)):
            raise ValueError("Pipeline stages must be a list of stages")
        pipeline = cls(name=name, hooks=hooks)
        prev_id: Optional[str] = None
        for stage in stages:
            after = [prev_id] if prev_id else None
            nid = pipeline.add_stage(stage, after=after)
            prev_id = nid
        return pipeline

    @property
    def stage_count(self) -> int:
        """Total number of stages in the pipeline."""
        return len(self._nodes)

    def __repr__(self) -> str:
        return (
            f"<Pipeline(name={self.name!r}, stages={self.stage_count}, "
            f"status={self.status.name})>"
        )


class GeneratorPipelineStage(PipelineStage[T, Generator[R, None, None]], Generic[T, R]):
    """Base class for stages that produce streaming/generator output.

    Subclasses should implement `process_stream` to yield results
    incrementally rather than returning a single value.
    """

    def process(self, data: T, context: PipelineContext) -> Generator[R, None, None]:
        """Process data and return a generator of results.

        Args:
            data: Input data to process.
            context: Pipeline context.

        Yields:
            Processed items one at a time.
        """
        yield from self.process_stream(data, context)

    def __call__(self, data: T, context: PipelineContext):
        self._status = PipelineStatus.RUNNING
        try:
            self.setup(context)
            stream = self.process_stream(data, context)
            iter(stream)
        except PipelineError:
            self._status = PipelineStatus.FAILED
            raise
        except Exception as e:
            self._status = PipelineStatus.FAILED
            raise PipelineError(
                f"Stage '{self.name}' failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e

        def _wrapped():
            try:
                yield from stream
            except GeneratorExit:
                # Abandoned mid-stream: never completed, and
                # teardown still runs in finally (stage-check).
                self._status = PipelineStatus.FAILED
                raise
            except PipelineError:
                self._status = PipelineStatus.FAILED
                raise
            except Exception as e:
                self._status = PipelineStatus.FAILED
                raise PipelineError(
                    f"Stage '{self.name}' failed: "
                    f"{type(e).__name__}",
                    stage_name=self.name,
                    original_error=e) from e
            else:
                context.mark_stage(self.name)
                self._status = PipelineStatus.COMPLETED
            finally:
                try:
                    self.teardown(context)
                except Exception as te:
                    logger.warning(
                        "Teardown failed for stage '%s': %s",
                        self.name, type(te).__name__)

        return _wrapped()

    @abstractmethod
    def process_stream(self, data: T, context: PipelineContext) -> Generator[R, None, None]:
        """Process data as a stream, yielding results incrementally.

        Args:
            data: Input data to process.
            context: Pipeline context.

        Yields:
            Individual processed items.
        """
        ...
