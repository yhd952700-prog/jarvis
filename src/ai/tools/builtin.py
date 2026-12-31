"""Built-in tools for Jarvis.

Provides a set of ready-to-use tools that cover common operations:

- **CalculatorTool** — Evaluate math expressions safely.
- **WebResearchTool** — Real live web search (Hacker News / GitHub / arXiv).
  The old hardcoded ``SearchTool`` was removed 2026-11-12 (0.4.6, C group):
  it returned canned paragraphs from a built-in dictionary and must never
  appear in any callable list again. Use ``web_search`` for live search and
  ``knowledge_search`` for the local knowledge base.
- **CodeRunnerTool** — Execute Python code with sandbox restrictions.
- **MemoryTool** — Read/write to the memory system.
- **DateTimeTool** — Current time and date calculations.
- **FileTool** — File read/write/list with safety boundaries.
"""
from __future__ import annotations

import math
import os
import time
from datetime import datetime, timedelta
from typing import Any, Optional
from pathlib import Path

from src.common.atomic_write import atomic_write_text, read_bounded_text

from .base import (
    BaseTool,
    ParameterSchema,
    ToolCategory,
)


# ======================================================================
# Calculator Tool
# ======================================================================

class CalculatorTool(BaseTool):
    """Safe math expression evaluator.

    Evaluates mathematical expressions using a restricted set of
    functions and operators. Does NOT use eval() on arbitrary input.

    Supported operations:
      - Arithmetic: +, -, *, /, //, %, **
      - Math functions: sin, cos, tan, sqrt, log, exp, abs, floor, ceil, round
      - Constants: pi, e
      - Parentheses for grouping
    """

    name = "calculator"
    description = "Evaluate mathematical expressions safely"
    category = ToolCategory.COMPUTATION
    parameters = [
        ParameterSchema(
            name="expression",
            type=str,
            description="The math expression to evaluate (e.g., '2 + 3 * 4')",
            required=True,
            min_length=1,
            max_length=500,
        ),
    ]

    # Allowed constants/functions in the expression. Evaluation itself is
    # delegated to the sole safe-math authority (simpleeval via
    # src.common.safe_math); no hand-rolled AST evaluator lives here.
    _CONSTANTS = {"pi": math.pi, "e": math.e}
    _FUNCTIONS = {
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "asin": math.asin,
        "acos": math.acos,
        "atan": math.atan,
        "sqrt": math.sqrt,
        "log": math.log,
        "log10": math.log10,
        "log2": math.log2,
        "exp": math.exp,
        "abs": abs,
        "floor": math.floor,
        "ceil": math.ceil,
        "round": round,
        "min": min,
        "max": max,
        "pow": pow,
        "degrees": math.degrees,
        "radians": math.radians,
    }

    def _execute(self, expression: str) -> Any:
        """Evaluate a math expression via the simpleeval authority."""
        from src.common.safe_math import evaluate_math_expression

        result = evaluate_math_expression(
            expression, functions=self._FUNCTIONS, names=self._CONSTANTS
        )
        return {
            "expression": expression,
            "result": result,
            "type": type(result).__name__,
        }


def _research_judge(phase, params, errors):
    """Research-tool judgement sole authority is
    the TS core
    sidecar/src/research-tool-judgement.ts
    (dual-engine 196A, IPC research.tool,
    global_legacy envelope); this adapter only
    probes in the old order and extracts typed
    facts. Query/text/title/result content never
    cross IPC; error text is refilled locally.
    Core unavailable fails closed."""
    from src.dual_engine.research_tool_judgement import judge

    verdict = judge(
        "research_tool_judgement", {"phase": phase, **params})
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"research tool probe {source} failed "
            "without a captured error")
    return verdict


# ======================================================================
# Web Search Tool (real live research -- replaces the retired fake SearchTool)
# ======================================================================

class WebResearchTool(BaseTool):
    """Real live web search backed by :mod:`src.ai.web_research`.

    Queries the public, key-free providers (Hacker News / GitHub / arXiv)
    and returns real sources with real URLs and publication timestamps.
    Every result carries its source site and ``published_at``; nothing is
    invented. When live research is disabled (``JARVIS_WEB_RESEARCH`` /
    settings toggle, default off) or every provider fails, the tool raises
    an honest error instead of returning canned text.
    """

    name = "web_search"
    description = (
        "Search the live web for time-sensitive information; returns real "
        "sources with URLs and publication dates (Hacker News, GitHub, arXiv)"
    )
    category = ToolCategory.INFORMATION
    parameters = [
        ParameterSchema(
            name="query",
            type=str,
            description="The search query",
            required=True,
            min_length=1,
            max_length=500,
        ),
        ParameterSchema(
            name="max_results",
            type=int,
            description="Maximum number of results to return",
            required=False,
            default=6,
            min_value=1,
            max_value=12,
        ),
    ]

    def _execute(self, query: str, max_results: int = 6) -> Any:
        from src.ai import web_research

        errors: dict = {}
        gate: dict = {"enabled": False}
        try:
            gate["enabled"] = bool(web_research.enabled())
        except BaseException as exc:  # noqa: BLE001
            errors["enabled_probe"] = exc
            gate["error_source"] = "enabled_probe"
        if _research_judge(
                "web_enabled", gate, errors)["action"] == "disabled":
            raise ValueError(
                "联网检索未开启：请在设置里打开联网检索（只发送提炼后的关键词，"
                "不发送对话内容），或设置 JARVIS_WEB_RESEARCH=1。"
            )
        report = web_research.search(query, limit=max_results)
        outcome: dict = {"ok": False, "error_truthy": False}
        error_raw = None
        try:
            outcome["ok"] = bool(report.ok)
        except BaseException as exc:  # noqa: BLE001
            errors["ok_probe"] = exc
            outcome["error_source"] = "ok_probe"
        else:
            if not outcome["ok"]:
                try:
                    error_raw = report.error
                    outcome["error_truthy"] = bool(error_raw)
                except BaseException as exc:  # noqa: BLE001
                    errors["error_probe"] = exc
                    outcome["error_source"] = "error_probe"
        verdict = _research_judge("web_report", outcome, errors)
        if verdict["action"] == "failed":
            msg = (
                error_raw
                if verdict["msg_form"] == "error"
                else "各检索源均无结果"
            )
            raise ValueError(
                f"联网检索失败，未返回任何来源：{msg}"
            )
        return {
            "query": report.query,
            "search_phrase": report.search_phrase,
            "fetched_at": report.fetched_at,
            "providers": report.providers,
            "total_results": len(report.sources),
            "results": [
                {
                    "title": item.title,
                    "url": item.url,
                    "site": item.site,
                    "published_at": item.published_at,
                    "snippet": item.snippet,
                }
                for item in report.sources
            ],
        }


# ======================================================================
# Knowledge Search Tool
# ======================================================================

class KnowledgeSearchTool(BaseTool):
    """Search the *real* knowledge base (vector retrieval), not a fake corpus.

    Delegates to :func:`src.knowledge.tool.knowledge_search`, which embeds the
    query and searches the persisted SQLite vector index. When no embedding
    provider is configured the tool fails explicitly ("知识库未启用") instead of
    returning hardcoded results.
    """

    name = "knowledge_search"
    description = (
        "Search the local knowledge base with vector retrieval and return the "
        "most relevant document chunks."
    )
    category = ToolCategory.INFORMATION
    parameters = [
        ParameterSchema(
            name="query",
            type=str,
            description="The natural-language query",
            required=True,
            min_length=1,
            max_length=500,
        ),
        ParameterSchema(
            name="top_k",
            type=int,
            description="Maximum number of chunks to return",
            required=False,
            default=4,
            min_value=1,
            max_value=20,
        ),
        ParameterSchema(
            name="threshold",
            type=float,
            description="Optional minimum cosine similarity",
            required=False,
            default=None,
        ),
    ]

    def _execute(self, query: str, top_k: int = 4, threshold: Optional[float] = None) -> Any:
        from src.knowledge.tool import KnowledgeSearchUnavailable, knowledge_search

        payload = knowledge_search(query, top_k=top_k, threshold=threshold)
        errors: dict = {}
        gate: dict = {"available": False, "reason_truthy": False}
        reason_raw = None
        try:
            gate["available"] = bool(payload["available"])
        except BaseException as exc:  # noqa: BLE001
            errors["available_probe"] = exc
            gate["error_source"] = "available_probe"
        else:
            if not gate["available"]:
                try:
                    reason_raw = payload["reason"]
                    gate["reason_truthy"] = bool(reason_raw)
                except BaseException as exc:  # noqa: BLE001
                    errors["reason_probe"] = exc
                    gate["error_source"] = "reason_probe"
        verdict = _research_judge(
            "knowledge_search_gate", gate, errors)
        if verdict["action"] == "unavailable":
            raise KnowledgeSearchUnavailable(
                f"{reason_raw if verdict['msg_form'] == 'reason' else '知识库不可用'}"
            )
        return {
            "query": payload["query"],
            "total_results": len(payload["results"]),
            "results": payload["results"],
            "knowledge_vectors": payload["count"],
        }


class KnowledgeIngestTool(BaseTool):
    """Store text into the *real* knowledge base (chunk + embed + index).

    Delegates to :func:`src.knowledge.tool.knowledge_ingest_text`, which
    goes through :class:`KnowledgeDocumentService`. When no embedding
    provider is configured the tool fails explicitly (\"知识库未启用\")
    instead of pretending the text was saved.
    """

    name = "knowledge_ingest"
    description = (
        "Store a piece of text into the local knowledge base so it can be "
        "found later with knowledge_search. Use when the user says things "
        "like '把这段存进知识库'."
    )
    category = ToolCategory.INFORMATION
    parameters = [
        ParameterSchema(
            name="text",
            type=str,
            description="The text to store",
            required=True,
            min_length=1,
            max_length=200000,
        ),
        ParameterSchema(
            name="title",
            type=str,
            description="Optional document title / name for the stored text",
            required=False,
            default=None,
        ),
    ]

    def _execute(self, text: str, title: Optional[str] = None) -> Any:
        from src.knowledge.tool import (
            KnowledgeSearchUnavailable,
            knowledge_ingest_text,
        )

        payload = knowledge_ingest_text(text, title=title)
        errors: dict = {}
        gate: dict = {"available": False, "reason_truthy": False}
        reason_raw = None
        try:
            gate["available"] = bool(payload["available"])
        except BaseException as exc:  # noqa: BLE001
            errors["available_probe"] = exc
            gate["error_source"] = "available_probe"
        else:
            if not gate["available"]:
                try:
                    reason_raw = payload["reason"]
                    gate["reason_truthy"] = bool(reason_raw)
                except BaseException as exc:  # noqa: BLE001
                    errors["reason_probe"] = exc
                    gate["error_source"] = "reason_probe"
        verdict = _research_judge(
            "knowledge_ingest_gate", gate, errors)
        if verdict["action"] == "unavailable":
            raise KnowledgeSearchUnavailable(
                f"{reason_raw if verdict['msg_form'] == 'reason' else '知识库不可用'}"
            )
        return {
            "document_id": payload["document_id"],
            "chunks": payload["chunks"],
            "knowledge_vectors": payload["vectors"],
            "deduplicated": payload["deduplicated"],
        }


# ======================================================================
# Code Runner Tool
# ======================================================================

class CodeRunnerTool(BaseTool):
    """Execute Python code with sandbox restrictions.

    Runs Python code in a restricted environment with:
    - Limited builtins (no file I/O, no imports of dangerous modules)
    - Timeout protection
    - Memory limits (via recursion depth)
    - Output capture
    """

    name = "code_runner"
    description = "Execute Python code in a sandboxed environment"
    category = ToolCategory.COMPUTATION
    parameters = [
        ParameterSchema(
            name="code",
            type=str,
            description="The Python code to execute",
            required=True,
            min_length=1,
            max_length=10000,
        ),
        ParameterSchema(
            name="timeout",
            type=float,
            description="Execution timeout in seconds",
            required=False,
            default=5.0,
            min_value=0.1,
            max_value=30.0,
        ),
        ParameterSchema(
            name="space_id",
            type=str,
            description="Caller's real Space id (required by the sandbox gate)",
            required=False,
        ),
    ]

    @staticmethod
    def _judge(phase, params, errors):
        """Code-runner judgement sole authority is
        the TS core
        sidecar/src/code-runner-judgement.ts
        (dual-engine 195A, IPC code.runner,
        global_legacy envelope); this adapter only
        probes in the old order and extracts typed
        facts. Code/Space id/output never cross
        IPC; error text is refilled locally. Core
        unavailable fails closed."""
        from src.dual_engine.code_runner_judgement import judge

        verdict = judge(
            "code_runner_judgement", {"phase": phase, **params})
        if verdict.get("action") == "raise":
            source = str(verdict.get("source"))
            if source in errors:
                raise errors[source]
            raise TypeError(
                f"code runner probe {source} failed "
                "without a captured error")
        return verdict

    @classmethod
    def _clamp_timeout(cls, phase, timeout, errors):
        """Probe int(timeout) in the old order; the
        max(1, v) clamp verdict is the TS core's
        for an exact int, and stays a local probe
        for a non-exact int() result (registered
        narrowing)."""
        params: dict = {}
        try:
            value = int(timeout)
        except BaseException as exc:  # noqa: BLE001
            errors["int_probe"] = exc
            params["error_source"] = "int_probe"
            cls._judge(phase, params, errors)
            raise AssertionError("unreachable") from exc
        if type(value) is int:
            params["value"] = {"kind": "int", "value": str(value)}
            verdict = cls._judge(phase, params, errors)
            return int(verdict["value"])
        try:
            clamped = max(1, value)
        except BaseException as exc:  # noqa: BLE001
            errors["max_probe"] = exc
            cls._judge(
                phase, {"error_source": "max_probe"}, errors)
            raise AssertionError("unreachable") from exc
        cls._judge(phase, {"local": True}, errors)
        return clamped

    def _execute(self, code: str, timeout: float = 5.0,
                 space_id: str = "") -> Any:
        """Execute Python code via the RestrictedPython backend.

        The backend provides capability isolation (no import / open / eval /
        compile) and CPU timeout via a subprocess. It does NOT provide memory
        or filesystem isolation — this is a capability sandbox, not a
        container. For true resource isolation use the gVisor/Docker backends.
        """
        import ast
        import sys
        import uuid

        from src.plugins.sandbox.backends.base import ExecutionStatus
        from src.plugins.sandbox.backends.restricted_python_backend import (
            RestrictedPythonBackend,
        )

        errors: dict = {}
        backend = RestrictedPythonBackend(
            default_timeout=self._clamp_timeout(
                "timeout_first", timeout, errors))
        availability: dict = {"available": False}
        reason = None
        try:
            availability["available"] = bool(backend.is_available())
            if not availability["available"]:
                reason = backend._unavailable_reason
                availability["reason_truthy"] = bool(reason)
        except BaseException as exc:  # noqa: BLE001
            errors["availability_probe"] = exc
            availability["error_source"] = "availability_probe"
        availability_action = self._judge(
            "availability", availability, errors)["action"]
        if availability_action == "unavailable_reason":
            raise ValueError(
                "Code runner backend unavailable: " + reason
            )
        if availability_action == "unavailable_default":
            raise ValueError(
                "Code runner backend unavailable: "
                + "RestrictedPython not installed"
            )

        from ..runtime_scope import resolve_space_id

        execution_id = f"coderunner-{uuid.uuid4().hex[:12]}"
        command = [sys.executable, "-c", code]
        clamped = self._clamp_timeout(
            "timeout_second", timeout, errors)
        exec_result = backend.execute(
            execution_id=execution_id,
            command=command,
            timeout=clamped,
            # Bound runtime scope wins over the model-visible
            # space_id argument; neither = REJECTED by the gate.
            space_id=resolve_space_id(space_id),
        )

        # 后端区分了「主动拒绝」(REJECTED) 与「执行失败」(FAILED)。
        # 对工具调用方统一抛 ValueError；拒绝类错误前缀 "disallowed"
        # 以便上层识别为安全拦截。判定在 TS 核心，探针按旧顺序。
        outcome: dict = {"success": False}
        error_raw = None
        status_value_raw = None
        try:
            outcome["success"] = bool(exec_result.success)
            if not outcome["success"]:
                error_raw = exec_result.error
                outcome["error_truthy"] = bool(error_raw)
                if not outcome["error_truthy"]:
                    status_value_raw = exec_result.status.value
                outcome["rejected"] = bool(
                    exec_result.status == ExecutionStatus.REJECTED)
        except BaseException as exc:  # noqa: BLE001
            errors["outcome_probe"] = exc
            outcome["error_source"] = "outcome_probe"
        outcome_verdict = self._judge("outcome", outcome, errors)
        if outcome_verdict["action"] in ("rejected", "failed"):
            msg = (
                error_raw
                if outcome_verdict["msg_form"] == "error"
                else status_value_raw
            )
            if outcome_verdict["action"] == "rejected":
                raise ValueError(
                    f"disallowed pattern rejected by sandbox: {msg}")
            raise ValueError(f"Execution error: {msg}")

        # 后端把 result 变量的值以 repr 形式经 stdout 传回。
        # 尝试还原成 Python 字面量（int/float/str/list/dict/...），
        # 还原失败时退回字符串 repr，保证信息不丢。形态判定在
        # TS 核心，literal 解析探针留在本地（登记收窄）。
        raw_result = exec_result.output
        result_params: dict = {"raw_truthy": False}
        parsed = None
        try:
            result_params["raw_truthy"] = bool(raw_result)
            if result_params["raw_truthy"]:
                try:
                    parsed = ast.literal_eval(raw_result)
                    result_params["parse_outcome"] = "parsed"
                except (ValueError, SyntaxError):
                    result_params["parse_outcome"] = "fallback"
        except BaseException as exc:  # noqa: BLE001
            errors["result_probe"] = exc
            result_params["error_source"] = "result_probe"
        result_action = self._judge(
            "result_form", result_params, errors)["action"]
        result_value: Any = (
            parsed if result_action == "parsed" else raw_result)

        return {
            "output": exec_result.stdout,
            "result": result_value,
            "success": True,
        }


# ======================================================================
# Memory Tool
# ======================================================================

class MemoryTool(BaseTool):
    """Read/write to the memory system.

    Provides tool-based access to the WorkingMemory from src.ai.memory.
    Supports storing, retrieving, and searching memory items.
    """

    name = "memory"
    description = "Read from and write to the AI memory system"
    category = ToolCategory.MEMORY
    parameters = [
        ParameterSchema(
            name="operation",
            type=str,
            description="Memory operation: 'add', 'get', 'search', 'list', 'remove', 'clear'",
            required=True,
            choices=["add", "get", "search", "list", "remove", "clear"],
        ),
        ParameterSchema(
            name="content",
            type=str,
            description="Content to store (for 'add' operation)",
            required=False,
            default="",
        ),
        ParameterSchema(
            name="item_id",
            type=str,
            description="ID of the memory item (for 'get' and 'remove')",
            required=False,
            default="",
        ),
        ParameterSchema(
            name="query",
            type=str,
            description="Search query (for 'search' operation)",
            required=False,
            default="",
        ),
        ParameterSchema(
            name="item_type",
            type=str,
            description="Type of memory item (for 'add' and 'list')",
            required=False,
            default="general",
        ),
        ParameterSchema(
            name="limit",
            type=int,
            description="Maximum items to return",
            required=False,
            default=10,
            min_value=1,
            max_value=100,
        ),
    ]

    def __init__(self, working_memory: Any = None) -> None:
        """Initialize MemoryTool.

        Args:
            working_memory: Optional WorkingMemory instance.
                If not provided, creates a new one from src.ai.memory.
        """
        super().__init__()

        if working_memory is not None:
            self._memory = working_memory
        else:
            # Import from the existing memory module
            from src.ai.memory import WorkingMemory
            self._memory = WorkingMemory(capacity=50)

    @staticmethod
    def _judge(phase, params, errors):
        """Memory-tool judgement sole authority is the
        TS core sidecar/src/memory-tool-judgement.ts
        (dual-engine 193A, IPC memory.tool,
        global_legacy envelope); this adapter only
        probes in the old order and extracts typed
        facts. Operation/content/item/query text never
        cross IPC; error text is refilled locally.
        Core unavailable fails closed."""
        from src.dual_engine.memory_tool_judgement import judge

        verdict = judge(
            "memory_tool_judgement", {"phase": phase, **params})
        if verdict.get("action") == "raise":
            source = str(verdict.get("source"))
            if source in errors:
                raise errors[source]
            raise TypeError(
                f"memory tool probe {source} failed "
                "without a captured error")
        return verdict

    def _execute(
        self,
        operation: str,
        content: str = "",
        item_id: str = "",
        query: str = "",
        item_type: str = "general",
        limit: int = 10,
    ) -> Any:
        """Execute memory operation."""
        errors: dict = {}
        eq: list = []
        params: dict = {"eq": eq}
        for index, candidate in enumerate(
                ("add", "get", "search", "list", "remove",
                 "clear")):
            try:
                matched = bool(operation == candidate)
            except BaseException as exc:  # noqa: BLE001
                errors[f"eq_{index}"] = exc
                params["error_source"] = f"eq_{index}"
                break
            eq.append(matched)
            if matched:
                break
        action = self._judge("dispatch", params, errors)["action"]

        if action == "unknown":
            raise ValueError(f"Unknown operation: {operation}")

        gate: dict = {"operation": action, "present": False}
        required = {"add": content, "get": item_id,
                    "search": query, "remove": item_id}
        if action in required:
            try:
                gate["present"] = bool(required[action])
            except BaseException as exc:  # noqa: BLE001
                errors["present_probe"] = exc
                gate["error_source"] = "present_probe"
        gate_action = self._judge("gate", gate, errors)["action"]

        if gate_action == "content_required":
            raise ValueError(
                "'content' is required for 'add' operation")
        if gate_action == "item_id_required":
            raise ValueError(
                f"'item_id' is required for '{action}' operation")
        if gate_action == "query_required":
            raise ValueError(
                "'query' is required for 'search' operation")

        if action == "add":
            item = self._memory.add(
                content=content,
                item_type=item_type,
            )
            item_dict = {
                "id": item.id,
                "content": item.content,
                "type": item.item_type,
            }
            priority_params: dict = {}
            try:
                priority_params["has_value"] = hasattr(
                    item.priority, "value")
            except BaseException as exc:  # noqa: BLE001
                errors["priority_probe"] = exc
                priority_params["error_source"] = "priority_probe"
            priority_action = self._judge(
                "priority", priority_params, errors)["action"]
            item_dict["priority"] = (
                item.priority.value
                if priority_action == "value"
                else str(item.priority)
            )
            return {
                "operation": "add",
                "item": item_dict,
                "success": True,
            }

        if action == "get":
            item = self._memory.get(item_id)
            found_action = self._judge(
                "found", {"item_present": item is not None},
                errors)["action"]
            if found_action == "not_found":
                return {"operation": "get", "item": None,
                        "found": False}
            return {
                "operation": "get",
                "item": {
                    "id": item.id,
                    "content": item.content,
                    "type": item.item_type,
                    "access_count": item.access_count,
                },
                "found": True,
            }

        if action == "search":
            results = self._memory.search(query)
            items = [
                {"id": r.id, "content": r.content, "type": r.item_type}
                for r in results[:limit]
            ]
            return {
                "operation": "search",
                "query": query,
                "results": items,
                "count": len(items),
            }

        if action == "list":
            items_list = self._memory.active_items(limit=limit)
            items = [
                {"id": r.id, "content": r.content, "type": r.item_type,
                 "activation": round(r.activation, 3)}
                for r in items_list
            ]
            return {
                "operation": "list",
                "items": items,
                "count": len(items),
                "total_capacity": __import__("src.common.capacity_value", fromlist=["capacity_or_none"]).capacity_or_none(getattr(self._memory, "capacity", None)) or 0,
            }

        if action == "remove":
            removed = self._memory.remove(item_id)
            return {"operation": "remove", "item_id": item_id,
                    "removed": removed}

        self._memory.clear()
        return {"operation": "clear", "success": True}


# ======================================================================
# Date Time Tool
# ======================================================================

class DateTimeTool(BaseTool):
    """Current time and date calculation tool.

    Provides operations for getting the current time, formatting dates,
    and performing date arithmetic.
    """

    name = "datetime"
    description = "Get current time and perform date calculations"
    category = ToolCategory.UTILITY
    parameters = [
        ParameterSchema(
            name="operation",
            type=str,
            description="Operation: 'now', 'format', 'add_days', 'diff', 'parse'",
            required=True,
            choices=["now", "format", "add_days", "diff", "parse"],
        ),
        ParameterSchema(
            name="format_str",
            type=str,
            description="Date format string (for 'now' and 'format')",
            required=False,
            default="%Y-%m-%d %H:%M:%S",
        ),
        ParameterSchema(
            name="date_str",
            type=str,
            description="Date string (for 'format', 'add_days', 'diff', 'parse')",
            required=False,
            default="",
        ),
        ParameterSchema(
            name="days",
            type=int,
            description="Number of days to add (for 'add_days', can be negative)",
            required=False,
            default=0,
        ),
        ParameterSchema(
            name="date_str2",
            type=str,
            description="Second date string (for 'diff' operation)",
            required=False,
            default="",
        ),
    ]

    @staticmethod
    def _judge(phase, params, errors):
        """Datetime-tool judgement sole authority is the
        TS core sidecar/src/datetime-tool-judgement.ts
        (dual-engine 191A, IPC datetime.tool,
        global_legacy envelope); this adapter only
        probes in the old order and extracts typed
        facts. Operation/date text never cross IPC;
        error/direction text is refilled locally.
        Core unavailable fails closed."""
        from src.dual_engine.datetime_tool_judgement import judge

        verdict = judge(
            "datetime_tool_judgement", {"phase": phase, **params})
        if verdict.get("action") == "raise":
            source = str(verdict.get("source"))
            if source in errors:
                raise errors[source]
            raise TypeError(
                f"datetime tool probe {source} failed "
                "without a captured error")
        return verdict

    def _execute(
        self,
        operation: str,
        format_str: str = "%Y-%m-%d %H:%M:%S",
        date_str: str = "",
        days: int = 0,
        date_str2: str = "",
    ) -> Any:
        """Execute datetime operation."""
        now = datetime.now()
        errors: dict = {}
        eq: list = []
        params: dict = {"eq": eq}
        for index, candidate in enumerate(
                ("now", "format", "add_days", "diff", "parse")):
            try:
                matched = bool(operation == candidate)
            except BaseException as exc:  # noqa: BLE001
                errors[f"eq_{index}"] = exc
                params["error_source"] = f"eq_{index}"
                break
            eq.append(matched)
            if matched:
                break
        action = self._judge("dispatch", params, errors)["action"]

        if action == "unknown":
            raise ValueError(f"Unknown operation: {operation}")

        if action == "now":
            return {
                "operation": "now",
                "datetime": now.strftime(format_str),
                "timestamp": time.time(),
                "date": now.strftime("%Y-%m-%d"),
                "time": now.strftime("%H:%M:%S"),
                "weekday": now.strftime("%A"),
                "timezone": time.tzname[0],
            }

        gate: dict = {"operation": action}
        try:
            date_present = bool(date_str)
        except BaseException as exc:  # noqa: BLE001
            errors["date_probe"] = exc
            gate["error_source"] = "date_probe"
        else:
            gate["date_present"] = date_present
            if action == "diff" and date_present:
                try:
                    gate["date2_present"] = bool(date_str2)
                except BaseException as exc:  # noqa: BLE001
                    errors["date2_probe"] = exc
                    gate["error_source"] = "date2_probe"
        gate_action = self._judge("gate", gate, errors)["action"]

        if gate_action == "diff_required":
            raise ValueError(
                "Both 'date_str' and 'date_str2' are "
                "required for 'diff'")
        if gate_action == "parse_required":
            raise ValueError("'date_str' is required for 'parse'")

        if action == "format":
            dt = now if gate_action == "use_now" else \
                self._parse_date(date_str)
            return {
                "operation": "format",
                "input": date_str or "now",
                "formatted": dt.strftime(format_str),
            }

        if action == "add_days":
            from src.common.duration_value import judged_days
            judged = judged_days(days)
            if judged is None:
                raise ValueError(
                    "days must be a whole number of days")
            dt = now if gate_action == "use_now" else \
                self._parse_date(date_str)
            try:
                result = dt + timedelta(days=judged)
            except OverflowError:
                raise ValueError(
                    "result date out of range") from None
            return {
                "operation": "add_days",
                "original": dt.strftime("%Y-%m-%d"),
                "days_added": judged,
                "result": result.strftime("%Y-%m-%d"),
            }

        if action == "diff":
            d1 = self._parse_date(date_str)
            d2 = self._parse_date(date_str2)
            diff = d2 - d1
            direction = self._judge(
                "direction", {"diff_days": diff.days}, errors)["action"]
            return {
                "operation": "diff",
                "date1": d1.strftime("%Y-%m-%d"),
                "date2": d2.strftime("%Y-%m-%d"),
                "days_diff": diff.days,
                "seconds_diff": diff.total_seconds(),
                "direction": {
                    "after": "date2 is after date1",
                    "before": "date2 is before date1",
                    "same": "dates are the same",
                }[direction],
            }

        dt = self._parse_date(date_str)
        return {
            "operation": "parse",
            "input": date_str,
            "parsed": dt.isoformat(),
            "year": dt.year,
            "month": dt.month,
            "day": dt.day,
            "weekday": dt.strftime("%A"),
            "day_of_year": dt.timetuple().tm_yday,
        }

    @staticmethod
    def _parse_date(date_str: str) -> datetime:
        """Parse a date string (dateutil sole authority, see
        src/common/date_parse.py; legacy slash day-first contract kept)."""
        from src.common.date_parse import parse_date_string

        return parse_date_string(date_str)


# ======================================================================
# File Tool
# ======================================================================

class FileTool(BaseTool):
    """File read/write/list tool with safety boundaries.

    Restricts file operations to a specific base directory for safety.
    Supports reading, writing, listing, and checking files.
    """

    name = "file"
    description = "Read, write, and list files within a safe directory"
    category = ToolCategory.FILE
    parameters = [
        ParameterSchema(
            name="operation",
            type=str,
            description="File operation: 'read', 'write', 'list', 'exists', 'append', 'delete'",
            required=True,
            choices=["read", "write", "list", "exists", "append", "delete"],
        ),
        ParameterSchema(
            name="path",
            type=str,
            description="File or directory path (relative to base directory)",
            required=True,
            min_length=1,
            max_length=500,
        ),
        ParameterSchema(
            name="content",
            type=str,
            description="Content to write (for 'write' and 'append')",
            required=False,
            default="",
        ),
        ParameterSchema(
            name="max_size",
            type=int,
            description="Maximum file size to read in bytes",
            required=False,
            default=100000,
            min_value=1,
            max_value=10000000,
        ),
    ]

    def __init__(self, base_dir: Optional[str] = None) -> None:
        """Initialize FileTool with a safe base directory.

        Args:
            base_dir: The root directory for file operations.
                Defaults to a temp directory.
        """
        super().__init__()
        if base_dir:
            self._base_dir = Path(base_dir).resolve()
        else:
            import tempfile
            self._base_dir = Path(
                tempfile.mkdtemp(prefix=f"jarvis_filetool_{os.getpid()}_")
            ).resolve()

        # Ensure base directory exists
        self._base_dir.mkdir(parents=True, exist_ok=True)

    @property
    def base_dir(self) -> str:
        """Get the base directory path."""
        return str(self._base_dir)

    @staticmethod
    def _judge(phase, params, errors):
        """File-tool judgement sole authority is the
        TS core sidecar/src/file-tool-judgement.ts
        (dual-engine 194A, IPC file.tool,
        global_legacy envelope); this adapter only
        probes in the old order and extracts typed
        facts. Path/file content never cross IPC;
        error text is refilled locally. Core
        unavailable fails closed."""
        from src.dual_engine.file_tool_judgement import judge

        verdict = judge(
            "file_tool_judgement", {"phase": phase, **params})
        if verdict.get("action") == "raise":
            source = str(verdict.get("source"))
            if source in errors:
                raise errors[source]
            raise TypeError(
                f"file tool probe {source} failed "
                "without a captured error")
        return verdict

    @staticmethod
    def _numeric_fact(value):
        """Exact int/bool/float as a typed fact for the
        TS comparison; anything else returns None and
        the comparison probe stays local (registered
        narrowing for non-standard operands)."""
        if type(value) is bool:
            return {"kind": "int", "value": "1" if value else "0"}
        if type(value) is int:
            return {"kind": "int", "value": str(value)}
        if type(value) is float:
            import struct

            return {"kind": "float",
                    "bits": struct.pack(">d", value).hex()}
        return None

    def _execute(
        self,
        operation: str,
        path: str,
        content: str = "",
        max_size: int = 100000,
    ) -> Any:
        """Execute file operation."""
        # Validate and resolve the path (escape gate
        # runs before dispatch, as before).
        resolved = self._safe_resolve(path)
        errors: dict = {}
        eq: list = []
        params: dict = {"eq": eq}
        for index, candidate in enumerate(
                ("read", "write", "append", "list",
                 "exists", "delete")):
            try:
                matched = bool(operation == candidate)
            except BaseException as exc:  # noqa: BLE001
                errors[f"eq_{index}"] = exc
                params["error_source"] = f"eq_{index}"
                break
            eq.append(matched)
            if matched:
                break
        action = self._judge("dispatch", params, errors)["action"]

        if action == "unknown":
            raise ValueError(f"Unknown operation: {operation}")

        if action == "read":
            gate: dict = {"is_file": False}
            try:
                gate["is_file"] = bool(resolved.is_file())
            except BaseException as exc:  # noqa: BLE001
                errors["is_file_probe"] = exc
                gate["error_source"] = "is_file_probe"
            size = None
            if gate["is_file"]:
                size = resolved.stat().st_size
                size_fact = self._numeric_fact(size)
                max_fact = self._numeric_fact(max_size)
                if size_fact is not None and max_fact is not None:
                    gate["size"] = size_fact
                    gate["max_size"] = max_fact
                else:
                    try:
                        gate["over_local"] = bool(size > max_size)
                    except BaseException as exc:  # noqa: BLE001
                        errors["compare"] = exc
                        gate["error_source"] = "compare"
            gate_action = self._judge(
                "read_gate", gate, errors)["action"]
            if gate_action == "not_found":
                raise FileNotFoundError(f"File not found: {path}")
            if gate_action == "too_big":
                raise ValueError(
                    f"File size ({size} bytes) exceeds "
                    f"max_size ({max_size} bytes)"
                )
            file_content = read_bounded_text(
                resolved,
                max_size if type(max_size) is int and max_size >= 0 else 100000)
            return {
                "operation": "read",
                "path": path,
                "content": file_content,
                "size": size,
            }

        if action in ("write", "append"):
            # 两个 Bot 同时改一个文件要排队（A2a 第 7 项）：后到的等前一个
            # 写完再写，不互相覆盖；等不到（默认 60 秒）就报人话、这次不写。
            from src.gateway.a2a import FILE_WRITE_QUEUE

            if action == "write":
                def _do_write() -> None:
                    resolved.parent.mkdir(
                        parents=True, exist_ok=True)
                    atomic_write_text(resolved, content)

                outcome = FILE_WRITE_QUEUE.write_queued(
                    str(resolved), _do_write)
            else:
                def _do_append() -> int:
                    resolved.parent.mkdir(
                        parents=True, exist_ok=True)
                    with open(resolved, "a", encoding="utf-8") as f:
                        return f.write(content)

                outcome = FILE_WRITE_QUEUE.write_queued(
                    str(resolved), _do_append)
            outcome_params: dict = {"ok": False}
            try:
                outcome_params["ok"] = bool(outcome["ok"])
            except BaseException as exc:  # noqa: BLE001
                errors["outcome_ok"] = exc
                outcome_params["error_source"] = "outcome_ok"
            outcome_action = self._judge(
                "write_outcome", outcome_params, errors)["action"]
            if outcome_action == "timeout":
                raise TimeoutError(outcome["message"])
            if action == "write":
                return {
                    "operation": "write",
                    "path": path,
                    "size": len(content),
                    "success": True,
                }
            return {
                "operation": "append",
                "path": path,
                "bytes_appended": len(content),
                "success": True,
            }

        if action == "list":
            gate = {"exists": False, "is_dir": False}
            try:
                gate["exists"] = bool(resolved.exists())
                if gate["exists"]:
                    gate["is_dir"] = bool(resolved.is_dir())
            except BaseException as exc:  # noqa: BLE001
                source = ("is_dir_probe" if gate["exists"]
                          else "exists_probe")
                errors[source] = exc
                gate["error_source"] = source
            gate_action = self._judge(
                "list_gate", gate, errors)["action"]
            if gate_action == "not_found":
                raise FileNotFoundError(
                    f"Directory not found: {path}")
            if gate_action == "not_dir":
                raise ValueError(f"Path is not a directory: {path}")
            probed = []
            facts = []
            entry_params: dict = {"entries": facts}
            for entry in sorted(resolved.iterdir()):
                try:
                    name = entry.name
                    is_dir = bool(entry.is_dir())
                    is_file = bool(entry.is_file())
                    entry_size = (
                        entry.stat().st_size if is_file else None)
                except BaseException as exc:  # noqa: BLE001
                    errors["entry_probe"] = exc
                    entry_params["error_source"] = "entry_probe"
                    break
                probed.append((name, entry_size))
                facts.append(
                    {"is_dir": is_dir, "is_file": is_file})
            forms = self._judge(
                "list_entries", entry_params, errors)["forms"]
            entries = [
                {
                    "name": name,
                    "type": form["type"],
                    "size": entry_size if form["has_size"] else None,
                }
                for (name, entry_size), form in zip(probed, forms)
            ]
            return {
                "operation": "list",
                "path": path,
                "entries": entries,
                "count": len(entries),
            }

        if action == "exists":
            gate = {"file_probe": False, "dir_probe": False}
            raw_exists = raw_is_file = raw_is_dir = False
            try:
                raw_exists = resolved.exists()
                gate["file_probe"] = bool(resolved.exists())
                if gate["file_probe"]:
                    raw_is_file = resolved.is_file()
                gate["dir_probe"] = bool(resolved.exists())
                if gate["dir_probe"]:
                    raw_is_dir = resolved.is_dir()
            except BaseException as exc:  # noqa: BLE001
                errors["exists_probe"] = exc
                gate["error_source"] = "exists_probe"
            verdict = self._judge("exists_gate", gate, errors)
            return {
                "operation": "exists",
                "path": path,
                "exists": raw_exists,
                "is_file": raw_is_file if verdict["file_form"] else False,
                "is_dir": raw_is_dir if verdict["dir_form"] else False,
            }

        # delete
        gate = {
            "exists": False,
            "is_file": False,
            "is_dir": False,
            "empty": False,
        }
        try:
            gate["exists"] = bool(resolved.exists())
            if gate["exists"]:
                gate["is_file"] = bool(resolved.is_file())
                if not gate["is_file"]:
                    gate["is_dir"] = bool(resolved.is_dir())
                    if gate["is_dir"]:
                        gate["empty"] = not any(resolved.iterdir())
        except BaseException as exc:  # noqa: BLE001
            errors["delete_probe"] = exc
            gate["error_source"] = "delete_probe"
        gate_action = self._judge(
            "delete_gate", gate, errors)["action"]
        if gate_action == "missing":
            return {"operation": "delete", "path": path,
                    "deleted": False}
        if gate_action == "unlink":
            resolved.unlink()
        elif gate_action == "rmdir":
            # Only delete empty directories for safety
            resolved.rmdir()
        elif gate_action == "non_empty":
            raise ValueError("Cannot delete non-empty directory")
        return {"operation": "delete", "path": path, "deleted": True}

    def _safe_resolve(self, path: str) -> Path:
        """Resolve a path and verify it's within the base directory.

        Raises ValueError if the path escapes the base directory.
        """
        # Normalize and resolve the path
        target = (self._base_dir / path).resolve()

        # Verify the path is within the base directory;
        # the escape verdict is the TS core's.
        errors: dict = {}
        params: dict = {"is_value_error": False}
        try:
            target.relative_to(self._base_dir)
        except BaseException as exc:  # noqa: BLE001
            errors["relative_to"] = exc
            params["error_source"] = "relative_to"
            params["is_value_error"] = isinstance(exc, ValueError)
        gate_action = self._judge(
            "resolve_gate", params, errors)["action"]
        if gate_action == "escape":
            raise ValueError(
                f"Path '{path}' escapes the allowed base directory"
            )

        return target
