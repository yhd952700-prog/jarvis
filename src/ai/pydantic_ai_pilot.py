"""Pydantic AI 试点（2026-12-17 分片2，flag 默认关）。

定位：类型化单 Agent 适配层试点（结构化输出 + 工具调用 + 延迟审批），
不换 Runtime/Teams/Workflow 权威，不接 Logfire/Gateway。Deps 注入
Space/agent 上下文；工具 requires_approval=True，未批零执行——真实
接入时审批决定必须来自现有 approval 漏斗，本试点只验证原语。

依赖：可选 extra [pydantic-ai] 钉 pydantic-ai-slim==2.82.0（MIT，
实装实测版本；dbos pilot 先例，不进运行期依赖）。未装时入口抛
PilotUnavailableError 明示，不静默降级、不编结果。
开启：JARVIS_PYDANTIC_AI_PILOT_ENABLED=1（默认关，回滚=unset）。

无真 Key 时用 FunctionModel/TestModel——那是 **Mock 模型**，结果
model_kind 如实标注 mock:*，绝不冒充真外部模型调用。
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

FLAG_ENV = "JARVIS_PYDANTIC_AI_PILOT_ENABLED"
_TRUE = {"1", "true", "yes", "on"}

# RunContext 必须在模块全局可解析：pydantic-ai 用 get_type_hints 评估
# 工具签名，函数内局部导入 + future annotations 会 NameError（实测）。
# 受保护导入：未装 extra 时为 Any，入口仍抛 PilotUnavailableError。
try:
    from pydantic_ai import RunContext
except ImportError:  # pragma: no cover - 未装 extra 的环境
    RunContext = Any  # type: ignore[assignment,misc]


class PilotDisabledError(RuntimeError):
    """flag 关闭时调用试点入口。"""


class PilotUnavailableError(RuntimeError):
    """pydantic-ai-slim 未安装（可选 extra 未装）。"""


def pilot_enabled() -> bool:
    return os.environ.get(FLAG_ENV, "").strip().lower() in _TRUE


@dataclass
class PilotDeps:
    """依赖注入：Space/agent 上下文 + 工具调用记录（审计回流的雏形）。"""

    space_id: str
    agent_id: str
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)


def _require() -> None:
    if not pilot_enabled():
        raise PilotDisabledError(f"{FLAG_ENV} 未开启（默认关）")
    try:
        import pydantic_ai  # noqa: F401
    except ImportError as exc:
        raise PilotUnavailableError(
            "pydantic-ai-slim 未安装：pip install -e '.[pydantic-ai]'"
        ) from exc


def scripted_mock_model():
    """Mock 模型（FunctionModel 脚本）：先调 lookup 工具，再给结构化输出。

    这是测试替身，不是真模型；真实接入须经 Model Hub 绑定构造
    provider 模型（见 docs/langgraph-decision-20261217.md 对照节）。
    """
    from pydantic_ai.messages import ModelResponse, ToolCallPart
    from pydantic_ai.models.function import FunctionModel

    def fn(messages, info):
        if "ToolReturnPart" in str(messages):
            return ModelResponse(
                parts=[
                    ToolCallPart(
                        tool_name=info.output_tools[0].name,
                        args={"summary": "done", "score": 5},
                    )
                ]
            )
        return ModelResponse(
            parts=[ToolCallPart(tool_name="lookup", args={"key": "k1"})]
        )

    return FunctionModel(fn)


def run_pilot(
    prompt: str,
    *,
    space_id: str,
    agent_id: str,
    approve: bool,
    model: Optional[Any] = None,
) -> Dict[str, Any]:
    """跑一轮试点：结构化输出 + 需审批工具的延迟审批闭环。

    approve=False 时工具被拒、零执行，模型仍须给出结构化输出。
    model 缺省为 scripted_mock_model()（Mock，如实标注）。
    """
    _require()
    if not space_id or not agent_id:
        raise ValueError("space_id 与 agent_id 必填（SpaceContext 纪律）")

    from pydantic import BaseModel
    from pydantic_ai import (
        Agent,
        DeferredToolRequests,
        DeferredToolResults,
        ToolApproved,
        ToolDenied,
    )

    class PilotOutput(BaseModel):
        summary: str
        score: int

    used_model = model if model is not None else scripted_mock_model()
    model_kind = (
        "mock:function"
        if type(used_model).__name__ == "FunctionModel"
        else "mock:test"
        if type(used_model).__name__ == "TestModel"
        else "external:caller-supplied"
    )

    agent = Agent(
        used_model,
        deps_type=PilotDeps,
        output_type=[PilotOutput, DeferredToolRequests],
        system_prompt="You are a JARVIS pilot agent. Use lookup, then answer.",
    )

    @agent.tool(requires_approval=True)
    def lookup(ctx: RunContext[PilotDeps], key: str) -> str:
        ctx.deps.tool_calls.append(
            {"tool": "lookup", "key": key, "space_id": ctx.deps.space_id,
             "agent_id": ctx.deps.agent_id}
        )
        return f"value:{key}"

    deps = PilotDeps(space_id=space_id, agent_id=agent_id)
    result = agent.run_sync(prompt, deps=deps)
    deferred_seen = isinstance(result.output, DeferredToolRequests)
    if deferred_seen:
        verdict = ToolApproved() if approve else ToolDenied()
        results = DeferredToolResults(
            approvals={a.tool_call_id: verdict for a in result.output.approvals}
        )
        result = agent.run_sync(
            message_history=result.all_messages(),
            deferred_tool_results=results,
            deps=deps,
        )
    output = result.output
    return {
        "output": output.model_dump() if hasattr(output, "model_dump") else output,
        "output_type": type(output).__name__,
        "deferred_seen": deferred_seen,
        "approved": approve if deferred_seen else None,
        "tool_calls": deps.tool_calls,
        "model_kind": model_kind,
        "usage_requests": result.usage.requests,
        "authority": "pilot-only",
    }
