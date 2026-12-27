"""Tool framework for Jarvis AI OS.

Provides a complete tool execution system with:

- **BaseTool** — Abstract base class for all tools with parameter
  schema validation (dataclass-based Pydantic-style) and
  standardized results.

Registration/lifecycle/execution authority is solely
``src.ai.tool_registry.ToolRegistry``.

- **Built-in Tools** — Calculator, WebResearch, KnowledgeSearch,
  CodeRunner, Memory, DateTime, and File tools.
"""
from __future__ import annotations

from .base import (
    BaseTool,
    ToolResult,
    ParameterSchema,
    ToolCategory,
    BaseToolStatus,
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
    "ToolResult",
    "ParameterSchema",
    "ToolCategory",
    "BaseToolStatus",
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
    # Legacy kernel-backed tools
    "build_tool_prompt",
    "get_personal_context",
    "make_tools",
    "parse_tool_call",
]
