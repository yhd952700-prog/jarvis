"""LLM 畸形 JSON 修复唯一权威单出口（委托 json-repair）。

小众成熟开源线 B 分片 A（2026-12-20，Hughes 令不要自研先）真装入
json-repair（MIT，实测 0.64.10，零运行时依赖，纯 Python wheel）：
真替换两套手写解析——``ai/llm_support.parse_json_payload`` 的围栏
剥离 + ``raw_decode`` 扫描、``ai/goal_task_graph`` 的正则提取。
旧面共同缺陷：尾逗号/单引号/无引号键/截断输出一律解析失败，
goal 面更静默回落通用任务、丢弃模型真计划。

本模块只做产品契约外壳，修复算法全归 json-repair：

- 数组优先旧语义：先找 ``[`` 再找 ``{``（在案契约，见
  tests/test_backend_five11_deadcode.py），自该处起修复解析。
- 只接受 list/dict 结果；无 JSON、空输入、超限一律
  :class:`ValueError` fail-closed，绝不把修复出的标量/空串
  冒充结构化结果。下游类型/字段校验（TaskPlan 等）不变，
  修复只救语法、不放宽语义校验。
- 输入上限 1MB：模型回复远小于此，防病态大输入拖垮修复解析。
"""

from __future__ import annotations

from typing import Any

__all__ = ["parse_llm_json"]

_MAX_CHARS = 1_000_000


def parse_llm_json(text: str) -> Any:
    """从模型回复提取并修复第一个 JSON 数组/对象（数组优先）。

    无可修复的 JSON 结构时抛 :class:`ValueError`。
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("模型没有返回内容")
    if len(text) > _MAX_CHARS:
        raise ValueError("模型输出过长，拒绝修复解析")
    stripped = text.strip()
    if stripped.startswith("```"):
        first_newline = stripped.find("\n")
        if first_newline != -1:
            stripped = stripped[first_newline + 1:]
        if stripped.rstrip().endswith("```"):
            stripped = stripped.rstrip()[:-3]
    from json_repair import loads as _repair_loads

    for opener in ("[", "{"):
        index = stripped.find(opener)
        if index == -1:
            continue
        value = _repair_loads(stripped[index:])
        if isinstance(value, (list, dict)):
            return value
    raise ValueError("模型输出不是合法 JSON")
