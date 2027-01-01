"""
Tool Registry & Router — MASTER-SPEC Phase 9 / §40-41.

Bridges the Execution Kernel's ``capability_id``-based planning to *real* tool
execution. The Execution Kernel's ``ActionExecutor`` simulates capability calls
(``_simulate_capability``); this module supplies the missing piece — a registry
of concrete tools (each bound to a ``capability``) with a lifecycle, and a
router that maps a ``capability_id`` to an active tool and executes it.

Assembly: pass ``ToolRouter(registry).as_capability_executor()`` as the
``capability_executor`` of ``ActionExecutor`` to wire real execution; without it
the kernel keeps taking the simulated path.

§40 lifecycle: REGISTER -> VALIDATE -> APPROVE -> ACTIVE -> SUSPENDED -> REVOKED.
Only ACTIVE tools are executable.
"""

from __future__ import annotations
from src.common.hash_chain import sha256_text
from functools import partial

import contextvars
import json
import logging
import math
import os
import threading
import time
import uuid
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Callable, Dict, List, Mapping, Optional

from ..common.catalog_value import label_or_none as _identity_label_or_none
from ..common.tool_value import (
    tool_dependencies_or_none,
    tool_gate_true,
    tool_label_or_none,
    tool_reported_failure,
    tool_risk_or_none,
    tool_schema_copy,
    tool_sensitive_key_or_none,
    tool_sensitive_keys,
    tool_timeout_or_none,
)
from ..integrations.hermes.arg_coercion import coerce_tool_args
from ..kernels.execution import ActionResult
from .observability import observe
from .audit import audited

logger = logging.getLogger(__name__)

#: 工具执行默认超时（秒）。可用 ``JARVIS_TOOL_TIMEOUT_SECONDS`` 覆盖。
DEFAULT_TOOL_TIMEOUT_SECONDS = 30.0
#: 没有显式 ``audit_policy`` 的工具，执行审计落到这个动作名。
DEFAULT_TOOL_AUDIT_ACTION = "p9.tool.execute"
#: 注册表内置的**只读**权限白名单。写/执行类权限一律拒绝，直到注入
#: :class:`ToolRegistry` 的 ``permission_checker`` 明确放行（fail-closed）。
DEFAULT_ALLOWED_PERMISSIONS = frozenset({"workspace.read"})

#: 旧版 schema 的简写类型（``{"path": "str"}``）到 JSON Schema 类型的映射。
_LEGACY_TYPE_MAP = {
    "str": "string",
    "string": "string",
    "int": "integer",
    "integer": "integer",
    "float": "number",
    "number": "number",
    "bool": "boolean",
    "boolean": "boolean",
    "dict": "object",
    "object": "object",
    "list": "array",
    "array": "array",
    "any": None,
}

#: 审计参数摘要最多记录多少个字段；超出只记录字段数。
MAX_AUDIT_PARAM_KEYS = 32

#: 超时后最多等待执行线程多少秒再放弃观察（线程本身是 daemon，不会阻塞退出）。
_TIMEOUT_SLACK_SECONDS = 0.0


def tool_timeout_seconds() -> float:
    """读取全局工具执行超时（1–600 秒，非法值回落默认 30 秒）。"""
    raw = (os.environ.get("JARVIS_TOOL_TIMEOUT_SECONDS") or "").strip()
    try:
        value = float(raw) if raw else DEFAULT_TOOL_TIMEOUT_SECONDS
    except ValueError:
        value = DEFAULT_TOOL_TIMEOUT_SECONDS
    if not math.isfinite(value):
        value = DEFAULT_TOOL_TIMEOUT_SECONDS
    return max(1.0, min(600.0, value))


_sha256_text = partial(sha256_text, errors="replace")


def _param_digest(value: Any) -> Any:
    """参数摘要：标量记值，字符串/容器只记长度与 sha256（不写明文）。"""
    if isinstance(value, str):
        return {"type": "string", "len": len(value), "sha256": _sha256_text(value)}
    if isinstance(value, bool):
        return {"type": "boolean", "value": value}
    if isinstance(value, int):
        if abs(value) > 10 ** 18:
            return {"type": "int", "digits": len(str(abs(value)))}
        return {"type": "int", "value": value}
    if isinstance(value, float):
        if not math.isfinite(value):
            return {"type": "float", "value": None}
        return {"type": "float", "value": value}
    if isinstance(value, Mapping):
        try:
            payload = json.dumps(
                value, ensure_ascii=False, sort_keys=True, default=str)
        except (TypeError, ValueError, RecursionError):
            return {"type": "object", "keys": len(value)}
        return {"type": "object", "keys": len(value),
                "sha256": _sha256_text(payload)}
    if isinstance(value, (list, tuple, set, frozenset)):
        try:
            payload = json.dumps(
                list(value), ensure_ascii=False, sort_keys=True, default=str)
        except (TypeError, ValueError, RecursionError):
            return {"type": "array", "items": len(value)}
        return {"type": "array", "items": len(value),
                "sha256": _sha256_text(payload)}
    return {"type": type(value).__name__}


def _scrub_sensitive(text: str, inputs: Optional[Mapping[str, Any]],
                     sensitive_keys: Optional[Any]) -> str:
    """把敏感参数明文从错误/审计文本中抹掉（工具异常可能回显入参）。"""
    out = text if isinstance(text, str) else ""
    if isinstance(inputs, Mapping):
        sensitive = set(tool_sensitive_keys(sensitive_keys))
        for raw_key, value in inputs.items():
            # Shadow input keys match their canonical sensitive name
            # (tool-check-d); exact lookup missed them and leaked.
            if tool_sensitive_key_or_none(raw_key) in sensitive \
                    and isinstance(value, str) and value:
                out = out.replace(value, "••••••••")
    # Tool exceptions can echo secrets that never were inputs (upstream
    # API errors). Route I v4 found such text reaching ActionResult
    # verbatim; redact secret-shaped spans via the single authority in
    # src.common.redaction, only when its independent predicate fires so
    # benign error text stays verbatim.
    try:
        from src.common.redaction import contains_secret, redact_text
        if out and contains_secret(out):
            out = redact_text(out)
    except Exception:  # noqa: BLE001 - 脱敏不可用时不放大故障面
        pass
    return out


def _summarize_inputs(
    inputs: Optional[Mapping[str, Any]],
    sensitive_keys: Optional[Any] = None,
) -> Dict[str, Any]:
    if not isinstance(inputs, Mapping):
        return {}
    sensitive = set(tool_sensitive_keys(sensitive_keys))
    items = sorted(
        ((k, v) for k, v in inputs.items() if isinstance(k, str)),
        key=lambda item: item[0])
    # 敏感参数（保险库注入明文）只记 redacted：连 sha256 摘要都不记，
    # 弱口令摘要可离线爆破。
    summary = {
        k[:200]: ({"type": "string", "redacted": True}
                  if tool_sensitive_key_or_none(k) in sensitive
                  else _param_digest(v))
        for k, v in items[:MAX_AUDIT_PARAM_KEYS]
    }
    if len(items) > MAX_AUDIT_PARAM_KEYS:
        summary["_truncated_keys"] = len(items) - MAX_AUDIT_PARAM_KEYS
    return summary


def _current_correlation_id(explicit: Optional[str] = None) -> str:
    """复用调用链 correlation/trace id；没有则生成一个。"""
    judged = tool_label_or_none(explicit)
    if judged:
        return judged
    try:
        from .observability import TraceContext

        ctx = TraceContext.current()
        if tool_label_or_none(ctx.correlation_id):
            return ctx.correlation_id
        if tool_label_or_none(ctx.trace_id):
            return ctx.trace_id
    except Exception:  # pragma: no cover - 观测模块不可用时的降级
        pass
    return uuid.uuid4().hex


def normalize_tool_schema(schema: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """把两套历史 schema 归一成 JSON Schema。

    ``src/ai/tools_local.py`` 的历史格式是 ``{"path": "str"}``（字段→类型简写），
    ``src/ai/tools/kernel_tools.py`` 用的是标准 JSON Schema。注册表统一成后者，
    这样校验器、审计和未来的外部消费者只需要理解一种格式。
    """
    copied = tool_schema_copy(schema)
    if copied is None or not copied:
        return {"type": "object", "properties": {}}
    if "type" in copied or "properties" in copied or "required" in copied:
        return copied

    properties: Dict[str, Any] = {}
    for key, value in copied.items():
        name = tool_label_or_none(key)
        if name is None:
            continue
        if isinstance(value, str):
            spec: Dict[str, Any] = {}
            mapped = _LEGACY_TYPE_MAP.get(value.strip().lower(), None)
            if mapped:
                spec["type"] = mapped
            properties[name] = spec
        elif isinstance(value, Mapping):
            properties[name] = dict(value)
        else:
            properties[name] = {}
    return {"type": "object", "properties": properties}


def _type_matches(value: Any, expected: Any) -> bool:
    if not isinstance(expected, str):
        return False
    expected = _LEGACY_TYPE_MAP.get(expected.strip().lower(), expected)
    if expected is None:
        return True
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) \
            and math.isfinite(float(value))
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "object":
        return isinstance(value, Mapping)
    if expected == "array":
        return isinstance(value, (list, tuple))
    return False


def _constraint_errors(spec, value, key):
    """Enforce declared JSON-Schema constraints (route I v8).

    Real tool schemas declare bounds (kernel_tools query
    maxLength 2000, plugin_tools speed minimum 0.5 maximum 2.0)
    that were never checked, so out-of-bound agent arguments
    reached the tool fn. Invalid constraint declarations are
    schema errors (fail-closed), never silently ignored.
    """
    import re as _re

    errors = []

    def _num(name):
        raw = spec.get(name)
        if raw is None:
            return None
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) \
                or not math.isfinite(float(raw)):
            errors.append(f"工具参数定义不合法：{key} {name}")
            return None
        return float(raw)

    def _count(name):
        raw = spec.get(name)
        if raw is None:
            return None
        if isinstance(raw, bool) or not isinstance(raw, int) or raw < 0:
            errors.append(f"工具参数定义不合法：{key} {name}")
            return None
        return raw
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        lo, hi = _num("minimum"), _num("maximum")
        elo, ehi = _num("exclusiveMinimum"), _num("exclusiveMaximum")
        if lo is not None and value < lo:
            errors.append(f"参数 {key} 小于最小值 {spec['minimum']}")
        if hi is not None and value > hi:
            errors.append(f"参数 {key} 大于最大值 {spec['maximum']}")
        if elo is not None and value <= elo:
            errors.append(f"参数 {key} 必须大于 {spec['exclusiveMinimum']}")
        if ehi is not None and value >= ehi:
            errors.append(f"参数 {key} 必须小于 {spec['exclusiveMaximum']}")
        mult = _num("multipleOf")
        if mult is not None:
            if mult == 0:
                errors.append(f"工具参数定义不合法：{key} multipleOf")
            elif not math.isclose(value / mult, round(value / mult),
                                  rel_tol=1e-9, abs_tol=1e-9):
                errors.append(f"参数 {key} 必须是 {spec['multipleOf']} 的倍数")
    if isinstance(value, str):
        lo, hi = _count("minLength"), _count("maxLength")
        if lo is not None and len(value) < lo:
            errors.append(f"参数 {key} 长度不足 {lo}")
        if hi is not None and len(value) > hi:
            errors.append(f"参数 {key} 长度超过 {hi}")
        pattern = spec.get("pattern")
        if pattern is not None:
            from ..common.schema_value import catastrophic_pattern
            if not isinstance(pattern, str) or len(pattern) > 2000 \
                    or catastrophic_pattern(pattern):
                errors.append(f"工具参数定义不合法：{key} pattern")
            else:
                try:
                    matched = _re.search(pattern, value) is not None
                except _re.error:
                    errors.append(f"工具参数定义不合法：{key} pattern")
                else:
                    if not matched:
                        errors.append(f"参数 {key} 格式不符合要求")
    if isinstance(value, (list, tuple)):
        lo, hi = _count("minItems"), _count("maxItems")
        if lo is not None and len(value) < lo:
            errors.append(f"参数 {key} 至少需要 {lo} 项")
        if hi is not None and len(value) > hi:
            errors.append(f"参数 {key} 最多 {hi} 项")
        if spec.get("uniqueItems") is True:
            seen = []
            for item in value:
                marker = (type(item).__name__, repr(item))
                if marker in seen:
                    errors.append(f"参数 {key} 不允许重复项")
                    break
                seen.append(marker)
    return errors


def validate_tool_inputs(
    schema: Optional[Mapping[str, Any]], inputs: Any
) -> List[str]:
    """按 (已归一的) schema 校验入参，返回中文错误列表（空表示通过）。

    刻意**不**默认拒绝未知参数：智能体工具对别名字段（``key``/``text``）有
    防御性兼容，schema 未声明 ``additionalProperties=False`` 时保留该行为。
    """
    if not isinstance(inputs, Mapping):
        return ["参数必须是 JSON 对象（键值对）"]
    if any(not isinstance(k, str) for k in inputs):
        return ["参数名必须是文字"]
    if tool_schema_copy(schema) is None:
        return ["工具参数定义不合法"]

    schema = normalize_tool_schema(schema)
    errors: List[str] = []

    required = schema.get("required")
    if required is not None:
        if not isinstance(required, (list, tuple)) or any(
                tool_label_or_none(k) is None for k in required):
            errors.append("工具参数定义不合法：required")
            required = []
        for key in required:
            if key not in inputs or inputs.get(key) is None:
                errors.append(f"缺少必填参数 {key}")

    additional = schema.get("additionalProperties")
    if additional is not None and not isinstance(additional, bool):
        errors.append("工具参数定义不合法：additionalProperties")
        additional = False
    properties = schema.get("properties")
    if properties is not None and not isinstance(properties, Mapping):
        errors.append("工具参数定义不合法：properties")
        properties = {}
    if isinstance(properties, Mapping):
        for key, value in inputs.items():
            spec = properties.get(key)
            if spec is None and key not in properties:
                if additional is False:
                    errors.append(f"不支持参数 {key}")
                continue
            if not isinstance(spec, Mapping):
                errors.append(f"工具参数定义不合法：{key}")
                continue
            if value is None:
                continue
            expected = spec.get("type")
            if expected is not None:
                types = expected if isinstance(expected, (list, tuple)) \
                    else [expected]
                if not types or not any(
                        _type_matches(value, t) for t in types):
                    errors.append(
                        f"参数 {key} 类型错误：期望 {expected}，实际 {type(value).__name__}"
                    )
                    continue
            enum = spec.get("enum")
            if enum is not None:
                if not isinstance(enum, (list, tuple)):
                    errors.append(f"工具参数定义不合法：{key} enum")
                elif not any(value is item or (
                        type(value) is type(item) and value == item)
                        for item in enum):
                    errors.append(f"参数 {key} 取值不在允许范围")
            errors.extend(_constraint_errors(spec, value, key))
            # Nested object/array schemas must be enforced recursively
            # (route I par-03): a declared sub-schema that is never
            # checked lets wrong-typed nested values reach the tool fn.
            if isinstance(value, Mapping) and (
                    "properties" in spec or "required" in spec):
                for sub in validate_tool_inputs(spec, value):
                    errors.append(f"参数 {key}：{sub}")
            items = spec.get("items")
            if isinstance(value, (list, tuple)) and isinstance(
                    items, Mapping):
                for idx, item in enumerate(value):
                    if item is None:
                        continue
                    itype = items.get("type")
                    if itype is not None:
                        itypes = itype if isinstance(
                            itype, (list, tuple)) else [itype]
                        if not any(_type_matches(item, t) for t in itypes):
                            errors.append(
                                f"参数 {key}[{idx}] 类型错误：期望 {itype}，"
                                f"实际 {type(item).__name__}")
                            continue
                    errors.extend(_constraint_errors(
                        items, item, f"{key}[{idx}]"))
                    if isinstance(item, Mapping) and (
                            "properties" in items or "required" in items):
                        for sub in validate_tool_inputs(items, item):
                            errors.append(f"参数 {key}[{idx}]：{sub}")
    return errors


class ToolExecutionTimeout(Exception):
    """工具执行超过允许时间（执行线程被放弃等待，服务不随之挂死）。"""


class ToolExecutionBusy(Exception):
    """在途工具线程已达上限（挂死线程占槽），新调用快速拒绝不排队。"""


def _tool_max_in_flight() -> int:
    raw = (os.environ.get("JARVIS_TOOL_MAX_IN_FLIGHT") or "").strip()
    try:
        value = int(raw) if raw else 64
    except ValueError:
        value = 64
    return max(1, min(1024, value))


#: 在途工具线程上限（I/J v26）：超时只是放弃等待，挂死 fn 的 daemon
#: 线程仍活着；无上限时反复调用挂死工具无界泄漏线程（实测 8 次超时
#: 8 条挂死线程）。槽位由 worker 线程真正结束时释放，挂死即占槽，
#: 满槽新调用 fail-fast（busy），不排队、不再 spawn。
_TOOL_THREAD_SEMAPHORE = threading.BoundedSemaphore(
    _tool_max_in_flight())


def _acquire_tool_slot() -> bool:
    return _TOOL_THREAD_SEMAPHORE.acquire(blocking=False)


def _release_tool_slot() -> None:
    try:
        _TOOL_THREAD_SEMAPHORE.release()
    except ValueError:
        pass


def _run_tool_with_timeout(
    fn: Callable[..., Any], inputs: Dict[str, Any], timeout: float,
    *, _slot_held: bool = False,
) -> Any:
    """在独立 daemon 线程里执行工具，超时抛 :class:`ToolExecutionTimeout`。

    用裸线程而不是 ``ThreadPoolExecutor``：后者的 worker 不是 daemon，且
    ``atexit`` 会 join 所有 worker；一个卡在 Windows 设备名/命名管道上的工具
    会让进程退出也一起挂住。daemon 线程 + ``Event.wait`` 保证**调用方**按时
    返回，卡住的线程最多泄漏一个，不影响事件循环与进程退出。
    """
    if not _slot_held and not _acquire_tool_slot():
        raise ToolExecutionBusy(
            "工具执行线程已达上限（有工具挂死占槽），稍后再试")
    box: Dict[str, Any] = {}
    done = threading.Event()
    # contextvars 不会自动跨线程传播；copy_context 让工具内的"当前会话/主体"
    # 等上下文（如 system_status 的 status_fn）在 worker 线程里仍然可见。
    run_context = contextvars.copy_context()

    def _runner() -> None:
        try:
            box["output"] = run_context.run(lambda: fn(**inputs))
        except BaseException as exc:  # noqa: BLE001 - 原样交回调用线程
            box["error"] = exc
        finally:
            # 槽位只在 worker 真正结束时释放：超时放弃等待不释放，
            # 挂死线程继续占槽直到它自己结束。
            _release_tool_slot()
            done.set()

    thread = threading.Thread(
        target=_runner, daemon=True, name="jarvis-tool-exec"
    )
    try:
        thread.start()
    except BaseException:
        _release_tool_slot()
        raise
    if not done.wait(max(0.0, timeout) + _TIMEOUT_SLACK_SECONDS):
        raise ToolExecutionTimeout(
            f"工具执行超时（超过 {timeout:.1f} 秒），已放弃等待"
        )
    if "error" in box:
        raise box["error"]
    return box.get("output")


def _default_permission_check(principal: str, permission: str) -> bool:
    """注册表内置的保守权限判定：默认只放行只读观察权限。

    更细粒度的策略（按主体/审批单/策略引擎）应通过
    ``ToolRegistry(permission_checker=...)`` 注入；未注入时**写/执行类权限一律
    拒绝**（fail-closed），避免声明了 ``permission`` 却毫无作用的假象。
    """
    return permission in DEFAULT_ALLOWED_PERMISSIONS


class ToolStatus(Enum):
    """§40 tool lifecycle states."""
    REGISTERED = "registered"
    VALIDATED = "validated"
    APPROVED = "approved"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"


@dataclass
class Tool:
    """A concrete, callable tool (MASTER-SPEC §40 Tool)."""

    tool_id: str
    name: str
    version: str
    description: str
    capability: str  # capability_id this tool satisfies (Execution Kernel namespace)
    schema: Dict[str, Any]  # input parameter schema
    fn: Callable[..., Any]  # real execution function
    risk: str = "LOW"
    permission: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    sandbox_policy: Optional[str] = None
    health: str = "UNKNOWN"
    audit_policy: Optional[str] = None

    def __post_init__(self) -> None:
        # Shape judgement (tool-check): identity must be a bounded
        # label; garbage types raise instead of riding into the
        # registry as repr identities.  Empty name/description/
        # capability and fn=None stay constructible -- the lifecycle
        # validate() step is where incompleteness is refused.
        tool_id = tool_label_or_none(self.tool_id)
        if tool_id is None:
            raise ValueError("tool_id shape invalid")
        self.tool_id = tool_id
        for attr in ("name", "version", "capability"):
            value = getattr(self, attr)
            if not isinstance(value, str):
                raise ValueError(f"tool {attr} shape invalid")
            if value.strip():
                judged = tool_label_or_none(value)
                if judged is None:
                    raise ValueError(f"tool {attr} shape invalid")
                setattr(self, attr, judged)
            else:
                setattr(self, attr, "")
        if not isinstance(self.description, str):
            raise ValueError("tool description shape invalid")
        self.description = self.description.strip()[:4000]
        schema = tool_schema_copy(self.schema)
        if schema is None:
            raise ValueError("tool schema shape invalid")
        self.schema = normalize_tool_schema(schema)
        if self.fn is not None and not callable(self.fn):
            raise ValueError("tool fn shape invalid")
        risk = tool_risk_or_none(self.risk)
        if risk is None:
            raise ValueError("tool risk shape invalid")
        self.risk = risk
        if self.permission is not None:
            permission = tool_label_or_none(self.permission)
            if permission is None:
                raise ValueError("tool permission shape invalid")
            self.permission = permission
        dependencies = tool_dependencies_or_none(self.dependencies)
        if dependencies is None:
            raise ValueError("tool dependencies shape invalid")
        self.dependencies = dependencies
        for attr in ("sandbox_policy", "audit_policy"):
            value = getattr(self, attr)
            if value is not None:
                judged = tool_label_or_none(value)
                if judged is None:
                    raise ValueError(f"tool {attr} shape invalid")
                setattr(self, attr, judged)
        health = tool_label_or_none(self.health)
        if health is None:
            raise ValueError("tool health shape invalid")
        self.health = health


class ToolRegistry:
    """§40 registry enforcing the tool lifecycle."""

    def __init__(
        self,
        *,
        timeout_seconds: Optional[float] = None,
        permission_checker: Optional[Callable[[str, str], bool]] = None,
    ) -> None:
        self._tools: Dict[str, Tool] = {}
        self._status: Dict[str, ToolStatus] = {}
        if timeout_seconds is None:
            self.timeout_seconds = tool_timeout_seconds()
        else:
            judged_timeout = tool_timeout_or_none(timeout_seconds)
            if judged_timeout is None:
                raise ValueError("tool timeout shape invalid")
            self.timeout_seconds = judged_timeout
        if permission_checker is not None and not callable(permission_checker):
            raise ValueError("permission_checker shape invalid")
        self._permission_checker = permission_checker or _default_permission_check

    # -------------------------------------------------------------- lifecycle
    @observe("tool_registry.register")
    @audited("p9.tool.register", module="src.ai.tool_registry")
    def register(self, tool: Tool) -> str:
        if not isinstance(tool, Tool):
            raise ValueError("tool shape invalid")
        # Judged copy: the caller's object stays a live alias it could
        # mutate (fn/permission) after approval; the registry only
        # ever executes its own copy.  Re-registering refreshes the
        # definition and resets lifecycle to REGISTERED (re-approve).
        tool = replace(tool)
        # 统一 schema 格式（旧版 ``{"path": "str"}`` → JSON Schema），并检测
        # 能力名冲突：同能力多工具会让路由结果依赖注册顺序，这里至少留痕。
        if tool.tool_id in self._tools:
            logger.warning(
                "工具 %s 被重复注册，旧定义将被覆盖（name=%s）",
                tool.tool_id, tool.name,
            )
        same_capability = [
            t.tool_id for t in self._tools.values()
            if t.capability == tool.capability and t.tool_id != tool.tool_id
        ]
        if same_capability:
            logger.warning(
                "能力 %s 已由工具 %s 提供，现在又注册 %s；路由将按 tool_id 排序取第一个",
                tool.capability, same_capability, tool.tool_id,
            )
        self._tools[tool.tool_id] = tool
        self._status[tool.tool_id] = ToolStatus.REGISTERED
        return tool.tool_id

    def validate(self, tool_id: str) -> bool:
        tool_id = tool_label_or_none(tool_id) or ""
        if self._status.get(tool_id) != ToolStatus.REGISTERED:
            return False
        tool = self._tools[tool_id]
        if not (tool.name and tool.description and tool.capability
                and callable(tool.fn)):
            return False
        try:
            replace(tool)
        except ValueError:
            return False
        self._status[tool_id] = ToolStatus.VALIDATED
        return True

    @audited("p9.tool.approve", module="src.ai.tool_registry")
    def approve(self, tool_id: str) -> bool:
        tool_id = tool_label_or_none(tool_id) or ""
        if self._status.get(tool_id) != ToolStatus.VALIDATED:
            return False
        self._status[tool_id] = ToolStatus.APPROVED
        return True

    @audited("p9.tool.activate", module="src.ai.tool_registry")
    def activate(self, tool_id: str) -> bool:
        tool_id = tool_label_or_none(tool_id) or ""
        if self._status.get(tool_id) != ToolStatus.APPROVED:
            return False
        self._status[tool_id] = ToolStatus.ACTIVE
        return True

    @audited("p9.tool.suspend", module="src.ai.tool_registry")
    def suspend(self, tool_id: str) -> bool:
        tool_id = tool_label_or_none(tool_id) or ""
        if tool_id not in self._tools:
            return False
        self._status[tool_id] = ToolStatus.SUSPENDED
        return True

    @audited("p9.tool.revoke", module="src.ai.tool_registry")
    def revoke(self, tool_id: str) -> bool:
        tool_id = tool_label_or_none(tool_id) or ""
        if tool_id not in self._tools:
            return False
        self._status[tool_id] = ToolStatus.REVOKED
        return True

    # ---------------------------------------------------------------- queries
    def get(self, tool_id: str) -> Optional[Tool]:
        tool = self._tools.get(tool_label_or_none(tool_id) or "")
        return replace(tool) if tool is not None else None

    def status(self, tool_id: str) -> Optional[ToolStatus]:
        return self._status.get(tool_label_or_none(tool_id) or "")

    def list_active_by_capability(self, capability: str) -> List[Tool]:
        judged = tool_label_or_none(capability)
        if judged is None:
            return []
        return [
            replace(t) for t in self._tools.values()
            if t.capability == judged
            and self._status.get(t.tool_id) is ToolStatus.ACTIVE
        ]

    # -------------------------------------------------------------- execution
    def _audit_execution(
        self,
        *,
        tool: Optional[Tool],
        tool_id: str,
        principal: str,
        correlation_id: str,
        outcome: str,
        reason: str = "",
        error_class: Optional[str] = None,
        duration_ms: float = 0.0,
        inputs: Optional[Mapping[str, Any]] = None,
        permission_checked: bool = False,
        permission_allowed: bool = True,
        sensitive_input_keys: Optional[Any] = None,
    ) -> None:
        """写一条工具执行审计；审计本身失败绝不影响工具结果。

        条目包含"谁（actor）/何时（log_event 自带 timestamp）/什么参数摘要
        （``params`` 只有类型、长度、sha256）/结果状态（outcome）/
        correlation_id"，失败调用同样留痕。
        """
        try:
            from .audit import emit
        except Exception:  # pragma: no cover - 审计模块不可用时的降级
            return
        action = (
            tool_label_or_none(tool.audit_policy)
            if tool is not None else None
        ) or DEFAULT_TOOL_AUDIT_ACTION
        details: Dict[str, Any] = {
            "tool_id": tool_id,
            "capability": tool.capability if tool is not None else None,
            "risk": tool.risk if tool is not None else None,
            "params": _summarize_inputs(inputs, sensitive_input_keys),
            "param_keys": sorted(
                k[:200] for k in (inputs or {}) if isinstance(k, str)
            )[:MAX_AUDIT_PARAM_KEYS],
            "error_class": error_class,
            "error_summary": _scrub_sensitive(
                reason or "", inputs, sensitive_input_keys)[:200],
            "duration_ms": round(duration_ms, 3)
            if isinstance(duration_ms, (int, float))
            and not isinstance(duration_ms, bool)
            and math.isfinite(float(duration_ms)) else 0.0,
            "permission": tool.permission if tool is not None else None,
            "permission_checked": permission_checked,
            "permission_allowed": permission_allowed,
        }
        try:
            emit(
                action,
                module="src.ai.tool_registry",
                outcome=outcome,
                reason=_scrub_sensitive(
                    reason or "", inputs, sensitive_input_keys)[:500],
                correlation_id=correlation_id,
                actor=principal,
                **details,
            )
        except Exception as exc:  # pragma: no cover - 审计链故障只记日志
            logger.warning("工具执行审计写入失败（tool=%s）：%s", tool_id, exc)

    @observe("tool_registry.execute")
    def execute(
        self,
        tool_id: str,
        inputs: Dict[str, Any],
        *,
        principal_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        sensitive_input_keys: Optional[Any] = None,
        pre_execute_hook: Optional[Callable[[], Any]] = None,
    ) -> ActionResult:
        """Execute a tool (only when ACTIVE). Returns an ``ActionResult``.

        执行路径现在真正消费 ``Tool.audit_policy`` / ``permission`` /
        ``schema``：每次调用（成功、失败、超时、越权、参数非法）都写一条审计；
        工具在独立 daemon 线程运行并受 ``timeout_seconds`` 约束，超时返回失败
        而不是让调用方（事件循环/生成器线程）挂住。

        ``pre_execute_hook`` 在全部执行前闸（存在/激活/开关/权限/
        schema）通过后、工具 fn 真正运行前调用一次：返回 None
        放行；返回 Mapping 错误结果（或抛异常）则 fn 不运行、
        按该结果失败返回。保险库 claim 的 finalize 挂在此处，
        闸拒绝时 hook 未触发、调用方 release 恢复批准不烧单。
        """
        started = time.perf_counter()
        principal = _identity_label_or_none(principal_id) or "unknown"
        cid = _current_correlation_id(correlation_id)
        sensitive_input_keys = tool_sensitive_keys(sensitive_input_keys)
        tool_id = tool_label_or_none(tool_id) or ""
        inputs_ok = isinstance(inputs, Mapping) and all(
            isinstance(k, str) for k in inputs)
        safe_inputs: Dict[str, Any] = dict(inputs) if inputs_ok else {}

        def elapsed() -> float:
            return (time.perf_counter() - started) * 1000.0

        tool = self._tools.get(tool_id)
        if tool is None:
            error = f"unknown tool {tool_id}"
            self._audit_execution(
                tool=None, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="failure", reason=error,
                error_class="UnknownTool", duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
            )
            return ActionResult(action_id=tool_id, success=False, error=error)

        if self._status.get(tool_id) is not ToolStatus.ACTIVE:
            error = f"tool {tool_id} is not active"
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="failure", reason=error,
                error_class="ToolNotActive", duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
            )
            return ActionResult(action_id=tool_id, success=False, error=error)

        if not inputs_ok:
            # Non-mapping inputs used to read {} and the tool ran
            # anyway; shape garbage never executes.
            error = "参数必须是 JSON 对象（键值对）"
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="failure", reason=error,
                error_class="SchemaValidationError", duration_ms=elapsed(),
                inputs={},
                sensitive_input_keys=sensitive_input_keys,
            )
            return ActionResult(
                action_id=tool_id, success=False, error=error,
                output={"success": False, "status": "invalid_args",
                        "error": error},
            )

        # Hermes 参数强制转换（core fusion 2026-12-19）：schema 引导修复
        # 模型发出的字符串型参数（"42"->42 等），只修无歧义项；聊天路径
        # 已在审批闸之前转换（批准所见=执行所用），此处幂等复核供非聊天
        # 调用方。转换不增删字段，权限/schema/enum 校验随后照常执行，
        # 审计记录的是转换后真正执行的入参。
        safe_inputs = coerce_tool_args(tool.schema, safe_inputs)

        # ---- 聊天工具开关（技能页 B 栏）：关了的工具执行层直接拒绝 ----
        # 注册闸（make_tools）只管“新会话看不到它”；已经拿到旧工具表的会话、
        # MCP 等旁路仍可能调到这里，执行闸是第二道。只拦分档表里登记在案的
        # 聊天工具 id——注册表里别处的同名/未知工具不受影响。函数内懒导入，
        # 避免 ai → gateway 的模块级循环。
        from src.gateway import chat_tool_settings as _chat_tool_settings

        if tool.tool_id in _chat_tool_settings.CHAT_TOOL_GRADES and (
            not _chat_tool_settings.is_chat_tool_enabled(tool.tool_id)
        ):
            error = (
                f"工具 {tool.name}（{tool.tool_id}）已经关了，"
                "在技能页打开后才能用"
            )
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="denied", reason=error,
                error_class="ChatToolDisabled", duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
            )
            return ActionResult(
                action_id=tool_id, success=False, error=error,
                output={"success": False, "status": "denied", "error": error},
            )

        # ---- 权限：声明的 permission 必须在执行路径被真正消费 ----
        permission_checked = False
        permission_allowed = True
        if tool.permission:
            permission_checked = True
            try:
                permission_allowed = tool_gate_true(
                    self._permission_checker(principal, tool.permission)
                )
            except Exception as exc:  # 判定器故障 → fail-closed
                logger.warning(
                    "工具 %s 权限判定器异常（permission=%s）：%s",
                    tool_id, tool.permission, exc,
                )
                permission_allowed = False
            if not permission_allowed:
                error = (
                    f"工具 {tool_id} 需要权限 {tool.permission}，"
                    f"主体 {principal} 未获授权"
                )
                self._audit_execution(
                    tool=tool, tool_id=tool_id, principal=principal,
                    correlation_id=cid, outcome="denied", reason=error,
                    error_class="PermissionDenied", duration_ms=elapsed(),
                    inputs=safe_inputs,
                    sensitive_input_keys=sensitive_input_keys,
                    permission_checked=True, permission_allowed=False,
                )
                return ActionResult(
                    action_id=tool_id, success=False, error=error,
                    output={"success": False, "status": "denied", "error": error},
                )

        # ---- schema 校验：拒绝参数类型/必填项错误，而不是等 fn 里 TypeError ----
        schema_errors = validate_tool_inputs(tool.schema, safe_inputs)
        if schema_errors:
            error = "参数校验失败：" + "；".join(schema_errors)
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="failure", reason=error,
                error_class="SchemaValidationError", duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
                permission_checked=permission_checked,
                permission_allowed=permission_allowed,
            )
            return ActionResult(
                action_id=tool_id, success=False, error=error,
                output={"success": False, "status": "invalid_args", "error": error},
            )

        # 先占执行槽再跑 pre_execute_hook：满槽 busy 必须在 hook
        # （保险库 finalize）之前拒绝，否则 claim 被烧而工具没跑；
        # hook 拒绝时释放槽位，hook 未触发语义不变。
        if not _acquire_tool_slot():
            error = "工具执行线程已达上限（有工具挂死占槽），稍后再试"
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="failure", reason=error,
                error_class="ToolExecutionBusy", duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
                permission_checked=permission_checked,
                permission_allowed=permission_allowed,
            )
            return ActionResult(
                action_id=tool_id, success=False, error=error,
                output={"success": False, "status": "busy",
                        "error": error, "retryable": True},
            )
        if pre_execute_hook is not None:
            try:
                if not callable(pre_execute_hook):
                    raise TypeError("pre_execute_hook shape invalid")
                hook_error = pre_execute_hook()
            except Exception as exc:  # noqa: BLE001 - hook 故障 fail-closed
                hook_error = {
                    "success": False, "status": "forbidden",
                    "error": _scrub_sensitive(
                        str(exc) or type(exc).__name__,
                        safe_inputs, sensitive_input_keys),
                    "code": "pre_execute_hook_failed",
                }
            if hook_error is not None:
                _release_tool_slot()
                error = str(
                    hook_error.get("error") or "执行前复核未通过") \
                    if isinstance(hook_error, Mapping) \
                    else "执行前复核未通过"
                error = _scrub_sensitive(
                    error, safe_inputs, sensitive_input_keys)
                output = dict(hook_error) \
                    if isinstance(hook_error, Mapping) else {
                        "success": False, "status": "forbidden",
                        "error": error}
                output["error"] = error
                self._audit_execution(
                    tool=tool, tool_id=tool_id, principal=principal,
                    correlation_id=cid, outcome="denied", reason=error,
                    error_class="PreExecuteHookRejected",
                    duration_ms=elapsed(), inputs=safe_inputs,
                    sensitive_input_keys=sensitive_input_keys,
                    permission_checked=permission_checked,
                    permission_allowed=permission_allowed,
                )
                return ActionResult(
                    action_id=tool_id, success=False, error=error,
                    output=output)
        try:
            output = _run_tool_with_timeout(
                tool.fn, safe_inputs, self.timeout_seconds,
                _slot_held=True,
            )
        except ToolExecutionTimeout as exc:
            error = _scrub_sensitive(
                f"{tool_id} {exc}", safe_inputs, sensitive_input_keys)
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="timeout", reason=error,
                error_class="ToolExecutionTimeout", duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
                permission_checked=permission_checked,
                permission_allowed=permission_allowed,
            )
            return ActionResult(
                action_id=tool_id, success=False, error=error,
                output={"success": False, "status": "timeout", "error": error},
            )
        except Exception as exc:  # noqa: BLE001 - surface as failed action
            error = _scrub_sensitive(
                str(exc) or type(exc).__name__,
                safe_inputs, sensitive_input_keys)
            # 结构化失败（code/retryable，如未连模型）必须原样带出：
            # 只剩 error 文本时内核会盲目重试并用「重试耗尽」覆盖
            # 真正原因。未连模型文案直达「连接模型」。
            code = tool_label_or_none(getattr(exc, "code", None)) or ""
            retryable = getattr(exc, "retryable", None)
            if code == "model_unavailable" and retryable is False \
                    and "连接模型" not in error:
                error = f"{error}请到「连接模型」添加供应商并选择模型后再重试。"
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="failure", reason=error,
                error_class=type(exc).__name__, duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
                permission_checked=permission_checked,
                permission_allowed=permission_allowed,
            )
            output: Dict[str, Any] = {
                "success": False, "status": "failed", "error": error}
            if code:
                output["code"] = code
            if isinstance(retryable, bool):
                output["retryable"] = retryable
            return ActionResult(
                action_id=tool_id, success=False, error=error,
                output=output)
        # In-band rejection: several tools (notably ``python_compute`` and
        # ``file_write``) report a refusal by RETURNING
        # ``{"success": False, "status": "rejected", "error": ...}`` instead of
        # raising. Wrapping that in ``ActionResult(success=True)`` is a silent
        # success: the tool explicitly said it refused, yet the registry would
        # record a successful action and only a downstream verifier would
        # happen to notice. Propagate the tool's own verdict honestly so the
        # failure cannot be mistaken for success.
        #
        # Conservative: only an explicit ``False`` counts (not any falsy value),
        # so a tool that merely omits ``success`` is still treated as success.
        if sensitive_input_keys:
            from .vault_runtime import scrub_secrets

            _sensitive = set(sensitive_input_keys)
            _secret_values = [
                v for k, v in safe_inputs.items()
                if tool_sensitive_key_or_none(k) in _sensitive
                and isinstance(v, str) and v
            ]
            output = scrub_secrets(output, _secret_values)
        if tool_reported_failure(output):
            raw_reason = output.get("error") or output.get("status") \
                or "tool reported failure"
            reason = raw_reason if isinstance(raw_reason, str) \
                else "tool reported failure"
            if tool_label_or_none(output.get("code")) == "model_unavailable" \
                    and output.get("retryable") is False \
                    and "连接模型" not in str(reason):
                reason = f"{reason}请到「连接模型」添加供应商并选择模型后再重试。"
                output = dict(output, error=reason)
            self._audit_execution(
                tool=tool, tool_id=tool_id, principal=principal,
                correlation_id=cid, outcome="failure", reason=str(reason),
                error_class="ToolReportedFailure", duration_ms=elapsed(),
                inputs=safe_inputs,
                sensitive_input_keys=sensitive_input_keys,
                permission_checked=permission_checked,
                permission_allowed=permission_allowed,
            )
            return ActionResult(action_id=tool_id, success=False,
                                error=str(reason), output=output)
        self._audit_execution(
            tool=tool, tool_id=tool_id, principal=principal,
            correlation_id=cid, outcome="success", reason="执行成功",
            duration_ms=elapsed(), inputs=safe_inputs,
            sensitive_input_keys=sensitive_input_keys,
            permission_checked=permission_checked,
            permission_allowed=permission_allowed,
        )
        return ActionResult(action_id=tool_id, success=True, output=output)


class ToolRouter:
    """Maps a ``capability_id`` to an active tool and executes it."""

    def __init__(self, registry: ToolRegistry) -> None:
        if not callable(getattr(registry, "list_active_by_capability", None)) \
                or not callable(getattr(registry, "execute", None)):
            raise ValueError("registry must be a tool registry")
        self.registry = registry

    def route(self, capability_id: str) -> Optional[Tool]:
        capability_id = tool_label_or_none(capability_id) or ""
        # 同能力多工具时不能依赖 dict 插入顺序（注册顺序会随加载顺序漂移），
        # 按 tool_id 排序取第一个，并在有歧义时留一条 warning。
        tools = sorted(
            self.registry.list_active_by_capability(capability_id),
            key=lambda t: t.tool_id,
        )
        if len(tools) > 1:
            logger.warning(
                "能力 %s 有 %d 个 ACTIVE 工具（%s），按 tool_id 取第一个 %s",
                capability_id, len(tools),
                [t.tool_id for t in tools], tools[0].tool_id,
            )
        return tools[0] if tools else None

    @observe("tool_router.execute")
    def execute(
        self,
        capability_id: str,
        inputs: Dict[str, Any],
        *,
        principal_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        space_id: Optional[str] = None,
    ) -> ActionResult:
        capability_id = tool_label_or_none(capability_id) or ""
        space_id = _identity_label_or_none(space_id)
        tool = self.route(capability_id)
        if tool is None:
            return ActionResult(
                action_id="", success=False,
                error=f"no active tool for capability {capability_id}")
        if not isinstance(inputs, Mapping) or any(
                not isinstance(k, str) for k in inputs):
            error = "参数必须是 JSON 对象（键值对）"
            return ActionResult(
                action_id=tool.tool_id, success=False, error=error,
                output={"success": False, "status": "invalid_args",
                        "error": error})
        # 保险库旁路（vault-bypass-claim）：本面直达注册表、不经
        # JarvisAssistant._execute_tool，vault_ref 须在此 claim
        # 解析——绑条目+Space 只认领不烧；注册表全部闸通过后、
        # fn 运行前 pre_execute_hook 复核锁/迁 Space 并 finalize；
        # 闸拒绝（权限/schema/开关/未激活）hook 未触发即 release
        # 恢复批准；finalize 后工具失败 at-most-once 不 release。
        # 未批暂停建审批不执行；flag 关原样透传。身份缺省
        # principal_id。
        from .vault_runtime import (
            complete_vault_claims,
            finalize_vault_execution,
            prepare_vault_execution_claimed,
            release_vault_claims,
            scrub_secrets,
        )

        vault_agent = _identity_label_or_none(agent_id) \
            if agent_id is not None \
            else (_identity_label_or_none(principal_id) or "")
        exec_inputs, secret_values, sensitive_keys, vault_error, \
            claim_ids = prepare_vault_execution_claimed(
                inputs,
                agent_id=vault_agent,
                space_id=space_id,
                tool_name=tool.name,
            )
        if vault_error is not None:
            return ActionResult(
                action_id=tool.tool_id, success=False,
                error=str(vault_error.get("error") or "保险库取用被拒绝"),
                output=vault_error,
            )
        # Space attribution: the trusted space_id argument / bound
        # runtime scope must reach the tool (python_compute's sandbox
        # gate reads inputs["space_id"]). It overwrites any
        # planner/model-supplied value; with no trusted or bound
        # Space the claim is stripped so unattributed execution
        # fails closed instead of trusting inputs.
        from .runtime_scope import resolve_space_id

        resolved_space = resolve_space_id(_identity_label_or_none(space_id))
        if isinstance(exec_inputs, dict):
            exec_inputs = dict(exec_inputs)
            if resolved_space:
                exec_inputs["space_id"] = resolved_space
            else:
                exec_inputs.pop("space_id", None)
        finalized = {"done": False}

        def _finalize_hook():
            error = finalize_vault_execution(
                claim_ids, agent_id=vault_agent, space_id=space_id)
            if error is None:
                finalized["done"] = True
            return error

        try:
            result = self.registry.execute(
                tool.tool_id, exec_inputs,
                principal_id=principal_id,
                correlation_id=correlation_id,
                sensitive_input_keys=sensitive_keys,
                pre_execute_hook=_finalize_hook if claim_ids else None,
            )
        except Exception:
            # 注册表 execute 本身抛错：已 finalize 的按
            # at-most-once complete，未 finalize 的 release 恢复。
            if finalized["done"]:
                complete_vault_claims(
                    claim_ids, agent_id=vault_agent)
            else:
                release_vault_claims(
                    claim_ids, agent_id=vault_agent,
                    reason="registry_execute_failed")
            raise
        if claim_ids:
            if finalized["done"]:
                complete_vault_claims(
                    claim_ids, agent_id=vault_agent)
            else:
                # 闸拒绝或 hook 复核失败（后者已 release，
                # 重复 release 无副作用）：批准恢复不烧单。
                release_vault_claims(
                    claim_ids, agent_id=vault_agent,
                    reason="tool_gate_rejected")
        if secret_values:
            # 注册表已按 sensitive_keys 脱 output/error，此处兜底：
            # 明文绝不经 ActionResult 回到执行内核/日志/审计。
            result.output = scrub_secrets(result.output, secret_values)
            if result.error:
                result.error = scrub_secrets(result.error, secret_values)
        return result

    def as_capability_executor(
        self,
        *,
        agent_id: Optional[str] = None,
        space_id: Optional[str] = None,
        principal_id: Optional[str] = None,
    ) -> Callable[..., Any]:
        """Return a ``CapabilityExecutor``-compatible closure for the kernel.

        Signature (ACTION-01)::

            run(capability_id, inputs, *, action_id: str | None = None) -> Any

        ``action_id`` 是执行层给出的**稳定幂等键**（同一次执行的所有重试都相同）。
        老执行器契约 ``run(capability_id, inputs)`` 依然成立：该参数是关键字参数
        且有默认值，旧调用方不会崩。把它放进返回包，便于工具/审计侧按同一个键
        去重外部副作用（发消息、调外部接口等不可重入操作）。

        The closure raises ``RuntimeError`` on a failed/unrouted tool so that the
        Execution Kernel's existing ``except Exception`` path turns it into a
        ``success=False`` action result.
        """
        agent_id_bound = agent_id
        space_id_bound = space_id
        principal_id_bound = principal_id

        def run(
            capability_id: str,
            inputs: Dict[str, Any],
            *,
            action_id: Optional[str] = None,
            agent_id: Optional[str] = None,
            space_id: Optional[str] = None,
            principal_id: Optional[str] = None,
        ) -> Any:
            judged_action_id = tool_label_or_none(action_id)
            # 身份：单次调用覆盖 > 闭包绑定 > principal_id 缺省。
            # vault 未批时 execute 返回 awaiting_approval 结果，
            # 此处以带审批单号的 RuntimeError 暂停（内核记失败
            # action，批准后重试同一调用即可），明文不进异常。
            result = self.execute(
                capability_id, inputs,
                principal_id=principal_id
                if principal_id is not None else principal_id_bound,
                agent_id=agent_id if agent_id is not None else agent_id_bound,
                space_id=space_id if space_id is not None else space_id_bound,
            )
            if not result.success:
                output = result.output if isinstance(
                    result.output, Mapping) else {}
                if output.get("status") == "awaiting_approval":
                    raise RuntimeError(
                        f"{result.error}"
                        f"（approval_request_id="
                        f"{output.get('approval_request_id')}）")
                if output.get("code") or isinstance(
                        output.get("retryable"), bool):
                    # 明确失败结构化直达内核（code/retryable 不丢）：
                    # 抛 RuntimeError 只剩文本，内核既不知道不可
                    # 重试、也无法把原因原样上屏。明确失败回包后
                    # 内核按 success=False 结算并释放幂等占坑。
                    envelope = dict(output)
                    envelope["success"] = False
                    envelope.setdefault("error", result.error)
                    if judged_action_id:
                        envelope.setdefault("action_id", judged_action_id)
                    return envelope
                raise RuntimeError(result.error)
            # 统一返回包：执行引擎按 ``success`` 判定成败，裸 dict 会被 fail-closed
            # 判成 "unconfirmed"。这里补上 success，同时保留工具原有字段。
            output = result.output
            if isinstance(output, Mapping):
                envelope = dict(output)
                envelope.setdefault("success", True)
            else:
                envelope = {"success": True, "data": output}
            if judged_action_id:
                # 显式字段，不塞进 inputs —— inputs 是业务参数，可能被工具覆盖。
                envelope.setdefault("action_id", judged_action_id)
            return envelope

        return run


def executable_capabilities(registry: ToolRegistry) -> Callable[[], set]:
    """Zero-arg provider of capabilities with an ACTIVE tool in ``registry``.

    Sole definition (moved from the deleted LCore bridge, backend-five
    batch 4): planner contract checks the same capability namespace the
    router routes by. Broken introspection returns empty rather than
    rejecting every goal; execution itself still fails closed.
    """
    def _provide() -> set:
        try:
            return {
                t.capability
                for t in registry._tools.values()
                if registry._status.get(t.tool_id) is ToolStatus.ACTIVE
                and tool_label_or_none(t.capability)
            }
        except Exception:  # noqa: BLE001
            return set()
    return _provide
