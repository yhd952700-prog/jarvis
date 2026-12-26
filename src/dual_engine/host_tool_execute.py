"""Python host ``tool.execute`` handler (OpenClaw slice B).

Sidecar adapter (agent-core-callbacks.ts hostTool) only forwards;
execution authority is ToolRegistry.execute (permission/schema/
timeout/audit). Switch JARVIS_OPENCLAW_TOOL_EXECUTE default OFF:
refuses fail-closed. Budget/approval/cross-Space/replay gates run
in HostCallbackDispatcher before this handler; space/employee come
from the dispatcher binding, never sidecar payload claims.
agent.step stays 503 until ruling acceptance is green.
"""
from __future__ import annotations

import json
import os
from typing import Any, Callable, Optional

from .host_callback import Handler
from .runtime import RuntimeContractError

_MAX_TEXT_CHARS = 200_000
_MAX_ARGS_CHARS = 200_000
RegistryFactory = Callable[[str], Any]


def _refuse(reason: str, message: str) -> RuntimeContractError:
    return RuntimeContractError(reason, message, status=503)


def tool_execute_enabled() -> bool:
    return os.environ.get(
        "JARVIS_OPENCLAW_TOOL_EXECUTE", "").strip().lower() in (
            "1", "true", "on", "yes")


def _default_registry_factory(employee_id: str) -> Any:
    from src.ai.jarvis import _shared_tools

    return _shared_tools(employee_id)[2]


def _result_text(result: Any) -> str:
    output = getattr(result, "output", None)
    if isinstance(output, str) and output:
        text = output
    elif output is not None:
        try:
            text = json.dumps(output, ensure_ascii=False, default=str)
        except Exception:
            text = str(output)
    else:
        text = str(getattr(result, "error", "") or "")
    if len(text) > _MAX_TEXT_CHARS:
        text = text[:_MAX_TEXT_CHARS] + "\n[truncated by host cap]"
    return text


def make_tool_execute_handler(
    registry_factory: Optional[RegistryFactory] = None,
    *,
    enabled: Optional[bool] = None,
) -> Handler:
    factory = registry_factory or _default_registry_factory

    def handler(req: dict[str, Any]) -> dict[str, Any]:
        if not (tool_execute_enabled() if enabled is None else enabled):
            raise _refuse(
                "tool_execute_disabled",
                "host tool.execute switch is off; refusing instead "
                "of executing")
        payload = req.get("payload") or {}
        tool_id = payload.get("tool")
        args = payload.get("args")
        if not (isinstance(tool_id, str) and tool_id.strip()
                and len(tool_id) <= 256):
            raise _refuse("payload_invalid",
                          "tool.execute requires a tool id")
        if not isinstance(args, dict):
            raise _refuse("payload_invalid",
                          "tool.execute args must be an object")
        try:
            if len(json.dumps(args, default=str)) > _MAX_ARGS_CHARS:
                raise _refuse("payload_too_large",
                              "tool.execute args exceed the host cap")
        except RuntimeContractError:
            raise
        except Exception:
            raise _refuse("payload_invalid",
                          "tool.execute args are not serialisable") \
                from None
        employee_id = str(req.get("employee_id") or "")
        try:
            registry = factory(employee_id)
        except Exception:
            raise _refuse("tool_registry_unavailable",
                          "host tool registry unavailable") from None
        if registry is None or not callable(
                getattr(registry, "execute", None)):
            raise _refuse("tool_registry_unavailable",
                          "host tool registry unavailable")
        call_id = payload.get("tool_call_id")
        try:
            result = registry.execute(
                tool_id.strip(), dict(args),
                principal_id=employee_id,
                correlation_id=call_id if isinstance(call_id, str)
                and call_id else None)
        except Exception:
            raise _refuse("tool_execute_failed",
                          "host tool execution failed") from None
        success = getattr(result, "success", None) is True
        return {
            "text": _result_text(result),
            "details": {
                "success": success,
                "timed_out": getattr(result, "timed_out", None) is True,
                "error_code": getattr(result, "error_code", None)
                if isinstance(getattr(result, "error_code", None), str)
                else None,
            },
        }

    return handler
