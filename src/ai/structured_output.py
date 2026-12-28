"""结构化输出校验权威（2026-12-19 全球扩展分片C，试点转正）。

唯一校验真相是本模块的 Pydantic ``BaseModel``（``PlanTaskSpec`` /
``TaskPlan``）：

- 默认生产路径（``llm_decomposer`` 消费模型 JSON 计划）用 pydantic
  本体校验——pydantic 已是运行期依赖（pyproject ``pydantic>=2.7.0``），
  默认路径不硬依赖 pydantic-ai。
- 可选增强路径（``build_plan_agent``）把同一个 ``TaskPlan`` 交给
  Pydantic AI 的 ``output_type``，由上游在模型调用内做结构化输出
  校验与重试；校验模型与默认路径完全相同，不存在双校验真相。
  pydantic-ai-slim（MIT）保持可选 extra ``[pydantic-ai]`` 钉
  ``==2.82.0``：它带 provider SDK / graph 等传递依赖，默认安装不
  应为结构化校验背上整套 Agent 框架；未装时入口抛
  ``StructuredOutputUnavailableError`` 明示，不静默降级、不编结果。

原试点 ``pydantic_ai_pilot.py``（flag 默认关、无生产调用、内置
scripted mock 模型 + demo lookup 工具）已删除：正式模块不内置
Mock 模型，``model`` 必须由调用方经 Model Hub 绑定后传入，
``model_kind`` 如实标注 mock / external，绝不冒充真外部调用。
审批仍走现有 approval 漏斗，本模块不复制审批权威。

Space 纪律（Space 后加，最终负测全过）：计划 spec 不得自带与期望
Space 不符的 ``space_id`` / ``company_id`` / ``tenant_id`` /
``workspace_id``（含 ``inputs`` 内同名字段）——模型无权选择或
跨越 Space；与期望一致的字段被剥离、不向下游传播。期望 Space
由调用方从已绑定的 runtime scope 传入，本模块不照搬
Tenant/Workspace 体系。
"""
from __future__ import annotations

from typing import Any

from ..common import planner_value as _pv
from ..common import validator_value as _vv
from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    TypeAdapter,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

#: spec / inputs 中代表归属范围的字段名。出现且与期望 Space 不符即拒绝。
SCOPE_FIELDS = ("space_id", "company_id", "tenant_id", "workspace_id")


class PlanValidationError(ValueError):
    """模型计划未过结构化校验（畸形输出 / 跨 Space 参数等）。"""


class StructuredOutputUnavailableError(RuntimeError):
    """pydantic-ai-slim 未安装（可选 extra 未装）时调用 Agent 路径。"""


def _check_scope_value(field: str, value: Any, expected: str) -> None:
    if value is None:
        return
    text = value.strip() if isinstance(value, str) else None
    if text is None or (text and text != expected):
        raise ValueError(
            f"计划携带跨 Space 参数 {field}，与当前 Space 不符，拒绝"
        )


class PlanTaskSpec(BaseModel):
    """一个子任务 spec：模型计划的唯一结构契约。

    别名兼容模型常见写法（title/capability_id/dependencies/assignee/
    reason），与原手写 ``_normalize_specs`` 接受面一致；未知字段忽略
    （模型多写无害字段不整单拒绝），但归属范围字段单独捕获校验。
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True,
                              validate_assignment=True)

    name: str = Field(validation_alias=AliasChoices("name", "title"))
    description: str = ""
    capability: str = Field(
        validation_alias=AliasChoices("capability", "capability_id")
    )
    inputs: dict[str, Any] = Field(default_factory=dict)
    depends_on: list[str | int] = Field(
        default_factory=list,
        validation_alias=AliasChoices("depends_on", "dependencies"),
    )
    assign_to: str = Field(
        default="", validation_alias=AliasChoices("assign_to", "assignee")
    )
    assign_reason: str = Field(
        default="", validation_alias=AliasChoices("assign_reason", "reason")
    )
    # 归属范围字段：只捕获校验，永不向下游传播（exclude=True）。
    space_id: str | None = Field(default=None, exclude=True)
    company_id: str | None = Field(default=None, exclude=True)
    tenant_id: str | None = Field(default=None, exclude=True)
    workspace_id: str | None = Field(default=None, exclude=True)

    _description_from_model: bool = PrivateAttr(default=False)

    @property
    def description_from_model(self) -> bool:
        """description 是否由模型原文给出（False = 回填了 name）。"""
        return self._description_from_model

    @model_validator(mode="before")
    @classmethod
    def _no_shadow_keys(cls, value: Any) -> Any:
        # Shadow spellings of known keys (fullwidth name, camel
        # scope) beside the exact keys were silently dropped /
        # rode as a second identity (validator-check-b).
        if not _vv.plan_spec_keys_ok(value):
            raise ValueError("任务 spec 携带影子键拼写，拒绝")
        return value

    @field_validator("name", mode="before")
    @classmethod
    def _required_text(cls, value: Any, info: ValidationInfo) -> str:
        # Containers/numbers are never str()-ified into a task name
        # ("['evil']" / "True" / "1" rode through before).
        text = _vv.required_text_or_none(value)
        if text is None:
            raise ValueError(f"任务缺少 {info.field_name}")
        return text

    @field_validator("capability", mode="before")
    @classmethod
    def _capability_identity(cls, value: Any) -> str:
        text = _vv.identity_text_or_none(value)
        if text is None:
            raise ValueError("任务缺少 capability")
        return text

    @field_validator("description", mode="before")
    @classmethod
    def _description_text(cls, value: Any) -> str:
        text = _vv.optional_text_or_none(value, multiline=True)
        if text is None:
            raise ValueError("任务 description 不是有界文本")
        return text

    @field_validator("assign_to", mode="before")
    @classmethod
    def _assign_identity(cls, value: Any) -> str:
        if value is None or (type(value) is str and not value.strip()):
            return ""
        text = _vv.identity_text_or_none(value, cap=_vv.MAX_NAME)
        if text is None:
            raise ValueError("任务指派字段不是有界单行文本")
        return text

    @field_validator("assign_reason", mode="before")
    @classmethod
    def _optional_text(cls, value: Any) -> str:
        text = _vv.optional_text_or_none(value, cap=_vv.MAX_NAME)
        if text is None:
            raise ValueError("任务指派字段不是有界单行文本")
        return text

    @field_validator("inputs", mode="before")
    @classmethod
    def _inputs_object(cls, value: Any) -> dict[str, Any]:
        inputs = _pv.plan_inputs_or_none(value)
        if inputs is None:
            raise ValueError("任务 inputs 不是有界 JSON 对象")
        return inputs

    @field_validator("depends_on", mode="before")
    @classmethod
    def _depends_list(cls, value: Any) -> list[str | int]:
        depends = _vv.depends_or_none(value)
        if depends is None:
            raise ValueError("任务 depends_on 不是有界依赖数组")
        return depends

    @model_validator(mode="after")
    def _scope_and_description(self, info: ValidationInfo) -> PlanTaskSpec:
        expected = ""
        if info.context:
            judged = _vv.expected_space_or_none(
                info.context.get("expected_space_id"))
            if judged is None:
                raise ValueError("期望 Space 形状不合法，拒绝")
            expected = judged
        for field in SCOPE_FIELDS:
            _check_scope_value(field, getattr(self, field), expected)
            object.__setattr__(self, field, None)
        # Nested inputs.x.space_id is the same cross-Space claim;
        # matching fields are stripped at any depth, never propagated.
        bad = _vv.strip_scope_fields(self.inputs, SCOPE_FIELDS, expected)
        if bad:
            raise ValueError(
                f"计划携带跨 Space 参数 {bad}，与当前 Space 不符，拒绝"
            )
        self._description_from_model = bool(self.description)
        if not self.description:
            object.__setattr__(self, "description", self.name)
        return self


class TaskPlan(BaseModel):
    """整份计划：Pydantic AI ``output_type`` 与 JSON 路径共用同一契约。"""

    model_config = ConfigDict(extra="ignore",
                              validate_assignment=True)

    tasks: list[PlanTaskSpec] = Field(default_factory=list)

    @field_validator("tasks", mode="before")
    @classmethod
    def _tasks_bounded(cls, value: Any) -> Any:
        if type(value) is not list or len(value) > _vv.MAX_TASKS:
            raise ValueError("计划任务数不是有界数组")
        return value


_PLAN_ADAPTER: TypeAdapter = TypeAdapter(list[PlanTaskSpec])


def _readable_errors(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors()[:5]:
        loc = ".".join(str(p) for p in err.get("loc", ()))
        parts.append(f"{loc}: {err.get('msg', '')}" if loc else str(err.get("msg", "")))
    return "；".join(parts) or str(exc)


def validate_plan_payload(
    payload: Any,
    *,
    max_tasks: int,
    expected_space_id: str = "",
) -> list[PlanTaskSpec]:
    """校验模型计划 payload，返回校验后 specs（唯一校验入口）。

    接受 JSON 数组，或 ``{tasks|subtasks|plan|steps: [...]}`` 包装；
    超出 ``max_tasks`` 的尾部截断（与原手写 normalize 行为一致）。
    畸形输出 / 跨 Space 参数抛 ``PlanValidationError``。
    """
    cap = _vv.max_tasks_or_none(max_tasks)
    if cap is None:
        raise PlanValidationError("max_tasks 不是有界正整数")
    expected = _vv.expected_space_or_none(expected_space_id)
    if expected is None:
        raise PlanValidationError("expected_space_id 形状不合法")
    payload = _pv.plan_payload_tasks_or_none(
        payload, SCOPE_FIELDS, expected)
    if payload is None:
        raise PlanValidationError("模型输出不是任务数组")
    try:
        return _PLAN_ADAPTER.validate_python(
            payload[:cap],
            context={"expected_space_id": expected},
        )
    except ValidationError as exc:
        raise PlanValidationError(
            f"模型计划未过结构化校验：{_readable_errors(exc)}"
        ) from exc


def classify_model(model: Any) -> str:
    """如实标注模型种类：Mock/垃圾绝不冒充真外部模型。"""
    return _pv.plan_model_kind(model)


def build_plan_agent(model: Any, *, system_prompt: str | None = None) -> Any:
    """构造 Pydantic AI Agent，``output_type=TaskPlan``（同一校验模型）。

    ``model`` 必须由调用方传入（Model Hub 绑定构造的 provider 模型，
    或测试中如实标注的 Mock）；本模块不内置任何默认/Mock 模型。
    未装可选 extra 时抛 ``StructuredOutputUnavailableError``。
    """
    if model is None:
        raise ValueError("model 必填：正式模块不内置 Mock 模型冒充真调用")
    if _pv.plan_model_kind(model) == "invalid":
        raise ValueError("model 形状不合法：须为模型对象或有界模型名")
    if system_prompt is not None:
        system_prompt = _pv.plan_prompt_or_none(system_prompt)
        if system_prompt is None:
            raise PlanValidationError("system_prompt 不是有界文本")
    try:
        from pydantic_ai import Agent
    except ImportError as exc:
        raise StructuredOutputUnavailableError(
            "pydantic-ai-slim 未安装：pip install -e '.[pydantic-ai]'"
            "（默认校验路径不依赖它，见 validate_plan_payload）"
        ) from exc
    return Agent(
        model,
        output_type=TaskPlan,
        system_prompt=system_prompt
        or "You are the JARVIS task planner. Output a structured task plan.",
    )


def run_plan_agent(
    model: Any,
    prompt: str,
    *,
    expected_space_id: str = "",
    system_prompt: str | None = None,
) -> dict[str, Any]:
    """跑一轮结构化计划生成并复核 Space 纪律。

    Pydantic AI 在调用内按 ``TaskPlan`` 校验输出形状；该校验无
    期望 Space 上下文，故模型输出只要自带归属范围字段即被拒
    （比 JSON 路径更严：模型本就不该输出归属）。返回前再用同一
    模型带 context 复核一遍（同一校验真相，非第二套规则）。
    上游输出重试耗尽且根因是校验失败时，翻译为
    ``PlanValidationError``，与 JSON 路径同一错误面。
    ``model_kind`` 如实标注。
    """
    judged_prompt = _pv.plan_prompt_or_none(prompt)
    if judged_prompt is None:
        raise PlanValidationError("prompt 不是有界文本")
    if _vv.expected_space_or_none(expected_space_id) is None:
        raise PlanValidationError("expected_space_id 形状不合法")
    if _pv.plan_model_kind(model) in ("none", "invalid"):
        raise ValueError("model 必填且形状须合法")
    agent = build_plan_agent(model, system_prompt=system_prompt)
    try:
        result = agent.run_sync(judged_prompt)
    except Exception as exc:
        cause = exc.__cause__
        if isinstance(cause, ValidationError):
            raise PlanValidationError(
                f"模型计划未过结构化校验：{_readable_errors(cause)}"
            ) from None
        raise RuntimeError(
            f"结构化计划调用失败（{type(exc).__name__}）") from None
    plan = getattr(result, "output", None)
    if type(plan) is not TaskPlan:
        raise PlanValidationError("模型输出不是结构化计划")
    usage = _pv.plan_usage_requests_or_none(
        getattr(getattr(result, "usage", None), "requests", None))
    if usage is None:
        raise PlanValidationError("模型用量形状不合法")
    specs = validate_plan_payload(
        [task.model_dump() for task in plan.tasks],
        max_tasks=max(1, len(plan.tasks)),
        expected_space_id=expected_space_id,
    )
    return {
        "tasks": specs,
        "model_kind": classify_model(model),
        "usage_requests": usage,
    }


__all__ = [
    "PlanTaskSpec",
    "TaskPlan",
    "PlanValidationError",
    "StructuredOutputUnavailableError",
    "SCOPE_FIELDS",
    "validate_plan_payload",
    "build_plan_agent",
    "run_plan_agent",
    "classify_model",
]
