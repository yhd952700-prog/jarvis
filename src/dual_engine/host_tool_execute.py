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
from src.common.policy_value import TRUTHY_WORDS

import json
import os
from typing import Any, Callable, Optional

from src.common.argument_value import (
    tool_call_args_or_none,
    tool_call_name_or_none,
    tool_result_text_or_empty,
)
from src.common.stream_value import stream_id_or_none

from .host_callback import Handler
from .runtime import RuntimeContractError

_MAX_TEXT_CHARS = 200_000
_MAX_ARGS_CHARS = 200_000
RegistryFactory = Callable[[str], Any]


def _refuse(reason: str, message: str) -> RuntimeContractError:
    return RuntimeContractError(reason, message, status=503)


def tool_execute_enabled() -> bool:
    from src.common.env_parse import truthy_in

    return truthy_in(
        os.environ.get("JARVIS_OPENCLAW_TOOL_EXECUTE", ""),
        TRUTHY_WORDS)


def _default_registry_factory(employee_id: str) -> Any:
    from src.ai.jarvis import _shared_tools

    return _shared_tools(employee_id)[2]


def _result_text(result: Any) -> str:
    return tool_result_text_or_empty(
        getattr(result, "output", None),
        getattr(result, "error", None),
        _MAX_TEXT_CHARS)


def make_tool_execute_handler(
    registry_factory: Optional[RegistryFactory] = None,
    *,
    enabled: Optional[bool] = None,
) -> Handler:
    factory = registry_factory or _default_registry_factory

    def handler(req: dict[str, Any]) -> dict[str, Any]:
        # Only the true boolean True enables (toolcall-check):
        # enabled="false"/1 must never bool()-read as on.
        if not (tool_execute_enabled() if enabled is None
                else enabled is True):
            raise _refuse(
                "tool_execute_disabled",
                "host tool.execute switch is off; refusing instead "
                "of executing")
        if type(req) is not dict:
            raise _refuse("payload_invalid",
                          "tool.execute request must be an object")
        payload = req.get("payload")
        if type(payload) is not dict:
            raise _refuse("payload_invalid",
                          "tool.execute payload must be an object")
        tool_id = tool_call_name_or_none(payload.get("tool"))
        if tool_id is None:
            raise _refuse("payload_invalid",
                          "tool.execute requires a tool id")
        args = tool_call_args_or_none(payload.get("args"))
        if args is None:
            raise _refuse("payload_invalid",
                          "tool.execute args must be a judged object")
        if len(json.dumps(args, ensure_ascii=False)) > _MAX_ARGS_CHARS:
            raise _refuse("payload_too_large",
                          "tool.execute args exceed the host cap")
        employee_id = stream_id_or_none(req.get("employee_id"))
        if employee_id is None:
            raise _refuse("payload_invalid",
                          "tool.execute requires an employee id")
        call_id = payload.get("tool_call_id")
        if call_id is not None:
            call_id = stream_id_or_none(call_id)
            if call_id is None:
                raise _refuse(
                    "payload_invalid",
                    "tool.execute tool_call_id shape invalid")
        try:
            registry = factory(employee_id)
        except Exception:
            raise _refuse("tool_registry_unavailable",
                          "host tool registry unavailable") from None
        if registry is None or not callable(
                getattr(registry, "execute", None)):
            raise _refuse("tool_registry_unavailable",
                          "host tool registry unavailable")
        try:
            result = registry.execute(
                tool_id, args,
                principal_id=employee_id,
                correlation_id=call_id)
        except Exception:
            raise _refuse("tool_execute_failed",
                          "host tool execution failed") from None
        success = getattr(result, "success", None) is True
        error_code = stream_id_or_none(
            getattr(result, "error_code", None))
        return {
            "text": _result_text(result),
            "details": {
                "success": success,
                "timed_out": getattr(result, "timed_out", None) is True,
                "error_code": error_code,
            },
        }

    return handler
