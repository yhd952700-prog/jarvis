"""结构化输出校验权威测试（2026-12-19 分片C，试点转正）。

生产路径：llm_decomposer 经 structured_output.PlanTaskSpec 校验模型
JSON 计划（pydantic 本体，运行期依赖）。generator 为脚本替身（与既有
butler 链测试同法），不冒充真模型调用。Pydantic AI output_type 路径
未装可选 extra 时 skip 并写明原因，缺失/无模型路径仍跑。
"""
from __future__ import annotations

import importlib.util
import json

import pytest

from src.ai import structured_output as so
from src.ai.llm_decomposer import LLMTaskDecomposer
from src.kernels.execution import Goal, GoalDecomposer

HAS_PAI = importlib.util.find_spec("pydantic_ai") is not None
needs_pai = pytest.mark.skipif(
    not HAS_PAI, reason="pydantic-ai-slim 未安装（可选 extra [pydantic-ai]）"
)

GOAL_TEXT = "帮我查一下今天有什么值得关注的 AI 开源项目，然后整理成三条要点"


def _spec(**over):
    base = {
        "name": "调研",
        "description": "查资料",
        "capability": "network_bus",
        "inputs": {"query": "AI 开源项目"},
        "depends_on": [],
    }
    base.update(over)
    return base


# -- 校验模型本体 -----------------------------------------------------------

def test_valid_plan_and_aliases_and_wrapper():
    item = _spec(title="别名名", assignee="小王", reason="擅长")
    del item["depends_on"]
    item["dependencies"] = "调研"
    specs = so.validate_plan_payload({"tasks": [item]}, max_tasks=8)
    # name 优先于 title 别名；depends_on 标量收成数组
    assert specs[0].name == "调研"
    assert specs[0].depends_on == ["调研"]
    assert specs[0].assign_to == "小王"
    assert specs[0].description_from_model is True


def test_description_backfilled_from_name():
    spec = so.validate_plan_payload([_spec(description="")], max_tasks=8)[0]
    assert spec.description == "调研"
    assert spec.description_from_model is False


def test_max_tasks_truncates():
    specs = so.validate_plan_payload([_spec(name=f"t{i}") for i in range(10)],
                                     max_tasks=3)
    assert [s.name for s in specs] == ["t0", "t1", "t2"]


@pytest.mark.parametrize("payload", [
    "not-a-list",
    {"nope": []},
    ["not-an-object"],
    [_spec(name="")],
    [_spec(capability="  ")],
    [_spec(inputs="not-an-object")],
    [_spec(depends_on={"x": 1})],
    [_spec(depends_on=[{"nested": True}])],
    [{"description": "缺 name 与 capability"}],
])
def test_malformed_output_rejected(payload):
    with pytest.raises(so.PlanValidationError):
        so.validate_plan_payload(payload, max_tasks=8)


# -- 跨 Space 负测 ----------------------------------------------------------

@pytest.mark.parametrize("field", so.SCOPE_FIELDS)
def test_cross_space_field_rejected(field):
    with pytest.raises(so.PlanValidationError, match="跨 Space"):
        so.validate_plan_payload([_spec(**{field: "space-other"})],
                                 max_tasks=8, expected_space_id="space-mine")


def test_scope_field_without_expected_space_rejected():
    # 模型无权自选 Space：无期望上下文时自带归属字段同样拒绝。
    with pytest.raises(so.PlanValidationError, match="跨 Space"):
        so.validate_plan_payload([_spec(space_id="space-x")], max_tasks=8)


def test_cross_space_in_inputs_rejected():
    with pytest.raises(so.PlanValidationError, match="跨 Space"):
        so.validate_plan_payload(
            [_spec(inputs={"query": "q", "space_id": "space-other"})],
            max_tasks=8, expected_space_id="space-mine")


def test_matching_space_stripped_not_propagated():
    spec = so.validate_plan_payload(
        [_spec(space_id="space-mine",
               inputs={"query": "q", "company_id": "space-mine"})],
        max_tasks=8, expected_space_id="space-mine")[0]
    assert "space_id" not in spec.model_dump()
    assert spec.inputs == {"query": "q"}


# -- 生产接点：llm_decomposer 消费校验后 specs -------------------------------

def _decomposer(plan, **kw):
    return LLMTaskDecomposer(
        GoalDecomposer(),
        generator=lambda prompt: plan,  # 脚本替身，非真模型
        capability_provider=lambda: {"network_bus", "execution_pipeline"},
        **kw,
    )


def _plan_json(**over):
    return json.dumps([
        _spec(name="调研今日 AI 开源项目",
              inputs={"query": "AI 开源项目"}, **over),
        _spec(name="整理三条要点", capability="execution_pipeline",
              inputs={"instruction": "整理成三条要点"},
              depends_on=["调研今日 AI 开源项目"]),
    ], ensure_ascii=False)


def test_production_path_task_contract():
    """前端/网关消费的任务字段契约不变（name/description/capability_id/
    dependencies/inputs/assigned_*）。"""
    goal = Goal(id="g1", natural_language=GOAL_TEXT, scope="L1")
    tasks = _decomposer(_plan_json()).decompose(goal)
    assert goal.metadata["decomposition_source"] == "model"
    assert [t.capability_id for t in tasks] == [
        "network_bus", "execution_pipeline"]
    assert tasks[1].dependencies == [tasks[0].id]
    for task in tasks:
        assert task.name
        assert task.description
        assert task.goal_id == "g1"
        assert isinstance(task.inputs, dict)
        # assigned_* 为指派时动态挂载，消费面一律 getattr 取值
        assert getattr(task, "assigned_employee", None) is None
        assert getattr(task, "assignment_reason", None) is None
    snapshot = LLMTaskDecomposer._snapshot(tasks[0])
    assert set(snapshot) == {
        "id", "name", "description", "capability", "inputs",
        "dependencies", "max_retries", "assigned_agent",
        "assigned_employee", "assignment_reason",
    }


def test_cross_space_plan_falls_back_never_executes():
    """跨 Space 计划被校验拒绝 → 修一次仍拒 → 确定性回退，绝不执行
    模型给的跨 Space 任务。"""
    goal = Goal(id="g2", natural_language=GOAL_TEXT, scope="L1")
    tasks = _decomposer(
        _plan_json(space_id="space-other"), space_id="space-mine"
    ).decompose(goal)
    assert goal.metadata["decomposition_source"] == "keyword"
    assert all(t.name != "调研今日 AI 开源项目" for t in tasks)


def test_malformed_plan_falls_back():
    goal = Goal(id="g3", natural_language=GOAL_TEXT, scope="L1")
    tasks = _decomposer('[{"name": 1}]').decompose(goal)
    assert goal.metadata["decomposition_source"] == "keyword"
    assert tasks  # never-empty 回退契约


# -- Pydantic AI output_type 可选路径 ---------------------------------------

def test_agent_path_requires_caller_model():
    with pytest.raises(ValueError, match="不内置 Mock"):
        so.build_plan_agent(None)


def test_agent_path_unavailable_without_extra():
    if HAS_PAI:
        pytest.skip("pydantic-ai-slim 已安装，走 needs_pai 用例")
    with pytest.raises(so.StructuredOutputUnavailableError):
        so.build_plan_agent(object())


@needs_pai
def test_agent_output_type_same_model_and_mock_labelled():
    from pydantic_ai.models.test import TestModel

    model = TestModel(custom_output_args={"tasks": [_spec()]})
    result = so.run_plan_agent(model, "plan it", expected_space_id="s1")
    assert result["model_kind"] == "mock:test"  # Mock 如实标注
    assert [t.name for t in result["tasks"]] == ["调研"]
    assert isinstance(result["tasks"][0], so.PlanTaskSpec)


@needs_pai
def test_agent_cross_space_output_rejected():
    from pydantic_ai.models.test import TestModel

    model = TestModel(
        custom_output_args={"tasks": [_spec(space_id="space-other")]})
    with pytest.raises(so.PlanValidationError, match="跨 Space"):
        so.run_plan_agent(model, "plan it", expected_space_id="space-mine")
