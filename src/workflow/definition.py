"""工作流定义：节点 / 连线 / 触发器的数据结构、校验与内置模板。

本模块**只做数据**，不执行任何东西：把"人画的流程"变成一份可校验、可持久化、
可导入导出的 JSON。定义规范化/图校验判定唯一权威是双引擎 TS 核心
``sidecar/src/workflow-definition.ts``（Paperclip validators 形态，MIT）；
本模块只做适配（形状常量/图查询/运行时条件判定/模板形状），判定删旧，
核心不可用 fail-closed 503，绝不回落本地判定、不伪造定义。真正落到执行层的动作由 :mod:`src.workflow.engine` 的
``ExecutionBridge`` 完成 —— 它复用现有 ``AIStateManager.create_and_execute_goal``
与 ``assign_task``，不另造 Agent 执行引擎。

节点类型与执行层落点
====================
============  ==========================================================
``start``     起点（唯一，无入边）
``end``       终点（无出边）
``task``      创建任务：把目标提交给现有执行层，后台跑、不等待
``agent``     Agent 执行：提交目标并轮询到终态（timeout / retry 在这里生效）
``approval``  人工审批：流程挂起，进审批中心待办队列
``review``    结果审核：与 approval 共用待办机制，语义是"看过结果再放行"
``notify``    通知：发一条真实事件 + 审计
``archive``   归档：把本次运行的输入输出固化到运行实例上
``parallel``  并行分支：所有匹配出边同时执行（真实线程）
``join``      汇聚：等待并行分支（``all`` / ``any``）
============  ==========================================================
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.common.coded_error import CodedError
from src.common.definition_value import clean_definition_outcome
from src.common.dot_path import MISSING, resolve_dot_path
from src.common.workflow_value import (
    workflow_condition_contains, workflow_condition_eq,
    workflow_condition_in, workflow_condition_truthy,
    workflow_core_definition_or_none, workflow_id_or_none,
    workflow_label_or_none, workflow_shadow_word)

SCHEMA_VERSION = 1

NODE_TYPES = (
    "start",
    "end",
    "task",
    "agent",
    "approval",
    "review",
    "notify",
    "archive",
    "parallel",
    "join",
)

#: 会真正调用执行层、可能长时间运行的节点。
EXECUTING_NODE_TYPES = ("task", "agent")

#: 需要人工决定、会让流程挂起的节点。
APPROVAL_NODE_TYPES = ("approval", "review")

#: 校验允许的条件操作符。故意保持保守：解析不了的一律拒绝，不猜语义。
CONDITION_OPS = ("eq", "ne", "in", "contains", "truthy", "falsy")

TRIGGER_TYPES = ("manual", "interval", "daily", "event")

NODE_TYPE_LABELS = {
    "start": "开始",
    "end": "结束",
    "task": "创建任务",
    "agent": "Agent 执行",
    "approval": "人工审批",
    "review": "结果审核",
    "notify": "通知",
    "archive": "归档",
    "parallel": "并行分支",
    "join": "汇聚",
}

#: 默认节点超时（秒）。审批节点默认 1 小时；执行节点默认 10 分钟。
DEFAULT_APPROVAL_TIMEOUT = 3600
DEFAULT_EXECUTION_TIMEOUT = 600

MAX_NODES = 200
MAX_EDGES = 400
MAX_TIMEOUT_SECONDS = 7 * 24 * 3600


class DefinitionError(CodedError):
    """流程定义不合法（API 层直接翻译成 400）。

    参数序 (code, message, status_code=400) 为既有调用面保留，
    三件套/detail/http_exception 归 CodedError 唯一权威
    （backend-five18 分片 B）。
    """

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(status_code, code, message)


# ── 定义规范化（TS 唯一权威适配）──────────────────────────────


def normalise_definition(
    raw: Any,
    *,
    owner_account_id: str = "",
    created_by: str = "",
    space_id: Any = None,
    client: Any = None,
) -> Dict[str, Any]:
    """校验并返回一份**新**的定义字典（判定在 TS 核心）。

    失败抛 :class:`DefinitionError`（核心拒绝保留原 code/message；
    核心不可用 503 ``workflow_definition_unavailable``，不伪造定义）。
    调用点无真实 Space 时走 global_legacy 桶（不授予任何权限）；
    payload/definition/variables 跨 Space 认领由 TS 核心拒绝。
    """
    from src.dual_engine.computer import ComputerContractError
    from src.dual_engine.workflow_definition import (
        WorkflowDefinitionRefusalError,
        default_client,
        envelope_space_id,
    )

    owner = workflow_label_or_none(owner_account_id)
    creator = workflow_label_or_none(created_by)
    if owner is None or creator is None:
        raise DefinitionError(
            "invalid_definition", "流程定义身份形状不合法")
    try:
        core = client if client is not None else default_client()
        call = getattr(core, "call", None)
    except Exception:  # noqa: BLE001 - evil client/default fail closed
        raise DefinitionError(
            "workflow_definition_unavailable",
            "流程定义校验核心不可用", status_code=503) from None
    if not callable(call):
        raise DefinitionError(
            "workflow_definition_unavailable",
            "流程定义校验核心不可用", status_code=503)
    try:
        outcome = call(
            "normalise_definition",
            envelope_space_id(space_id),
            {
                "definition": raw,
                "owner_account_id": owner,
                "created_by": creator,
            },
        )
    except WorkflowDefinitionRefusalError as exc:
        raise DefinitionError(exc.reason, str(exc)) from exc
    except ComputerContractError:
        raise DefinitionError(
            "workflow_definition_unavailable",
            "流程定义校验核心不可用",
            status_code=503,
        ) from None
    except Exception:  # noqa: BLE001 - raw core errors never echo
        raise DefinitionError(
            "workflow_definition_unavailable",
            "流程定义校验核心不可用",
            status_code=503,
        ) from None
    # ci47: extra/secret keys in the core outcome are cleaned,
    # not a 503 -- workflow-check-i made the payload judgement
    # reject sensitive keys outright, which turned the
    # definition-check contract (whitelist drops api_key /
    # space_id, variables cleaning drops secret keys, identity
    # overwritten below) into workflow_definition_unavailable.
    # Strip only non-whitelist top keys and clean variables;
    # every whitelisted field shape still goes to the core
    # judgement untouched (enabled="false" / container name
    # still fail closed).
    if type(outcome) is dict and \
            type(outcome.get("definition")) is dict:
        from src.common.definition_value import _DEFINITION_KEYS
        raw_definition = outcome["definition"]
        stripped = {key: value for key, value
                    in raw_definition.items()
                    if key in _DEFINITION_KEYS}
        if type(stripped.get("variables")) is dict:
            stripped["variables"] = clean_definition_outcome(
                {"variables": stripped["variables"]},
                owner, creator)["variables"]
        outcome = {"definition": stripped}
    definition = workflow_core_definition_or_none(outcome)
    if definition is None:
        raise DefinitionError(
            "workflow_definition_unavailable",
            "流程定义校验核心返回了无效结果",
            status_code=503,
        )
    return clean_definition_outcome(definition, owner, creator)


# ── 图查询辅助 ───────────────────────────────────────────────


def _graph_rows(definition: Any, key: str) -> List[Dict[str, Any]]:
    # Stored/direct definitions may carry garbage shapes; graph
    # helpers read empty instead of crashing the run thread.
    # Exact containers only: evil subclass hooks never run.
    if type(definition) is not dict:
        return []
    rows = definition.get(key)
    if type(rows) is not list:
        return []
    return [row for row in rows[:400] if type(row) is dict]


def node_by_id(definition: Dict[str, Any], node_id: str) -> Optional[Dict[str, Any]]:
    judged = workflow_id_or_none(node_id)
    if not judged:
        return None
    for node in _graph_rows(definition, "nodes"):
        if workflow_id_or_none(node.get("id")) == judged:
            return node
    return None


def outgoing_edges(definition: Dict[str, Any], node_id: str) -> List[Dict[str, Any]]:
    judged = workflow_id_or_none(node_id)
    if not judged:
        return []
    return [edge for edge in _graph_rows(definition, "edges")
            if workflow_id_or_none(edge.get("from")) == judged]


def incoming_edges(definition: Dict[str, Any], node_id: str) -> List[Dict[str, Any]]:
    judged = workflow_id_or_none(node_id)
    if not judged:
        return []
    return [edge for edge in _graph_rows(definition, "edges")
            if workflow_id_or_none(edge.get("to")) == judged]


def start_node_id(definition: Dict[str, Any]) -> str:
    for node in _graph_rows(definition, "nodes"):
        if workflow_shadow_word(node.get("type")) == "start":
            node_id = workflow_id_or_none(node.get("id"))
            if node_id:
                return node_id
    raise DefinitionError("invalid_definition", "流程缺少 start 节点")


def resolve_field(context: Dict[str, Any], field: str) -> Any:
    """按点号路径取值（``steps.approve.outcome`` / ``input.topic``）。

    取不到返回 ``None`` —— 条件判定按"不成立"处理，绝不默认成成功。
    """
    # 遍历唯一权威 src.common.dot_path（jsonpointer）：空段跳过、
    # list/tuple 索引只认 RFC 6901 规范形，取不到按不成立处理。
    value = resolve_dot_path(
        context, str(field or ""), allow_sequence=True, skip_empty=True
    )
    return None if value is MISSING else value


def evaluate_condition(condition: Optional[Dict[str, Any]], context: Dict[str, Any]) -> bool:
    """判定一条连线条件；无条件 / 判定不了都按"不选"处理（由调用方兜底）。"""
    if type(condition) is not dict or not condition \
            or type(context) is not dict:
        return False
    field = condition.get("field")
    judged_field = workflow_label_or_none(field) \
        if type(field) is str else None
    if judged_field is None:
        return False
    # A recognisable shadow field spelling reads its true path;
    # dot-path traversal itself stays with dot_path authority.
    actual = resolve_field(context, judged_field)
    expected = condition.get("value")
    raw_op = condition.get("op")
    op = workflow_shadow_word(raw_op) if raw_op is not None else "eq"
    if not op:
        op = "eq"
    if op == "eq":
        return workflow_condition_eq(actual, expected)
    if op == "ne":
        return not workflow_condition_eq(actual, expected)
    if op == "in":
        return workflow_condition_in(actual, expected)
    if op == "contains":
        return workflow_condition_contains(actual, expected)
    if op == "truthy":
        return workflow_condition_truthy(actual)
    if op == "falsy":
        return not workflow_condition_truthy(actual)
    return False


# ── 内置模板 ─────────────────────────────────────────────────


def builtin_submit_approve_execute_archive() -> Dict[str, Any]:
    """Boss 的标准流程：提交 → 审批 → 执行 → 归档。"""
    return {
        "schema_version": SCHEMA_VERSION,
        "name": "提交 → 审批 → 执行 → 归档",
        "description": "提交一件事，人工审批通过后由 AI 员工执行，结果归档备查。",
        "enabled": True,
        "variables": {"topic": "", "instruction": ""},
        "nodes": [
            {
                "id": "start",
                "type": "start",
                "name": "提交",
                "config": {},
                "position": {"x": 60, "y": 120},
            },
            {
                "id": "approve",
                "type": "approval",
                "name": "人工审批",
                "config": {
                    "title": "审批本次执行申请",
                    "operation": "提交并执行一个 AI 目标",
                    "reason": "执行前需要人工确认范围与影响。",
                    "approvers": [],
                    "timeout_seconds": 3600,
                    "on_timeout": "reject",
                },
                "position": {"x": 260, "y": 120},
            },
            {
                "id": "execute",
                "type": "agent",
                "name": "Agent 执行",
                "config": {
                    "instruction": "{{input.instruction}}",
                    "employee_name": "",
                    "scope": "L1",
                    "project_id": "",
                    "wait": True,
                    "timeout_seconds": 900,
                    "retry": {"max_attempts": 1, "backoff_seconds": 0},
                },
                "position": {"x": 460, "y": 120},
            },
            {
                "id": "notify",
                "type": "notify",
                "name": "通知",
                "config": {
                    "message": "流程「{{definition.name}}」执行完成",
                    "level": "info",
                    "channel": "event",
                },
                "position": {"x": 660, "y": 120},
            },
            {
                "id": "archive",
                "type": "archive",
                "name": "归档",
                "config": {"note": "结果与执行记录一并归档"},
                "position": {"x": 860, "y": 120},
            },
            {
                "id": "end",
                "type": "end",
                "name": "结束",
                "config": {},
                "position": {"x": 1060, "y": 120},
            },
        ],
        "edges": [
            {"id": "e1", "from": "start", "to": "approve", "condition": None},
            {"id": "e2", "from": "approve", "to": "execute", "condition": None},
            {"id": "e3", "from": "execute", "to": "notify", "condition": None},
            {"id": "e4", "from": "notify", "to": "archive", "condition": None},
            {"id": "e5", "from": "archive", "to": "end", "condition": None},
        ],
        "triggers": [{"type": "manual"}],
    }
