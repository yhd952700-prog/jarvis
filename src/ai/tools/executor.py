"""Tool executor for Jarvis AI OS.

Provides tool selection, parameter extraction and validation,
execution with timeout and error handling, result formatting,
batch execution, and tool call statistics.

The executor sits between the reasoning layer and individual tools,
handling the logistics of choosing the right tool, preparing inputs,
and managing execution.
"""
from __future__ import annotations

import contextvars
import math
import time
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.common.tool_value import (
    tool_audit_text,
    tool_label_or_none,
    tool_timeout_or_none,
    tool_top_k_or_none,
)

from .base import (
    BaseTool,
    BaseToolRegistry,
    ToolResult,
    ResultStatus,
    ToolCategory,
)


# ======================================================================
# Tool Selection
# ======================================================================

@dataclass
class ToolCandidate:
    """A candidate tool for a task, with a relevance score."""

    tool_name: str
    score: float  # 0.0 - 1.0
    reason: str
    matched_keywords: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if tool_label_or_none(self.tool_name) is None:
            raise ValueError("candidate tool_name shape invalid")
        if isinstance(self.score, bool) or not isinstance(
                self.score, (int, float)) \
                or not math.isfinite(float(self.score)) \
                or not 0.0 <= float(self.score) <= 1.0:
            raise ValueError("candidate score shape invalid")
        self.score = float(self.score)
        if not isinstance(self.reason, str):
            raise ValueError("candidate reason shape invalid")
        self.reason = self.reason[:1000]
        if not isinstance(self.matched_keywords, (list, tuple)):
            raise ValueError("candidate keywords shape invalid")
        self.matched_keywords = [
            k for k in self.matched_keywords if isinstance(k, str)][:32]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "score": self.score,
            "reason": self.reason,
            "matched_keywords": list(self.matched_keywords),
        }


# ======================================================================
# Execution Statistics
# ======================================================================

@dataclass
class ToolCallStats:
    """Statistics for a single tool call."""

    tool_name: str
    status: ResultStatus
    execution_time_ms: float
    input_size: int
    output_size: int
    error: Optional[str] = None

    def __post_init__(self) -> None:
        if tool_label_or_none(self.tool_name) is None:
            raise ValueError("call stats tool_name shape invalid")
        if not isinstance(self.status, ResultStatus):
            raise ValueError("call stats status shape invalid")
        if isinstance(self.execution_time_ms, bool) or not isinstance(
                self.execution_time_ms, (int, float)) \
                or not math.isfinite(float(self.execution_time_ms)) \
                or self.execution_time_ms < 0:
            raise ValueError("call stats time shape invalid")
        for attr in ("input_size", "output_size"):
            value = getattr(self, attr)
            if isinstance(value, bool) or not isinstance(value, int) \
                    or value < 0:
                raise ValueError(f"call stats {attr} shape invalid")
        if self.error is not None and not isinstance(self.error, str):
            raise ValueError("call stats error shape invalid")
        if isinstance(self.error, str):
            self.error = self.error[:2000]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "status": self.status.value,
            "execution_time_ms": self.execution_time_ms,
            "input_size": self.input_size,
            "output_size": self.output_size,
            "error": self.error,
        }


@dataclass
class ToolExecutorStats:
    """Aggregate statistics for the tool executor."""

    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    timeout_calls: int = 0
    total_time_ms: float = 0.0
    tool_stats: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    call_history: List[ToolCallStats] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "timeout_calls": self.timeout_calls,
            "total_time_ms": round(self.total_time_ms, 3),
            "avg_time_ms": round(
                self.total_time_ms / max(1, self.total_calls), 3
            ),
            "success_rate": round(
                self.successful_calls / max(1, self.total_calls), 3
            ),
            "per_tool": dict(self.tool_stats),
        }


# ======================================================================
# Batch Execution Result
# ======================================================================

@dataclass
class BatchResult:
    """Result of a batch tool execution."""

    results: List[ToolResult]
    total_calls: int
    successful: int
    failed: int
    total_time_ms: float

    def __post_init__(self):
        if not isinstance(self.results, list) or any(
                not isinstance(r, ToolResult) for r in self.results):
            raise ValueError("batch results must be ToolResult list")
        ok = sum(1 for r in self.results if r.ok)
        if self.total_calls != len(self.results) or self.successful != ok \
                or self.failed != len(self.results) - ok:
            raise ValueError("batch result counts inconsistent")
        if isinstance(self.total_time_ms, bool) or not isinstance(
                self.total_time_ms, (int, float)) \
                or not math.isfinite(self.total_time_ms) or self.total_time_ms < 0:
            raise ValueError("batch total_time_ms invalid")

    @property
    def all_succeeded(self) -> bool:
        return self.total_calls > 0 and self.successful == self.total_calls

    def to_dict(self) -> Dict[str, Any]:
        return {
            "results": [r.to_dict() for r in self.results],
            "total_calls": self.total_calls,
            "successful": self.successful,
            "failed": self.failed,
            "total_time_ms": self.total_time_ms,
            "all_succeeded": self.all_succeeded,
        }


# ======================================================================
# Tool Executor
# ======================================================================

class ToolExecutor:
    """Tool execution manager.

    Handles tool selection, parameter validation, execution with
    timeout and error handling, result formatting, batch execution,
    and call statistics tracking.

    Usage::

        executor = ToolExecutor(registry)
        result = executor.execute("calculator", expression="2 + 2")

        # Select best tool for a task
        candidates = executor.select_tools("calculate the area of a circle")

        # Batch execution
        batch_result = executor.batch_execute([
            ("calculator", {"expression": "2 + 2"}),
            ("datetime", {"operation": "now"}),
        ])
    """

    def __init__(
        self,
        registry: Optional[BaseToolRegistry] = None,
        default_timeout: float = 30.0,
    ):
        """Initialize the tool executor.

        Args:
            registry: Tool registry to use. Creates a new one if None.
            default_timeout: Default execution timeout in seconds.
        """
        if registry is not None and not isinstance(registry, BaseToolRegistry):
            raise ValueError("tool registry shape invalid")
        self.registry = registry or BaseToolRegistry()
        judged_timeout = tool_timeout_or_none(default_timeout)
        if judged_timeout is None:
            raise ValueError("tool timeout shape invalid")
        self.default_timeout = judged_timeout
        self._stats = ToolExecutorStats()
        self._keyword_map: Dict[str, List[str]] = {}
        self._build_keyword_map()

    # ------------------------------------------------------------------
    # Tool Selection
    # ------------------------------------------------------------------

    def select_tools(
        self,
        task_description: str,
        top_k: int = 3,
    ) -> List[ToolCandidate]:
        """Select the most relevant tools for a task description.

        Uses keyword matching and heuristic scoring to rank tools.

        Args:
            task_description: Description of the task to accomplish.
            top_k: Number of top candidates to return.

        Returns:
            List of ToolCandidate objects, sorted by relevance score.
        """
        if not isinstance(task_description, str):
            return []
        judged_top_k = tool_top_k_or_none(top_k)
        if judged_top_k is None:
            return []
        top_k = judged_top_k
        task_lower = task_description[:10000].lower()
        task_words = set(task_lower.split())
        candidates: List[ToolCandidate] = []

        for tool in self.registry.list_all():
            score, matched, reason = self._score_tool(tool, task_lower, task_words)
            if score > 0:
                candidates.append(ToolCandidate(
                    tool_name=tool.name,
                    score=score,
                    reason=reason,
                    matched_keywords=matched,
                ))

        # Sort by score descending
        candidates.sort(key=lambda c: c.score, reverse=True)
        return candidates[:top_k]

    def select_best(self, task_description: str) -> Optional[str]:
        """Select the single best tool for a task.

        Args:
            task_description: Description of the task.

        Returns:
            Name of the best tool, or None if no good match.
        """
        candidates = self.select_tools(task_description, top_k=1)
        if candidates and candidates[0].score >= 0.15:
            return candidates[0].tool_name
        return None

    def _score_tool(
        self,
        tool: BaseTool,
        task_lower: str,
        task_words: set,
    ) -> tuple[float, List[str], str]:
        """Score a tool's relevance to a task.

        Returns:
            Tuple of (score, matched_keywords, reason).
        """
        score = 0.0
        matched: List[str] = []
        reasons: List[str] = []

        # Check tool name
        if tool_label_or_none(tool.name) is None or not isinstance(
                tool.description, str):
            return 0.0, [], "invalid tool shape"
        tool_name_lower = tool.name.lower()
        if tool_name_lower in task_lower:
            score += 0.5
            matched.append(tool.name)
            reasons.append(f"tool name '{tool.name}' mentioned")

        # Check description keywords
        desc_words = set(tool.description[:4000].lower().split())
        desc_matches = task_words & desc_words
        if desc_matches:
            match_score = min(0.3, len(desc_matches) * 0.05)
            score += match_score
            matched.extend(list(desc_matches)[:5])
            reasons.append(f"{len(desc_matches)} description keyword matches")

        # Check category keywords
        category_keywords = {
            ToolCategory.COMPUTATION: {"calculate", "compute", "math", "code",
                                       "evaluate", "run", "execute", "sum",
                                       "equation", "formula", "plus", "minus",
                                       "times", "divide", "multiply", "add",
                                       "subtract", "area", "volume", "solver",
                                       "calculation", "arithmetic", "expression"},
            ToolCategory.INFORMATION: {"search", "find", "look up", "query",
                                       "information", "knowledge", "research",
                                       "lookup"},
            ToolCategory.MEMORY: {"remember", "recall", "memory", "store",
                                  "save", "retrieve", "forget", "memorize"},
            ToolCategory.UTILITY: {"time", "date", "now", "today", "clock",
                                   "utility", "tool"},
            ToolCategory.FILE: {"file", "read", "write", "save to", "load from",
                                "directory", "folder", "path"},
            ToolCategory.ANALYSIS: {"analyze", "compare", "statistics",
                                    "data", "report", "summarize"},
            ToolCategory.CREATIVE: {"generate", "create", "write", "design",
                                    "creative", "imagine"},
            ToolCategory.COMMUNICATION: {"send", "message", "notify",
                                         "email", "chat", "tell"},
        }

        cat_words = category_keywords.get(tool.category, set())
        cat_matches = task_words & cat_words
        if cat_matches:
            match_score = min(0.5, len(cat_matches) * 0.15)
            score += match_score
            matched.extend(list(cat_matches)[:3])
            reasons.append(f"{len(cat_matches)} category keyword matches")

        # Normalize score
        score = min(1.0, score)

        reason = "; ".join(reasons) if reasons else "no direct match"
        return score, matched, reason

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def execute(
        self,
        tool_name: str,
        timeout: Optional[float] = None,
        **params: Any,
    ) -> ToolResult:
        """Execute a tool by name with the given parameters.

        Args:
            tool_name: Name of the tool to execute.
            timeout: Optional timeout override (in seconds).
            **params: Tool parameters.

        Returns:
            ToolResult with the execution outcome.
        """
        judged_name = tool_label_or_none(tool_name)
        if judged_name is None:
            return ToolResult.failure("Tool not found")
        tool_name = judged_name
        if timeout is not None and tool_timeout_or_none(timeout) is None:
            result = ToolResult.failure("tool timeout shape invalid")
            self._record_call(tool_name, result, params)
            return result
        tool = self.registry.get(tool_name)
        if tool is None:
            result = ToolResult.failure(f"Tool not found: {tool_name}")
            self._record_call(tool_name, result, params)
            return result

        # Validate parameters
        valid, error = tool.validate_params(params)
        if not valid:
            result = ToolResult.failure(f"Parameter validation failed: {error}")
            self._record_call(tool_name, result, params)
            return result

        # Execute with timeout
        timeout_val = tool_timeout_or_none(timeout) \
            if timeout is not None else self.default_timeout
        result = self._execute_with_timeout(tool, params, timeout_val)

        self._record_call(tool_name, result, params)
        return result

    def _execute_with_timeout(
        self,
        tool: BaseTool,
        params: Dict[str, Any],
        timeout: float,
    ) -> ToolResult:
        """Execute a tool with a timeout using a thread.

        Note: For tools that don't cooperate with thread interruption,
        the timeout is best-effort. The tool thread may continue running
        but the result will be returned as a timeout.
        """
        result_container: List[Optional[ToolResult]] = [None]
        exception_container: List[Optional[Exception]] = [None]

        def run_tool():
            # 工具内部可能调用模型（prose/network_bus 等）。线程默认不继承
            # ContextVar，这里复制一次，让工具消耗的 token 记回当前账本作用域。
            ctx = contextvars.copy_context()
            try:
                result_container[0] = ctx.run(tool.execute, **params)
            except Exception as e:
                exception_container[0] = e

        judged_timeout = tool_timeout_or_none(timeout)
        if judged_timeout is None:
            return ToolResult.failure("tool timeout shape invalid")
        timeout = judged_timeout
        thread = threading.Thread(target=run_tool, daemon=True)
        thread.start()
        thread.join(timeout=timeout)

        if thread.is_alive():
            return ToolResult.timeout(
                f"Tool '{tool.name}' exceeded {timeout}s timeout"
            )

        if exception_container[0] is not None:
            return ToolResult.failure(
                tool_audit_text(str(exception_container[0]), 2000)
                or type(exception_container[0]).__name__)

        if result_container[0] is not None:
            return result_container[0]

        return ToolResult.failure("Tool execution produced no result")

    # ------------------------------------------------------------------
    # Batch Execution
    # ------------------------------------------------------------------

    def batch_execute(
        self,
        calls: List[tuple[str, Dict[str, Any]]],
        stop_on_error: bool = False,
        timeout: Optional[float] = None,
    ) -> BatchResult:
        """Execute multiple tool calls in sequence.

        Args:
            calls: List of (tool_name, params_dict) tuples.
            stop_on_error: If True, stop at the first failure.
            timeout: Optional timeout per call.

        Returns:
            BatchResult with all results.
        """
        from src.common.batch_result import batch_calls_or_raise

        calls = batch_calls_or_raise(calls, stop_on_error, timeout)
        start_time = time.time()
        results: List[ToolResult] = []
        successful = 0
        failed = 0

        for tool_name, params in calls:
            result = self.execute(tool_name, timeout=timeout, **params)
            results.append(result)

            if result.ok:
                successful += 1
            else:
                failed += 1
                if stop_on_error:
                    break

        total_time = (time.time() - start_time) * 1000

        return BatchResult(
            results=results,
            total_calls=len(results),
            successful=successful,
            failed=failed,
            total_time_ms=round(total_time, 2),
        )

    # ------------------------------------------------------------------
    # Result Formatting
    # ------------------------------------------------------------------

    def format_result(self, result: ToolResult, style: str = "text") -> str:
        """Format a tool result for display.

        Args:
            result: The tool result to format.
            style: Formatting style ('text', 'json', 'brief').

        Returns:
            Formatted string representation.
        """
        if not isinstance(result, ToolResult):
            return "[FAILED] invalid tool result"
        if style == "json":
            import json
            return json.dumps(result.to_dict(), indent=2, default=str)

        elif style == "brief":
            if result.ok:
                output = str(result.output)[:200]
                return f"[OK] {output}"
            else:
                return f"[FAILED] {result.error}"

        else:  # text
            lines = [f"Status: {result.status.value}"]
            if result.ok:
                lines.append(f"Output: {result.output}")
            else:
                lines.append(f"Error: {result.error}")
            lines.append(f"Execution time: {result.execution_time_ms:.2f}ms")
            if result.metadata:
                lines.append(f"Metadata: {result.metadata}")
            return "\n".join(lines)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    @property
    def stats(self) -> ToolExecutorStats:
        """Get execution statistics."""
        return self._stats

    def reset_stats(self) -> None:
        """Reset all statistics."""
        self._stats = ToolExecutorStats()

    def _record_call(
        self,
        tool_name: str,
        result: ToolResult,
        params: Dict[str, Any],
    ) -> None:
        """Record a tool call in statistics."""
        self._stats.total_calls += 1
        self._stats.total_time_ms += result.execution_time_ms

        if result.status == ResultStatus.SUCCESS:
            self._stats.successful_calls += 1
        elif result.status == ResultStatus.TIMEOUT:
            self._stats.timeout_calls += 1
            self._stats.failed_calls += 1
        else:
            self._stats.failed_calls += 1

        # Per-tool stats
        if tool_name not in self._stats.tool_stats:
            self._stats.tool_stats[tool_name] = {
                "calls": 0,
                "success": 0,
                "failures": 0,
                "total_time_ms": 0.0,
            }

        ts = self._stats.tool_stats[tool_name]
        ts["calls"] += 1
        if result.ok:
            ts["success"] += 1
        else:
            ts["failures"] += 1
        ts["total_time_ms"] += result.execution_time_ms

        # Call history (sizes only; never str() an unbounded payload)
        output_size = len(result.output) \
            if isinstance(result.output, (str, bytes, list, dict)) else 0
        input_size = sum(
            len(k) + (len(v) if isinstance(v, (str, bytes, list, dict))
                      else 0)
            for k, v in params.items() if isinstance(k, str)) \
            if isinstance(params, dict) else 0
        self._stats.call_history.append(ToolCallStats(
            tool_name=tool_name,
            status=result.status,
            execution_time_ms=result.execution_time_ms,
            input_size=input_size,
            output_size=output_size,
            error=result.error,
        ))

        # Keep history bounded
        if len(self._stats.call_history) > 1000:
            self._stats.call_history = self._stats.call_history[-1000:]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_keyword_map(self) -> None:
        """Build a keyword-to-tools map for faster selection."""
        self._keyword_map.clear()
        for tool in self.registry.list_all():
            if tool_label_or_none(tool.name) is None:
                continue
            keywords = self._extract_keywords(tool)
            for kw in keywords:
                if kw not in self._keyword_map:
                    self._keyword_map[kw] = []
                self._keyword_map[kw].append(tool.name)

    def _extract_keywords(self, tool: BaseTool) -> List[str]:
        """Extract keywords from a tool's name and description."""
        keywords = [tool.name.lower()]
        description = tool.description \
            if isinstance(tool.description, str) else ""
        keywords.extend(description[:4000].lower().split())
        # Filter short words and common words
        common = {"the", "a", "an", "to", "for", "of", "in", "and", "with",
                  "is", "on", "from", "by", "at", "this", "that", "it",
                  "its", "can", "be", "are", "was", "were"}
        return [kw for kw in keywords if len(kw) > 2 and kw not in common]

    # ------------------------------------------------------------------
    # Registry proxy methods
    # ------------------------------------------------------------------

    def register_tool(self, tool: BaseTool) -> str:
        """Register a tool and rebuild the keyword map."""
        name = self.registry.register(tool)
        self._build_keyword_map()
        return name

    def available_tools(self) -> List[str]:
        """List all available tool names."""
        return self.registry.list_names()

    def tool_info(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a tool."""
        tool = self.registry.get(tool_label_or_none(tool_name) or "")
        if tool is None:
            return None
        return tool.info()
