"""第三季 S3-3：推理深度参数 plumbing（纯函数，可单测穷举）。

规格依据：定版第二节补核结论 3 + 第七节「推理深度开关小项」——只给本身
支持 effort/thinking 参数的厂商做参数 plumbing，映射 V9 的 hard 档；
范围封顶：不新造模式、不加 UI 开关、不动前端。

口径（逐厂商官方文档核实，2026-11-22；逐家依据见
``upgrade3-evidence/s3-3-reason/PROVIDER-VERIFICATION.md``）：

* 只在 ``route_grade == "hard"`` 时带参数；其余档（light / pinned / 未分级）
  一律不带——厂商默认行为零变化（DeepSeek/Moonshot 的思考默认开，保持默认）。
* 支持与否按**模型**判定：厂商支持该参数不等于每个模型都支持，给不支持的
  模型硬塞参数会被上游 400（如 OpenAI 非推理模型收到 ``reasoning_effort``、
  Gemini 2.0 收到 ``thinkingConfig``）。模型不在支持清单内 → 返回空 dict，
  请求体逐字不变。
* 预算/档位值写死在本模块常量里，逐个注明官方来源；改值必须先改这里并
  在核实表里更新依据，不许在调用点散落字面量。
"""

from __future__ import annotations

import re
from typing import Any, Dict

#: 触发深度参数的唯一档位（V9 ``grade_turn`` 的 hard）。
HARD_GRADE = "hard"

# --- 各厂商 hard 档映射值（来源：各厂商官方文档，核实于 2026-11-22） ---

#: OpenAI：Chat Completions 的 ``reasoning_effort``，官方 Reasoning 指南
#: 取值 low/medium/high（新模型另有 minimal/none/xhigh）；hard 映射 high。
OPENAI_HARD_EFFORT = "high"
#: Anthropic：Messages API 手动扩展思考 ``thinking.budget_tokens``；
#: 官方约束：最小 1024、必须小于 max_tokens。hard 预算取 8192（官方建议
#: 复杂任务从 16000 起步、简单任务近 1024；8192 为中间档，配合下方
#: max_tokens 下限保证 budget < max_tokens 恒成立）。
ANTHROPIC_HARD_BUDGET_TOKENS = 8192
#: Anthropic：带 thinking 时 max_tokens 的下限 = budget + 4096 回答余量。
ANTHROPIC_THINKING_MIN_MAX_TOKENS = ANTHROPIC_HARD_BUDGET_TOKENS + 4096
#: Google：Gemini 2.5 用 ``thinkingConfig.thinkingBudget``（官方 Thinking
#: 文档：2.5 系列用 budget、3 系列用 level，不可混用）。hard 取 8192，
#: 与 2.5 未指定时的动态上限同量级。
GOOGLE_25_HARD_THINKING_BUDGET = 8192
#: Google：Gemini 3+ 用 ``thinkingConfig.thinkingLevel``，hard 映射 HIGH。
GOOGLE_3_HARD_THINKING_LEVEL = "HIGH"
#: DeepSeek：官方 Thinking Mode 文档（OpenAI 格式）——开关
#: ``thinking: {"type": "enabled"}`` + ``reasoning_effort``（low/high/max）。
DEEPSEEK_HARD_EFFORT = "high"
#: Moonshot：Kimi K3 官方口径顶层 ``reasoning_effort``（low/high/max）。
MOONSHOT_K3_HARD_EFFORT = "high"
#: Ollama：官方 Thinking 文档——``think`` 可为布尔或等级字符串；gpt-oss
#: 只认等级（low/medium/high），其余思考模型布尔最稳。hard：gpt-oss 用
#: "high"，其余用 True。
OLLAMA_GPT_OSS_HARD_LEVEL = "high"

_OPENAI_REASONING_RE = re.compile(r"^(gpt-5|o[0-9])")
_ANTHROPIC_THINKING_PREFIXES = ("claude-3-7", "claude-sonnet-4", "claude-opus-4")
#: Opus 4.6 起手动 budget 模式被官方弃用（改 adaptive），不接手动参数。
_ANTHROPIC_MANUAL_EXCLUDED_PREFIXES = ("claude-opus-4-6", "claude-opus-4-7", "claude-opus-4-8")
_OLLAMA_THINKING_MARKERS = (
    "qwen3", "deepseek-r1", "deepseek-v3", "magistral", "cogito",
    "phi4-reasoning",
)


def _model(model: Any) -> str:
    return str(model or "").strip().lower()


def reasoning_params(provider: str, model: Any, route_grade: Any) -> Dict[str, Any]:
    """返回应合并进该厂商请求体的深度参数；不适用时返回空 dict。

    ``provider`` 是小写厂商键（openai/anthropic/google/deepseek/moonshot/
    ollama）；未知厂商、非 hard 档、模型不支持时一律空 dict（零行为变化）。
    Google 返回 ``{"thinking_config": {...}}`` 中间形态，由 GoogleProvider
    翻译成 SDK 的 ``types.ThinkingConfig``。
    """
    if str(route_grade or "") != HARD_GRADE:
        return {}
    m = _model(model)
    key = str(provider or "").strip().lower()

    if key == "openai":
        # 仅推理模型族（gpt-5 系 / o 系）；gpt-4 等非推理模型官方不支持。
        if _OPENAI_REASONING_RE.match(m):
            return {"reasoning_effort": OPENAI_HARD_EFFORT}
        return {}

    if key == "anthropic":
        # 手动扩展思考：Claude 3.7 / Sonnet 4 / Opus 4（4.6+ 弃用手动模式）。
        if m.startswith(_ANTHROPIC_MANUAL_EXCLUDED_PREFIXES):
            return {}
        if m.startswith(_ANTHROPIC_THINKING_PREFIXES):
            return {
                "thinking": {
                    "type": "enabled",
                    "budget_tokens": ANTHROPIC_HARD_BUDGET_TOKENS,
                }
            }
        return {}

    if key == "google":
        if m.startswith("gemini-2.5"):
            return {"thinking_config": {"thinking_budget": GOOGLE_25_HARD_THINKING_BUDGET}}
        if m.startswith("gemini-3"):
            return {"thinking_config": {"thinking_level": GOOGLE_3_HARD_THINKING_LEVEL}}
        return {}

    if key == "deepseek":
        # 当前官方模型（deepseek-chat/reasoner 及 V4 系）均支持思考模式。
        if m.startswith("deepseek"):
            return {
                "thinking": {"type": "enabled"},
                "reasoning_effort": DEEPSEEK_HARD_EFFORT,
            }
        return {}

    if key == "moonshot":
        # K3：顶层 reasoning_effort；K2.x：只有 thinking 开关（无档位/预算）；
        # moonshot-v1 系不支持任何思考参数。
        if "kimi-k3" in m:
            return {"reasoning_effort": MOONSHOT_K3_HARD_EFFORT}
        if "kimi" in m:
            return {"thinking": {"type": "enabled"}}
        return {}

    if key == "ollama":
        if "gpt-oss" in m:
            return {"think": OLLAMA_GPT_OSS_HARD_LEVEL}
        if any(marker in m for marker in _OLLAMA_THINKING_MARKERS):
            return {"think": True}
        return {}

    return {}


def reasoning_label(provider: str, model: Any, route_grade: Any) -> str:
    """账本用的紧凑标签，如 ``openai:reasoning_effort=high``；未带参数时 ""。"""
    params = reasoning_params(provider, model, route_grade)
    if not params:
        return ""
    parts = []
    for name, value in params.items():
        if isinstance(value, dict):
            inner = ",".join(f"{k}={v}" for k, v in sorted(value.items()))
            parts.append(f"{name}={{{inner}}}")
        else:
            parts.append(f"{name}={value}")
    return f"{str(provider or '').strip().lower()}:" + ";".join(parts)


__all__ = [
    "ANTHROPIC_HARD_BUDGET_TOKENS",
    "ANTHROPIC_THINKING_MIN_MAX_TOKENS",
    "DEEPSEEK_HARD_EFFORT",
    "GOOGLE_25_HARD_THINKING_BUDGET",
    "GOOGLE_3_HARD_THINKING_LEVEL",
    "HARD_GRADE",
    "MOONSHOT_K3_HARD_EFFORT",
    "OLLAMA_GPT_OSS_HARD_LEVEL",
    "OPENAI_HARD_EFFORT",
    "reasoning_label",
    "reasoning_params",
]
