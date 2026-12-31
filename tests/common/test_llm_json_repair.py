"""LLM 畸形 JSON 修复唯一权威（json-repair 单出口）。

旧面：llm_support.parse_json_payload 手写围栏剥离+raw_decode 扫描、
goal_task_graph._parse_decomposition_response 手写正则提取，两套均
对尾逗号/单引号/无引号键/截断直接失败（后者静默回落通用任务）。
新面：src/common/llm_json 单出口委托 json-repair（MIT），两调用方
只保留产品契约（数组优先旧语义、无 JSON fail-closed、类型校验）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_malformed_llm_json_repaired():
    from src.common.llm_json import parse_llm_json

    # 尾逗号 + 单引号 + 无引号键：旧 raw_decode/正则面全失败
    assert parse_llm_json("[{'id': 't1', 'depends_on': [],},]") == [
        {"id": "t1", "depends_on": []}
    ]
    assert parse_llm_json('prose {id: "t1", priority: 3,} tail') == {
        "id": "t1",
        "priority": 3,
    }
    # 截断（模型输出被切）：修复闭合而非整段丢弃
    assert parse_llm_json('[{"id": "t1"}, {"id": "t2"') == [
        {"id": "t1"},
        {"id": "t2"},
    ]


def test_legacy_contract_preserved():
    from src.ai.llm_support import parse_json_payload

    # 数组优先旧语义（test_backend_five11_deadcode 在案契约）
    assert parse_json_payload('prose {"a": [1, 2]} tail') == [1, 2]
    assert parse_json_payload('prose {"a": 1} tail') == {"a": 1}
    assert parse_json_payload('```json\n{"b": 1}\n```') == {"b": 1}
    with pytest.raises(ValueError):
        parse_json_payload("no json here")
    with pytest.raises(ValueError):
        parse_json_payload("   ")


def test_goal_decomposition_uses_repair_not_fallback():
    from src.ai.goal_task_graph import GoalTaskGraph

    from types import SimpleNamespace

    graph = GoalTaskGraph.__new__(GoalTaskGraph)
    graph.goal = SimpleNamespace(description="demo")
    parsed = graph._parse_decomposition_response(
        "[{'id': 'a', 'description': 'x',}, {'id': 'b', 'depends_on': ['a'],},]"
    )
    assert [t["id"] for t in parsed] == ["a", "b"]
    # 无 JSON 仍回落通用任务（旧契约不破）
    fallback = graph._parse_decomposition_response("no json at all")
    assert fallback and fallback[0]["id"] == "task_1"


def test_single_exit_source_assertions():
    common = (ROOT / "src/common/llm_json.py").read_text(encoding="utf-8")
    assert "json_repair" in common
    for rel in ("src/ai/llm_support.py", "src/ai/goal_task_graph.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "src.common.llm_json" in text, rel
        assert "JSONDecoder" not in text, rel
    goal = (ROOT / "src/ai/goal_task_graph.py").read_text(encoding="utf-8")
    assert r"\[.*\]" not in goal
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "json-repair" in pyproject
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: json-repair" in registry
