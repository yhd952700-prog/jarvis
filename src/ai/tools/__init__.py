"""Tool framework for Jarvis AI OS.

Provides a complete tool execution system with:

- **BaseTool** — Abstract base class for all tools with parameter
  schema validation (dataclass-based Pydantic-style) and
  standardized results.

- **BaseToolRegistry** — Registry for registering and looking up tools
  by name and category.

- **ToolExecutor** — Tool execution manager with selection, parameter
  validation, timeout handling, batch execution, and statistics.

- **Built-in Tools** — Calculator, WebResearch, KnowledgeSearch,
  CodeRunner, Memory, DateTime, and File tools.
"""
from __future__ import annotations

from .base import (
    BaseTool,
    BaseToolRegistry,
    ToolResult,
    ParameterSchema,
    ToolCategory,
    ToolStatus,
    ResultStatus,
)
from .builtin import (
    CalculatorTool,
    WebResearchTool,
    KnowledgeIngestTool,
    KnowledgeSearchTool,
    CodeRunnerTool,
    MemoryTool,
    DateTimeTool,
    FileTool,
)
from .jcode_tool import JcodeCodingTool, JcodeUnavailable
from .executor import (
    ToolExecutor,
    ToolCandidate,
    ToolCallStats,
    ToolExecutorStats,
    BatchResult,
)

# Legacy kernel-backed tool surface (formerly ``src/ai/tools.py``; moved into
# this package as ``kernel_tools.py`` because a same-named package shadows a
# same-named module). ``jarvis.py`` imports these from the package root.
from .kernel_tools import (
    build_tool_prompt,
    get_personal_context,
    make_tools,
    parse_tool_call,
)

__all__ = [
    # Base
    "BaseTool",
    "BaseToolRegistry",
    "ToolResult",
    "ParameterSchema",
    "ToolCategory",
    "ToolStatus",
    "ResultStatus",
    # Built-in tools
    "CalculatorTool",
    "WebResearchTool",
    "KnowledgeIngestTool",
    "KnowledgeSearchTool",
    "CodeRunnerTool",
    "MemoryTool",
    "DateTimeTool",
    "FileTool",
    "JcodeCodingTool",
    "JcodeUnavailable",
    # Executor
    "ToolExecutor",
    "ToolCandidate",
    "ToolCallStats",
    "ToolExecutorStats",
    "BatchResult",
    # Legacy kernel-backed tools
    "build_tool_prompt",
    "get_personal_context",
    "make_tools",
    "parse_tool_call",
]
