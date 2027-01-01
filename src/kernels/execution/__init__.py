"""Execution Kernel — Goal→Task→Plan→Action→Verify

The Execution Kernel orchestrates the full execution pipeline:
Goal → Task Decomposition → Execution Plan → Action → Verify.
Supports parallel execution, retries, checkpoints, and feedback loops.

依据 Definition Lock §112: Execution Kernel 必须能够
- Decompose natural language goals into structured tasks
- Create executable plans with dependencies
- Execute actions with retry/circuit breaker
- Verify outcomes against criteria
- Support checkpoints and rollback
- Emit events for traceability
"""
from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS
from src.kernels._base import Kernel, KernelLifecycle

from dataclasses import dataclass, field
from datetime import datetime
from src._time import utc_now
from src.common.json_codec import json_safe_inputs as _json_safe_inputs
from src.common.pool_bounds import bounded_workers
from src.common.retry_value import (
    count_or_zero as _retry_count_or_zero,
    max_retries_or_default as _max_retries_or_default,
    timeout_or_default as _timeout_or_default,
)
from src.common.executor_value import (
    MAX_DESCRIPTION as _MAX_DESCRIPTION,
    MAX_NAME as _MAX_NAME,
    MAX_TEXT as _MAX_TEXT,
    action_id_key as _action_id_key,
    action_shape_or_none as _action_shape_or_none,
    capability_in_list as _capability_in_list,
    capability_label_or_empty as _capability_label_or_empty,
    claimed_artifact as _claimed_artifact,
    claimed_artifacts as _claimed_artifacts,
    criteria_actual_or_empty as _criteria_actual_or_empty,
    merged_criteria_or_empty as _merged_criteria_or_empty,
    mismatch_detail as _mismatch_detail,
    plan_mode_or_default as _plan_mode_or_default,
    values_match as _values_match,
    attempt_or_zero as _attempt_or_zero,
    bounded_count_or_default as _bounded_count_or_default,
    artifact_path_or_none as _artifact_path_or_none,
    bounded_text_or_empty as _bounded_text_or_empty,
    callable_or_none as _callable_or_none,
    claim_verdict as _claim_verdict,
    clean_mapping_or_empty as _clean_mapping_or_empty,
    clean_value_or_none as _clean_value_or_none,
    datetime_or_none as _datetime_or_none,
    enum_or_default as _enum_or_default,
    error_code_or_none as _error_code_or_none,
    error_text_or_none as _error_text_or_none,
    executor_label_or_empty as _executor_label_or_empty,
    executor_label_or_none as _executor_label_or_none,
    finite_float_or_none as _finite_float_or_none,
    flag_or_false as _flag_or_false,
    inputs_or_none as _inputs_or_none,
    journal_or_none as _journal_or_none,
    judged_output_or_empty as _judged_output_or_empty,
    label_list_or_empty as _label_list_or_empty,
    label_set_or_empty as _label_set_or_empty,
    non_negative_int_or_zero as _non_negative_int_or_zero,
    optional_label_or_none as _optional_label_or_none,
    reconcile_output_status as _reconcile_output_status,
    redacted_text_or_empty as _redacted_text_or_empty,
    retryable_or_none as _retryable_or_none,
    scope_or_none as _scope_or_none,
    score_or_zero as _score_or_zero,
    success_verdict as _success_verdict,
    agent_pool_or_empty as _agent_pool_or_empty,
    intent_mentions as _intent_mentions,
    spec_fields_or_none as _spec_fields_or_none,
    task_name_or_none as _task_name_or_none,
    verb_negated as _verb_negated,
)
from enum import Enum
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple
import json
import uuid
import os
import re
import hashlib
import inspect
import logging
import threading
import time
import contextvars
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FuturesTimeout

# Import dependencies
from src.kernels.context import ContextKernel, ContextInput, ContextInputType, create_context_kernel
from src.kernels.capability import get_capability_registry, CapabilityScope, check_capability_scope
from src.kernels.event import get_event_bus, publish_event, EventScope, EventPriority
from src.kernels.resource import get_resource_manager, ResourceType, allocate_resource, release_resource
from src.kernels._crosscutting import kernel_action, kernel_action_correlation_id, task_attribution
from ._journal import (
    CheckpointCorruptError,
    CheckpointMissingError,
    ExecutionJournal,
    JournalEvent,
    new_execution_id,
)
__all__ = ["ContextInput", "ContextInputType", "get_resource_manager", "ResourceType", "allocate_resource", "release_resource", "JournalEvent", "new_execution_id"]

logger = logging.getLogger("jarvis.kernel.execution")

# Bounded admission for capability worker threads (I/J v54).
# ``ActionExecutor.execute`` runs the capability on a fresh
# one-worker pool and abandons the wait at ``timeout_seconds``;
# the worker thread itself keeps running.  Admission was
# unbounded, so repeated timeouts accumulated abandoned threads
# without limit (probe: 6 timed-out actions = 6 hung threads,
# growing linearly).  One process-wide slot count (shared across
# executor instances, so constructing more executors cannot
# multiply it): full fails fast retryable BEFORE the idempotency
# claim, so a busy rejection never burns the claim, and the slot
# is released only when the worker future truly ends, so a
# timeout cannot free it early.
_ACTION_SLOT_LOCK = threading.Lock()
_ACTION_INFLIGHT = 0


def _action_max_in_flight() -> int:
    raw = (os.environ.get("JARVIS_ACTION_MAX_IN_FLIGHT") or "").strip()
    try:
        value = int(raw) if raw else 64
    except ValueError:
        value = 64
    return max(1, min(1024, value))


def _try_acquire_action_slot():
    """Take one worker slot; return an idempotent release or None."""
    global _ACTION_INFLIGHT
    with _ACTION_SLOT_LOCK:
        if _action_max_in_flight() <= _ACTION_INFLIGHT:
            return None
        _ACTION_INFLIGHT += 1
    released = False

    def _release(_future=None) -> None:
        nonlocal released
        global _ACTION_INFLIGHT
        with _ACTION_SLOT_LOCK:
            if released:
                return
            released = True
            _ACTION_INFLIGHT = max(0, _ACTION_INFLIGHT - 1)

    return _release


#: 执行器接线错误（resolver 返回了非 callable，如员工名字符串）时，任务结果里
#: 只给人能照着做的提示；Python 异常原文只写日志，不写进用户可见的任务结果。

EXECUTOR_NOT_WIRED_MESSAGE = (
    "执行器没有接上，请联系管理员（执行器配置错误，详细异常已写入日志）"
)


def humanize_executor_error(error: Any) -> str:
    """把执行器抛出的异常/错误文本转成人能读懂的一句话。

    execution-check: containers/evil hooks never str()-ride (secret
    repr) into the user-visible result; text is bounded + redacted.
    """
    if isinstance(error, BaseException):
        try:
            raw = str(error)
        except Exception:
            return "未知错误"
    elif isinstance(error, str):
        raw = error
    else:
        return "未知错误"
    text = _redacted_text_or_empty(raw)
    if not text:
        return "未知错误"
    if "object is not callable" in text:
        return EXECUTOR_NOT_WIRED_MESSAGE
    return text


def _event_agent_id(goal: Any = None, task: Any = None,
                    action: Any = None) -> Optional[str]:
    """事件归属员工（吉祥物 13 状态生产者）：能确证才回，绝不猜。

    优先级：goal.metadata 的 avatar_agent_id（派活方确证的 bot.id）
    > action.avatar_agent_id > 真指派（agent_claimed）的
    assigned_agent。合成占位 id（agent_claimed=False）不算归属，
    回 None——适配层无归属丢弃计数，不冒充某位员工在干活。
    execution-check: only the true boolean True is a claim; metadata
    must be a real mapping; ids are bounded labels, never repr.
    """
    if goal is not None:
        metadata = getattr(goal, "metadata", None)
        if isinstance(metadata, dict):
            for key in ("avatar_agent_id", "agent_id"):
                label = _executor_label_or_none(metadata.get(key))
                if label:
                    return label
    if action is not None:
        label = _executor_label_or_none(
            getattr(action, "avatar_agent_id", None))
        if label:
            return label
        if _flag_or_false(getattr(action, "agent_claimed", False)):
            return _executor_label_or_none(
                getattr(action, "assigned_agent", None))
        return None
    if task is not None and _flag_or_false(
            getattr(task, "agent_claimed", False)):
        return _executor_label_or_none(
            getattr(task, "assigned_agent", None))
    return None


def _with_agent(data: Dict[str, Any], agent_id: Optional[str],
                run_id: Optional[str] = None) -> Dict[str, Any]:
    """给事件 data 补 agent_id/employee_id/run_id（有才补）。"""
    agent_label = _executor_label_or_none(agent_id)
    if agent_label:
        data["agent_id"] = agent_label
        data["employee_id"] = agent_label
    run_label = _executor_label_or_none(run_id)
    if run_label:
        data["run_id"] = run_label
    return data


def task_result_text(value: Any) -> Optional[str]:
    """把工具返回的结构化结果渲染成给人读的文本，而不是 Python repr。

    直接 ``str(dict)`` 会把 ``{'success': True, 'result': '...'}`` 原样贴到
    管家页面上，用户看到的是数据结构而不是答案（验收第 5 项明确禁止）。
    这里优先取业务字段，并把检索来源与抓取时间排成可点击的
    ``- 标题: URL`` 行，保证真实链接和时间戳不会淹没在 repr 里。
    execution-check: secret-named keys drop before rendering, source
    title/url are bounded labels, evil objects read None (never a
    crashing str() with secret in the message).
    """
    if value is None:
        return None
    if isinstance(value, str):
        return _bounded_text_or_empty(value, _MAX_TEXT)
    if isinstance(value, dict):
        cleaned = _clean_mapping_or_empty(value)
        text = ""
        for key in ("result", "summary", "text", "message", "output"):
            candidate = cleaned.get(key)
            if isinstance(candidate, str) and candidate.strip():
                text = candidate.strip()
                break
        if not text:
            try:
                text = json.dumps(cleaned, ensure_ascii=False)
            except (TypeError, ValueError):
                return None
        lines = [text]
        sources = cleaned.get("sources")
        if isinstance(sources, list):
            for source in sources[:8]:
                if not isinstance(source, dict):
                    continue
                url = _bounded_text_or_empty(source.get("url"), 2000).strip()
                if not url or any(ord(c) < 0x20 for c in url):
                    continue
                title = (_executor_label_or_none(source.get("title"))
                         or _executor_label_or_none(source.get("site"))
                         or "来源")
                lines.append(f"- {title}: {url}")
        fetched = _executor_label_or_none(cleaned.get("fetched_at"))
        if fetched:
            lines.append(f"抓取时间：{fetched}")
        replayed_from = _executor_label_or_none(cleaned.get("replayed_from"))
        if replayed_from:
            lines.append(
                f"（已复用首次执行结果 {replayed_from}，未重复执行副作用）"
            )
        return "\n".join(lines)[:_MAX_TEXT]
    if isinstance(value, (list, tuple)):
        cleaned = _clean_value_or_none(value)
        if cleaned is None:
            return None
        try:
            return json.dumps(cleaned, ensure_ascii=False)[:_MAX_TEXT]
        except (TypeError, ValueError):
            return None
    if isinstance(value, (int, float, bool)):
        return str(value)
    return None


# Seam for real capability execution. The Execution Kernel must not depend on
# the ai layer (strict layering: spec -> kernels -> ai -> gateway/console), so
# the actual executor is injected at assembly time by an upper layer.
#
# 执行器契约（ACTION-01 定稿，2026-11-08）
# ----------------------------------------
# 稳定幂等键必须到达真正产生副作用的那一层。此前 ``Action.id``（同一次执行的所有
# 重试都相同，例如 ``act-20a9c9d9767f-0``）只在 journal / 事件里成立，执行器根本
# 收不到 —— 下游工具不去重时，发消息、调外部接口这类副作用仍会被重放。
#
# 新签名（推荐，显式关键字参数，不塞进 ``inputs``，避免被业务字段覆盖）::
#
#    def executor(capability_id, inputs, *, action_id: str | None = None) -> Any: ...
#
# 旧签名 ``executor(capability_id, inputs)`` 继续可用：调用前会做签名内省，
# 老执行器不会因为多传一个关键字参数而 TypeError。
CapabilityExecutor = Callable[..., Any]

#: 天然幂等（重放安全）：重复执行得到同一结果，重试无需去重。
#: * ``file_write`` 同路径覆盖写、``python_compute`` 纯计算；
#: * ``file.read`` / ``file.list`` / ``memory.search`` / ``audit.query`` /
#:   ``system.status`` 是只读；
#: * ``preview_stop`` 对已停止的服务是 no-op。
REENTRANT_CAPABILITIES = frozenset({
    "file_write",
    "python_compute",
    "file.read",
    "file.list",
    "memory.search",
    "audit.query",
    "system.status",
    "preview_stop",
})

#: 硬副作用能力清单（显式白名单，按仓库里真实存在的 capability id 列出）。
#:
#: 判定标准是「重放会产生不可撤销的外部后果」，不是按名字猜：
#: * ``network_bus``       外发联网检索 / 调外部接口，并消耗模型额度；
#: * ``personal.write``    写用户可见的持久画像、称呼、待确认事实（后续行为随之改变）；
#: * ``multi_tier_memory`` 写持久记忆（污染长期上下文，且会被后续回答引用）；
#: * ``preview_start``     启动对外可见的预览服务/进程（占端口、对外暴露文件）；
#: * ``execution_pipeline`` 调模型生成，按量计费时产生真实外部成本。
#:
#: 这五个 id 都来自真实注册点：
#: ``src/kernels/capability/__init__.py``（前四个）与
#: ``src/ai/tools/kernel_tools.py``（``personal.write``）。
#:
#: 维护义务：新增「不可撤销外部后果」的能力时**必须**加进这里；否则在账本缺席的
#: 部署里它会被当作可安全重入而放行（见 :func:`capability_has_hard_side_effects`）。
HARD_SIDE_EFFECT_CAPABILITIES = frozenset({
    "network_bus",
    "personal.write",
    "multi_tier_memory",
    "preview_start",
    "execution_pipeline",
})

#: 历史名字，保留供文档/旧代码引用；语义等同硬副作用清单。
#: 注意：**去重判定**仍以 ``REENTRANT_CAPABILITIES`` 白名单为准 —— 名单之外
#: （含未知能力）一律不可重入，宁可多问一次人工，也不重放无法回滚的副作用。
NON_REENTRANT_CAPABILITIES = HARD_SIDE_EFFECT_CAPABILITIES


def capability_is_reentrant(capability_id: str) -> bool:
    """能力是否「天然幂等」——只有显式列入白名单的才算。

    execution-check-b: case-shadow spellings judge as the listed
    capability, same as fullwidth already did.
    """
    return _capability_in_list(capability_id, REENTRANT_CAPABILITIES)


def capability_has_hard_side_effects(capability_id: str) -> bool:
    """能力是否在**显式**硬副作用清单里（不在清单内 → 按可安全重入处理）。"""
    return _capability_in_list(
        capability_id, HARD_SIDE_EFFECT_CAPABILITIES)


def make_action_id(goal_id: str, task_name: str, attempt: int = 0) -> str:
    """跨进程稳定的 action id（= 幂等键）。

    task id 是 ``uuid4()[:8]``，每次重跑都会变，不能用作键；goal id + task name
    由拆解器/重试快照稳定保留。同一次执行的所有重试复用同一个 action id，
    这正是幂等账本能识别「重复投递」的前提。
    """
    # execution-check-b: length-prefixed judged parts -- separator
    # ambiguity and garbage-empty collapse shared one ledger key
    # across different tasks.
    digest = hashlib.sha1(
        _action_id_key(goal_id, task_name).encode("utf-8"),
        usedforsecurity=False,
    ).hexdigest()[:12]
    return f"act-{digest}-{_attempt_or_zero(attempt)}"


def executor_accepts_action_id(executor: Callable[..., Any]) -> bool:
    """执行器是否声明了 ``action_id`` 关键字参数（或 ``**kwargs``）。"""
    try:
        params = inspect.signature(executor).parameters
    except (TypeError, ValueError):
        # 内省失败（C 扩展、某些 callable）时按旧签名调用，保持兼容。
        return False
    if "action_id" in params:
        return True
    return any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())


def invoke_capability_executor(
    executor: Callable[..., Any],
    capability_id: str,
    inputs: Dict[str, Any],
    action_id: Optional[str] = None,
) -> Any:
    """按执行器声明的签名调用，新执行器拿到 action_id，老执行器不受影响。"""
    if executor_accepts_action_id(executor):
        return executor(capability_id, inputs, action_id=action_id)
    return executor(capability_id, inputs)


# 幂等去重能力的运行时可见性（ACTION-01 后续，2026-11-08）
# ---------------------------------------------------------
# 「journal 没注入就不去重」不能是静默的：用户看到一切正常，但不可重入动作
# （发消息、调外部接口、发邮件）在崩溃重试后仍可能产生第二次副作用。
#
# 采取的分档策略（刻意选定，不是默认）：
#  * **硬副作用能力**（``HARD_SIDE_EFFECT_CAPABILITIES``）→ **fail-closed**，
#    拒绝执行。理由：消息发出去、钱花出去、文件删掉之后无法撤销；只写一行
#    健康告警挡不住已经发生的外部后果。代价：没有接入 journal 的嵌入/库用法
#    跑不动这些能力，必须先装配 ``ExecutionJournal``（网关部署默认已装配）。
#  * **只读 / 明确可安全重入能力 / 名单外能力** → 不阻断执行，但留一条可被
#    健康/就绪面读取的 advisory（``blocks_readiness=False``），并在首次发生时
#    打一条中文告警。理由：这些能力重放不会产生额外外部后果，fail-closed 只会
#    让没接账本的部署连只读动作都跑不动，代价大于收益。
#  * journal 已接入但**写不进去**（磁盘只读/权限不足）→ **fail-closed**，
#    拒绝执行不可重入动作。理由：账本不可写时无法证明「这次只执行一次」，
#    执行下去就是拿外部副作用赌磁盘，代价比拒绝一次更高。
_DEDUPE_ADVISORY_LOCK = threading.Lock()
_DEDUPE_ADVISORIES: Dict[str, Dict[str, Any]] = {}

_DEDUPE_ADVISORY_TEXT: Dict[str, Dict[str, str]] = {
    "hard_side_effect_without_ledger": {
        "display_status": "硬副作用已拒绝（账本未接入）",
        "message": (
            "执行引擎没有接入幂等账本（journal），已拒绝执行硬副作用能力"
            "（network_bus 外发检索/调外部接口、personal.write 写用户画像、"
            "multi_tier_memory 写持久记忆、preview_start 启动外部可见服务、"
            "execution_pipeline 消耗模型额度）。这些动作重放会产生第二次不可撤销"
            "后果。解决方式：在装配执行引擎时注入 ExecutionJournal（构造参数 "
            "journal= 或 set_journal()），或通过网关部署运行（网关默认已接入账本）；"
            "只读与可安全重入能力不受影响。"
        ),
        "consequence": "硬副作用已被拒绝执行（fail-closed），没有产生副作用",
    },
    "ledger_missing_safe_replay": {
        "display_status": "幂等账本未接入（安全能力已放行）",
        "message": (
            "执行引擎没有接入幂等账本（journal）：当前只读/可安全重入能力的重复"
            "执行不会产生额外外部副作用，已放行；但硬副作用能力（外发、外部写、"
            "写持久记忆、启动外部可见服务、消耗额度）会被拒绝执行。解决方式：注入 "
            "ExecutionJournal，或通过网关部署运行（网关默认已接入账本）。"
        ),
        "consequence": "安全能力可重复执行；硬副作用能力会被拒绝，不会产生副作用",
    },
    "journal_write_failed": {
        "display_status": "幂等账本不可写",
        "message": (
            "幂等账本写入失败（磁盘只读或权限不足）：不可重入动作已被拒绝执行，"
            "避免重复副作用；请修复 journal 写入权限后重试。"
        ),
        "consequence": "不可重入动作已拒绝执行（fail-closed），没有重复副作用",
    },
}


def _record_dedupe_advisory(code: str, capability_id: str = "") -> Dict[str, Any]:
    """记录一条幂等去重告警；同一 code 只告警一次，occurrences 持续累加。"""
    texts = (_DEDUPE_ADVISORY_TEXT.get(code)
             if isinstance(code, str) else None)
    if texts is None:
        return {}
    capability_id = _capability_label_or_empty(capability_id)
    now = utc_now().isoformat()
    with _DEDUPE_ADVISORY_LOCK:
        item = _DEDUPE_ADVISORIES.get(code)
        first = item is None
        if item is None:
            item = {
                "code": code,
                "status": "degraded",
                "advisory": True,
                "blocks_readiness": False,
                "display_name": "幂等去重",
                "display_status": texts["display_status"],
                "user_message": texts["message"],
                "consequence": texts["consequence"],
                "capability": capability_id,
                "capabilities": [capability_id] if capability_id else [],
                "occurrences": 1,
                "first_seen_at": now,
                "last_seen_at": now,
            }
            _DEDUPE_ADVISORIES[code] = item
        else:
            item["occurrences"] = _non_negative_int_or_zero(
                item.get("occurrences")) + 1
            item["last_seen_at"] = now
            if capability_id and not item.get("capability"):
                item["capability"] = capability_id
            if capability_id:
                caps = item.get("capabilities")
                if not isinstance(caps, list):
                    caps = item["capabilities"] = []
                if capability_id not in caps and len(caps) < 128:
                    caps.append(capability_id)
    if first:
        logger.warning(
            "evt=idempotency_dedupe_unavailable code=%s capability=%s consequence=%s",
            code,
            capability_id or "-",
            texts["consequence"],
        )
    return dict(_DEDUPE_ADVISORIES[code])


@dataclass(frozen=True)
class LedgerGateDecision:
    """账本闸门判定结果（执行内核与 L-Core 直路由共用）。

    ``ActionExecutor``（经 ``ExecutionEngine``，直接
    ``ToolRouter.execute``）都必须在**真正产生副作用之前**调用
    :func:`evaluate_ledger_gate`，避免两条路径的判定分叉：一条拒绝、另一条放行。
    """

    allowed: bool
    advisory_code: str = ""
    status: str = ""
    error: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "allowed", _flag_or_false(self.allowed))
        object.__setattr__(
            self, "advisory_code",
            _executor_label_or_empty(self.advisory_code))
        object.__setattr__(
            self, "status", _executor_label_or_empty(self.status))
        object.__setattr__(
            self, "error", _redacted_text_or_empty(self.error))


def _hard_side_effect_refusal_error(capability_id: str) -> str:
    """账本缺席时拒绝硬副作用的中文原因（含解决办法，用户可直接照做）。"""
    return (
        "执行引擎没有接入幂等账本（journal），已拒绝执行硬副作用能力"
        f"「{_capability_label_or_empty(capability_id)}」"
        "（外发/外部写/写持久记忆/启动外部可见服务/"
        "消耗额度），避免重复产生不可撤销后果；解决方式：为执行引擎注入 "
        "ExecutionJournal（构造参数 journal= 或 set_journal()），"
        "或通过网关部署运行（网关默认已接入账本）；"
        "只读与可安全重入能力不受影响"
    )


def evaluate_ledger_gate(
    capability_id: str, *, journal_available: bool
) -> LedgerGateDecision:
    """执行前判定：没有账本时，硬副作用拒绝，其余放行并留 advisory。

    判定依据只有两份显式清单：``HARD_SIDE_EFFECT_CAPABILITIES``（拒绝）与
    ``REENTRANT_CAPABILITIES``（天然幂等，放行）；名单外能力默认按可安全重入，
    因此这里只看「是否在硬副作用清单里」。

    返回值只描述闸门决策，不构造 ``ActionResult``：执行内核与 L-Core 各自用
    自己的结果类型承载 ``status`` / ``error``，判定逻辑保持单一来源。
    """
    # execution-check: only the true boolean True proves a ledger is
    # wired; "false"/1/containers must never allow a hard side effect.
    if _flag_or_false(journal_available):
        return LedgerGateDecision(allowed=True)
    capability_id = _capability_label_or_empty(capability_id)
    if capability_has_hard_side_effects(capability_id):
        _record_dedupe_advisory("hard_side_effect_without_ledger", capability_id)
        return LedgerGateDecision(
            allowed=False,
            advisory_code="hard_side_effect_without_ledger",
            status="idempotency_ledger_missing",
            error=_hard_side_effect_refusal_error(capability_id),
        )
    _record_dedupe_advisory("ledger_missing_safe_replay", capability_id)
    return LedgerGateDecision(
        allowed=True, advisory_code="ledger_missing_safe_replay"
    )


#: 占坑成功但结果没落账（崩溃/超时）时的用户可见文案。两处（执行内核与
#: L-Core 直路由）必须一致：这描述的是「副作用可能已经发生」，不能当作失败
#: 放行重试，也不能当作成功。
IDEMPOTENCY_UNKNOWN_MESSAGE = (
    "该动作已执行过但结果未落账（结果未知），已停止重复执行；"
    "请人工确认后再决定是否重试"
)


def ledger_unavailable_error(capability_id: str) -> str:
    """账本存在但写不进去时的中文原因（与「没有账本」区分成因）。"""
    return (
        "幂等账本不可写（磁盘只读或权限不足），已拒绝执行不可重入动作"
        f"「{_capability_label_or_empty(capability_id)}」，"
        "避免重复副作用；请修复 journal 写入权限后重试"
    )


def replay_from_journal(
    journal: ExecutionJournal, idem_key: str
) -> Tuple[Optional[Dict[str, Any]], bool]:
    """读取已占坑动作的首次结果，返回 ``(输出, 是否结果未知)``。

    调用方必须**先** ``claim_idempotency`` 且失败，才能调用本函数——否则会把
    「从未执行」误读成「结果未知」。判定逻辑只有这一份：执行内核与 L-Core
    直路由都从这里取，避免一条路径把「结果未知」当成功回放。
    """
    key = _executor_label_or_none(idem_key)
    if journal is None or key is None:
        return None, True

    def _settled() -> Tuple[Optional[Dict[str, Any]], bool]:
        try:
            prior = journal.idempotent_result(key)
        except Exception:
            return None, True
        if isinstance(prior, dict) and isinstance(
                dict.get(prior, "output"), dict):
            return _clean_mapping_or_empty(
                dict.get(prior, "output")), False
        if prior is not None:
            cleaned = _clean_value_or_none(prior)
            if cleaned is not None:
                return {"result": cleaned}, False
        return None, True

    output, unknown = _settled()
    if not unknown:
        return output, False
    # Concurrent double-resume (CI v76): the claim loser arrived
    # while the winner was still executing, read result-unknown
    # instantly, burned its retries before the winner settled,
    # and failed the task permanently although the effect landed
    # exactly once.  A FRESH claim means the owner is plausibly
    # alive: wait bounded for its result to land (or the claim
    # to be released on explicit failure, letting the caller's
    # retry re-claim).  A stale claim is a crashed owner: unknown
    # immediately, human confirmation, no added delay.
    claimed_at = None
    getter = getattr(journal, "idempotency_claimed_at", None)
    if callable(getter):
        try:
            claimed_at = getter(key)
        except Exception:
            claimed_at = None
    if type(claimed_at) is str:
        try:
            age = (utc_now() - datetime.fromisoformat(
                claimed_at)).total_seconds()
        except ValueError:
            age = None
        if age is not None and 0 <= age < 30.0:
            deadline = time.monotonic() + (30.0 - age)
            while time.monotonic() < deadline:
                time.sleep(0.1)
                output, unknown = _settled()
                if not unknown:
                    return output, False
                checker = getattr(
                    journal, "idempotency_claimed", None)
                if callable(checker):
                    try:
                        if not checker(key):
                            break
                    except Exception:
                        break
    return None, True


def settle_idempotency(
    journal: ExecutionJournal,
    idem_key: Optional[str],
    *,
    ok: bool,
    output: Any,
    raw: Any,
    timed_out: bool = False,
) -> None:
    """把副作用结果写进账本（或保留「结果未知」）。

    规则与执行内核完全一致：
    - 超时 → 不落结果也不释放（工具可能已经做完，保持占坑）；
    - 成功 → 写入首次结果，后续重复投递直接回放；
    - 工具**明确**说 ``success: False`` → 释放占坑，允许真重试；
    - 其余（缺 success / 非结构化 / 抛异常）→ 保留占坑。
    """
    key = _executor_label_or_none(idem_key)
    if journal is None or key is None:
        return
    if _flag_or_false(timed_out):
        return
    if _flag_or_false(ok):
        try:
            payload = (_clean_mapping_or_empty(output)
                       if isinstance(output, dict)
                       else {"result": _clean_value_or_none(output)})
            journal.remember_idempotent_result(key, output=payload)
        except Exception as exc:
            # 写失败（磁盘只读/权限不足）时结果没有落账：占坑仍在，后续重复
            # 投递会按"结果未知"回放而不会重跑，因此不重做副作用；但必须让人看见。
            _record_dedupe_advisory("journal_write_failed")
            logger.warning(
                "evt=idempotency_remember_failed action_id=%s error=%s",
                key,
                type(exc).__name__,
            )
        return
    if isinstance(raw, dict) and dict.get(raw, "success") is False:
        try:
            journal.release_idempotency(key)
        except Exception as exc:
            _record_dedupe_advisory("journal_write_failed")
            logger.warning(
                "evt=idempotency_release_failed action_id=%s error=%s",
                key,
                type(exc).__name__,
            )


def dedupe_advisories() -> List[Dict[str, Any]]:
    """幂等去重告警快照（供健康/就绪面展示；不改变执行语义）。"""
    with _DEDUPE_ADVISORY_LOCK:
        return [dict(item) for item in _DEDUPE_ADVISORIES.values()]


def reset_dedupe_advisories() -> None:
    """清空告警状态（仅测试/诊断使用）。"""
    with _DEDUPE_ADVISORY_LOCK:
        _DEDUPE_ADVISORIES.clear()


#: Opt-in switch for the **simulated** capability path.
#:
#: Why it exists (the real defect fixed here)
#: ----------------------------------------
#: Previously, when no ``capability_executor`` was injected, :meth:`ActionExecutor.execute`
#: fell through to ``_simulate_capability`` and returned ``status="simulated"`` while
#: marking the action **success**. So the production path (gateway -> AgentRuntime ->
#: ExecutionEngine) could report a goal as ``completed`` / ``SUCCESS`` without doing
#: anything. Reporting success while doing nothing is *worse* than failing, so an
#: unwired kernel must fail closed. The simulated path is retained for demo /
#: benchmark / unit tests, but only when this env var is explicitly set, and the
#: result still carries ``status="simulated"`` / ``simulated=True`` so it can never
#: be mistaken for a real execution.
SIMULATION_OPT_IN_ENV = "JARVIS_ALLOW_SIMULATED_EXECUTION"


def simulated_execution_enabled() -> bool:
    """Whether the simulated capability path has been explicitly opted in.

    Read from the environment on **every call** (not cached at import) so tests /
    demos can flip it for the duration of a single run.
    """
    from src.common.env_parse import truthy_in

    return truthy_in(os.environ.get(SIMULATION_OPT_IN_ENV) or "",
                     TRUTHY_WORDS)


class GoalCancelled(Exception):
    """Raised when a running goal is aborted via its stop flag.

    The AgentRuntime / gateway set a :class:`threading.Event` keyed by goal_id;
    the execution loop checks it between tasks (and before each retry) and raises
    this so the goal terminates cleanly as CANCELLED instead of running to
    completion. This is a real, cooperative cancellation -- never a silent
    success or a faked stop.
    """


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    #: The work ran and its side effects are real, but it was CLAIMED for an
    #: agent that could not be resolved -- so it is deliberately NOT recorded as
    #: an ordinary completed task. Added for ARM1: an ``assigned_agent`` that no
    #: registered agent answers to must not be able to silently read as
    #: "completed, performed by that agent". The bytes on disk are unchanged; the
    #: attribution is what is refused.
    #:
    #: DECISION (A) -- this status means "the work is complete; only the
    #: attribution could not be established". It must therefore be treated AS
    #: COMPLETED everywhere the question is "did the work finish?":
    #:   * the task stays in ``completed_tasks`` (so the goal still completes);
    #:   * its artifacts are still collected and reported;
    #:   * it is still counted as completed in summaries.
    #: Rejecting a false attribution must never be allowed to escalate into
    #: "real, finished work is reported as not done" -- that would be trading one
    #: false report for another. The attribution failure is carried separately
    #: (``result["agent_attribution"] == "unattributed"``) so it stays auditable.
    COMPLETED_UNATTRIBUTED = "completed_unattributed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


class PlanStatus(str, Enum):
    """Execution plan status."""
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class VerifyResult(str, Enum):
    """Verification outcome.

    ``UNVERIFIED`` is a first-class honesty state: it means "the action ran and
    reported success, but nothing here PROVES it". It is deliberately NOT
    ``SUCCESS``. Before this existed, a task with no verification criteria fell
    into a "no criteria -> assume success" branch that returned
    ``SUCCESS``/``1.0`` -- so an executor that simply claimed success without
    producing any artifact was graded as a fully verified pass. Absence of
    evidence was being reported as evidence of success.
    """
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    OFF_TRACK = "off_track"
    NEEDS_HUMAN = "needs_human"
    #: Action reported success but no independent evidence could confirm it.
    #: Score is 0.0 because nothing was proven; ``replan_required`` stays False
    #: because retrying an unverifiable-but-not-failed task is not obviously
    #: useful (and would risk a replan loop). It is UNPROVEN, not PROVEN.
    UNVERIFIED = "unverified"


@dataclass
class Goal:
    """Natural language execution goal."""
    id: str
    natural_language: str
    scope: str = "L1"
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        # execution-check: direct construction is a read surface too.
        self.id = _executor_label_or_empty(self.id)
        self.natural_language = _bounded_text_or_empty(
            self.natural_language, _MAX_TEXT)
        self.scope = _scope_or_none(self.scope) or "L0"
        self.metadata = _clean_mapping_or_empty(self.metadata)
        self.created_at = _datetime_or_none(self.created_at) or utc_now()
        self.correlation_id = _executor_label_or_empty(self.correlation_id)


@dataclass
class Task:
    """Decomposed task from goal."""
    id: str
    goal_id: str
    name: str
    description: str
    capability_id: str  # Required capability to execute
    capability_namespace: str = "kernel"
    capability_version: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)  # Task IDs that must complete first
    inputs: Dict[str, Any] = field(default_factory=dict)
    expected_outputs: Dict[str, Any] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    scope: str = "L1"
    max_retries: int = 3
    retry_count: int = 0
    #: 真实尝试次数（每次真执行 +1；retry_count 是失败后计数，
    #: 两者语义不同，任务卡 attempt_count 只认本字段）。
    attempt_count: int = 0
    #: 结构化失败分类（如 model_unavailable）；retryable=False 时
    #: 内核停重试、原因原样上屏，不被「重试耗尽」覆盖。
    error_code: Optional[str] = None
    retryable: Optional[bool] = None
    timeout_seconds: int = 300
    assigned_agent: Optional[str] = None
    #: True when ``assigned_agent`` names an agent the caller EXPLICITLY injected
    #: (a real claim about who performs this work), vs. a synthetic id the
    #: decomposer derived when no pool was supplied. Only explicit claims are
    #: fail-closed on: a dangling explicit id must not read as "that agent did
    #: it", whereas a synthetic placeholder makes no such claim.
    agent_claimed: bool = False
    result: Optional[Any] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        # retry-check: garbage retry shapes from snapshots/stock rows
        # must never reach the retry loop or the frontend as-is.
        # execution-check: the rest of the Task shape likewise --
        # bare-string dependencies are ONE dependency, garbage status
        # reads pending (never completed), "false" is not a claim.
        self.id = _executor_label_or_empty(self.id)
        self.goal_id = _executor_label_or_empty(self.goal_id)
        self.name = _bounded_text_or_empty(self.name, _MAX_NAME)
        self.description = _bounded_text_or_empty(
            self.description, _MAX_DESCRIPTION)
        self.capability_id = _executor_label_or_empty(self.capability_id)
        self.capability_namespace = (
            _executor_label_or_none(self.capability_namespace) or "kernel")
        version = _optional_label_or_none(self.capability_version)
        self.capability_version = version if version else None
        self.dependencies = _label_list_or_empty(self.dependencies)
        self.inputs = _inputs_or_none(self.inputs) or {}
        self.expected_outputs = _inputs_or_none(self.expected_outputs) or {}
        self.status = _enum_or_default(
            self.status, TaskStatus, TaskStatus.PENDING)
        self.scope = _scope_or_none(self.scope) or "L0"
        self.max_retries = _max_retries_or_default(self.max_retries)
        self.retry_count = _retry_count_or_zero(self.retry_count)
        self.attempt_count = _retry_count_or_zero(self.attempt_count)
        self.error_code = _error_code_or_none(self.error_code)
        self.retryable = _retryable_or_none(self.retryable)
        self.timeout_seconds = _timeout_or_default(self.timeout_seconds)
        assigned = _optional_label_or_none(self.assigned_agent)
        self.assigned_agent = assigned if assigned else None
        self.agent_claimed = _flag_or_false(self.agent_claimed)
        if isinstance(self.result, str):
            self.result = _bounded_text_or_empty(self.result, _MAX_TEXT)
        elif self.result is not None:
            self.result = _clean_value_or_none(self.result)
        error = _redacted_text_or_empty(self.error)
        self.error = error or None
        self.started_at = _datetime_or_none(self.started_at)
        self.completed_at = _datetime_or_none(self.completed_at)
        self.correlation_id = _executor_label_or_empty(self.correlation_id)


@dataclass
class ExecutionPlan:
    """Execution plan with ordered tasks."""
    id: str
    goal_id: str
    tasks: List[Task] = field(default_factory=list)
    status: PlanStatus = PlanStatus.DRAFT
    created_at: datetime = field(default_factory=utc_now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        # execution-check: garbage plan rows never ride; garbage
        # status reads draft, never completed.
        self.id = _executor_label_or_empty(self.id)
        self.goal_id = _executor_label_or_empty(self.goal_id)
        self.tasks = ([task for task in list(self.tasks)[:10000]
                       if isinstance(task, Task)]
                      if isinstance(self.tasks, (list, tuple)) else [])
        self.status = _enum_or_default(
            self.status, PlanStatus, PlanStatus.DRAFT)
        self.created_at = _datetime_or_none(self.created_at) or utc_now()
        self.started_at = _datetime_or_none(self.started_at)
        self.completed_at = _datetime_or_none(self.completed_at)
        self.correlation_id = _executor_label_or_empty(self.correlation_id)

    def get_ready_tasks(self, completed_task_ids: Set[str]) -> List[Task]:
        """Get tasks whose dependencies are all satisfied.

        execution-check: a bare string is ONE completed id, never a
        substring claim ("dep1x" does not satisfy dependency "dep1").
        """
        completed = _label_set_or_empty(completed_task_ids)
        ready = []
        tasks = self.tasks if isinstance(self.tasks, (list, tuple)) else []
        for task in tasks:
            if not isinstance(task, Task):
                continue
            if _enum_or_default(task.status, TaskStatus,
                                TaskStatus.PENDING) != TaskStatus.PENDING:
                continue
            dependencies = _label_list_or_empty(task.dependencies)
            if all(dep_id in completed for dep_id in dependencies):
                ready.append(task)
        return ready

    def get_task(self, task_id: str) -> Optional[Task]:
        label = _executor_label_or_none(task_id)
        if label is None:
            return None
        tasks = self.tasks if isinstance(self.tasks, (list, tuple)) else []
        for task in tasks:
            if isinstance(task, Task) and task.id == label:
                return task
        return None


@dataclass
class Action:
    """Executable action from a task."""
    id: str
    task_id: str
    capability_id: str
    capability_namespace: str
    inputs: Dict[str, Any]
    correlation_id: str
    scope: str
    timeout_seconds: int
    #: The agent this action is attributed to (ARM1). Optional with a default so
    #: every existing construction site keeps working unchanged. When set and the
    #: agent cannot be resolved to a real executor, the action still runs its
    #: capability -- but the task is recorded as UNATTRIBUTED rather than as
    #: work that agent performed.
    assigned_agent: Optional[str] = None
    #: Mirrors ``Task.agent_claimed``: True when ``assigned_agent`` is an
    #: EXPLICIT claim about who performs the work (vs. a synthetic placeholder).
    #: Defaults False so every existing Action construction site is unaffected.
    agent_claimed: bool = False
    #: 本次 action 所属的 execution id。幂等账本按 ``(execution_id, action_id)``
    #: 记账，让「同一次执行的所有重试」命中同一条记录。默认 None 表示未接入账本
    #: （旧构造点/无 journal 场景保持历史行为）。
    execution_id: Optional[str] = None
    #: 吉祥物状态归属 bot.id（派活方确证后由 goal.metadata 线程下来；
    #: 与 assigned_agent 执行身份分开，见 _event_agent_id）。
    avatar_agent_id: Optional[str] = None


@dataclass
class ActionResult:
    """Result of an action execution."""
    action_id: str
    success: bool
    output: Any = None
    error: Optional[str] = None
    duration_ms: int = 0
    retry_count: int = 0
    #: 结构化失败分类与可重试性（执行器回包 code/retryable 原样带出）。
    error_code: Optional[str] = None
    retryable: Optional[bool] = None
    #: True when the capability was cut off by ``timeout_seconds``. Timeouts are
    #: NOT retried: retrying a hung tool multiplies the wall-clock cost.
    timed_out: bool = False
    #: True when this result was served from the idempotency ledger because the
    #: same ``action_id`` already succeeded — the capability was NOT invoked
    #: again. ``output["replayed_from"]`` carries the original action id.
    replayed: bool = False

    def __post_init__(self) -> None:
        # Direct construction is a read surface too: a stored
        # ``success="false"`` must never bool()-read as success, and
        # container error/code shapes never repr-ride into results.
        self.action_id = _executor_label_or_empty(self.action_id)
        self.success = _flag_or_false(self.success)
        self.error = _error_text_or_none(self.error)
        self.error_code = _error_code_or_none(self.error_code)
        self.retryable = _retryable_or_none(self.retryable)
        self.timed_out = _flag_or_false(self.timed_out)
        self.replayed = _flag_or_false(self.replayed)
        self.duration_ms = _non_negative_int_or_zero(self.duration_ms)
        self.retry_count = _non_negative_int_or_zero(self.retry_count)


@dataclass
class VerificationResult:
    """Result of outcome verification."""
    task_id: str
    result: VerifyResult
    score: float = 0.0  # 0.0 - 1.0
    details: Dict[str, Any] = field(default_factory=dict)
    feedback: str = ""
    replan_required: bool = False
    escalation_required: bool = False

    def __post_init__(self) -> None:
        # execution-check: garbage verdict reads UNVERIFIED (never
        # success), NaN/999 scores never ride into summaries.
        self.task_id = _executor_label_or_empty(self.task_id)
        self.result = _enum_or_default(
            self.result, VerifyResult, VerifyResult.UNVERIFIED)
        self.score = _score_or_zero(self.score)
        self.details = _clean_mapping_or_empty(self.details)
        self.feedback = _redacted_text_or_empty(self.feedback)
        self.replan_required = _flag_or_false(self.replan_required)
        self.escalation_required = _flag_or_false(self.escalation_required)


@dataclass
class ExecutionContext:
    """Full execution context for a goal."""
    goal: Goal
    plan: ExecutionPlan
    context_kernel: ContextKernel
    completed_tasks: Set[str] = field(default_factory=set)
    failed_tasks: Set[str] = field(default_factory=set)
    task_results: Dict[str, ActionResult] = field(default_factory=dict)
    verification_results: Dict[str, VerificationResult] = field(default_factory=dict)
    checkpoints: List[Dict[str, Any]] = field(default_factory=list)
    # 本次执行的归属 id（= goal.id）。必须放在 ctx 里而不是引擎实例上：
    # 两个目标并发跑时，实例字段会被后启动的目标覆盖，先启动的目标后续
    # 事件就会写到别人的 execution_id 下（串号）。
    execution_id: Optional[str] = None
    #: 整条目标执行的墙钟预算（time.monotonic 截止点）；None = 未启用。
    deadline_monotonic: Optional[float] = None
    #: 跨所有任务累计的尝试次数上限，防止 8 任务 × 4 次重试无限放大。
    attempts_used: int = 0
    max_total_attempts: int = 16
    #: 显式单任务重试：这些任务即使 journal 里只有 task_started 也允许再跑。
    explicit_retry_names: Set[str] = field(default_factory=set)
    budget_lock: threading.Lock = field(
        default_factory=threading.Lock, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        # execution-check: bare strings are ONE id/name, garbage
        # counts/deadlines never widen the attempt budget.
        self.completed_tasks = _label_set_or_empty(self.completed_tasks)
        self.failed_tasks = _label_set_or_empty(self.failed_tasks)
        self.task_results = (
            {label: result for key, result in
             list(self.task_results.items())[:10000]
             if (label := _executor_label_or_none(key)) is not None
             and isinstance(result, ActionResult)}
            if isinstance(self.task_results, dict) else {})
        self.verification_results = (
            {label: result for key, result in
             list(self.verification_results.items())[:10000]
             if (label := _executor_label_or_none(key)) is not None
             and isinstance(result, VerificationResult)}
            if isinstance(self.verification_results, dict) else {})
        self.checkpoints = (
            [_clean_mapping_or_empty(item)
             for item in list(self.checkpoints)[:1000]
             if isinstance(item, dict)]
            if isinstance(self.checkpoints, (list, tuple)) else [])
        execution = _optional_label_or_none(self.execution_id)
        self.execution_id = execution if execution else None
        self.deadline_monotonic = _finite_float_or_none(
            self.deadline_monotonic)
        self.attempts_used = _bounded_count_or_default(
            self.attempts_used, 0, 0, 1000000)
        self.max_total_attempts = _bounded_count_or_default(
            self.max_total_attempts, 16, 1, 10000)
        self.explicit_retry_names = _label_set_or_empty(
            self.explicit_retry_names)
        if not isinstance(self.budget_lock, type(threading.Lock())):
            self.budget_lock = threading.Lock()


class GoalDecomposer:
    """Decomposes natural language goals into structured tasks."""

    # Explicit file-write phrasings the decomposer recognises. These are
    # *shapes*, not understanding: the goal must state a filename and (optionally)
    # the content, because downstream tools need tool-shaped inputs
    # (``path`` / ``content``), not a prose sentence. Anything that does not match
    # gets no file task at all -- inventing a path or content from prose would be
    # exactly the "reports success without knowing what to do" failure mode this
    # kernel must not have.
    _FILE_WRITE_A = re.compile(
        r"(?:create|write|save|make|generate)\s+(?:a\s+|an\s+)?(?:new\s+)?file\s+"
        r"(?:named|called|at|as)?\s*"
        r"(?P<path>[\w./\\-]+\.[A-Za-z0-9]+)"
        r"(?:\s*(?:containing|that\s+contains|with\s+content|with)\s*"
        r"(?:['\"](?P<quoted>.*?)['\"]|(?P<bare>.+)))?",
        re.IGNORECASE | re.DOTALL,
    )
    _FILE_WRITE_B = re.compile(
        r"(?:write|save)\s+['\"](?P<content>.*?)['\"]\s+"
        r"(?:to|into|in)\s+(?:the\s+)?(?:file\s+)?"
        r"(?P<path>[\w./\\-]+\.[A-Za-z0-9]+)",
        re.IGNORECASE | re.DOTALL,
    )

    def __init__(self, agent_ids: Optional[List[str]] = None):
        self.capability_registry = get_capability_registry()
        # Real agent ids (from the persisted Employee) injected by the gateway so
        # a goal's tasks are observably assigned to distinct real agents. When
        # unset (e.g. unit tests / headless), we fall back to synthetic ids.
        self.agent_ids = agent_ids

    @classmethod
    def _extract_file_write(cls, text: str) -> Optional[Dict[str, str]]:
        """Return ``{"path": ..., "content": ...}`` for an explicit file-write
        goal, else ``None`` (no file task is invented)."""
        # Execution-check-c: "never write a file named x.txt"
        # wrote the file -- a negated verb is not an instruction.
        m = cls._FILE_WRITE_B.search(text)
        if m and not _verb_negated(text, m.start()):
            return {"path": m.group("path"), "content": m.group("content")}
        m = cls._FILE_WRITE_A.search(text)
        if m and not _verb_negated(text, m.start()):
            content = m.group("quoted")
            if content is None:
                content = m.group("bare") or ""
            return {"path": m.group("path"), "content": content}
        return None

    #: Multi-word keywords, kept as phrases so word-boundary matching applies to
    #: the whole phrase rather than to each word independently.
    _MULTIWORD_KEYWORDS = ("run code",)

    #: An explicitly requested numeric/arithmetic computation, e.g.
    #: "calculate the sum of 2 and 3" / "compute 2+3" / "求 2*3 的值".
    #: Matched ONLY when the goal names a calculation AND carries an expression
    #: built from digits and arithmetic operators. Anything vaguer produces no
    #: compute task at all -- inventing an expression from prose would be the
    #: "reports success without knowing what to do" failure mode, and
    #: ``tools_local._resolve_code`` deliberately refuses to guess from prose
    #: too. Both sides must agree on that contract, so both refuse.
    _ARITH_EXPR = re.compile(
        r"(?P<expr>[-+]?\d+(?:\.\d+)?(?:\s*[-+*/%]\s*[-+]?\d+(?:\.\d+)?)+"
        r"|\(\s*[-+*/%\d.\s()]+\))"
    )
    #: "the sum of 2 and 3" / "sum 2 and 3" -- the most natural English phrasing
    #: for an arithmetic request, and one the operator-expression regex alone
    #: cannot see. Requires BOTH a number AND the word "and", so ordinary prose
    #: containing two unrelated numbers is not turned into an expression.
    _WORD_ARITH = re.compile(
        r"(?:sum|total|product|difference|plus|minus|times|divided\s+by|"
        r"divide|add(?:ition)?|multiply|subtract|averag\w+|"
        r"求和|总和|差|积|商|加|乘|减|除|平均|"
        r"加上|减去|乘以|除以)"
        r"[^0-9\-+*/%]{0,24}?"
        r"(?P<a>[-+]?\d+(?:\.\d+)?)"
        r"[^0-9\-+*/%]{0,12}?"
        r"(?:and|to|by|加|乘|减|除以|加上|减去|除)"
        r"\s*"
        r"(?P<b>[-+]?\d+(?:\.\d+)?)",
        re.IGNORECASE,
    )
    # 中文关键词不能用 \b 包住：Python 的 \b 只在 \w 与非 \w 之间成立，
    # 而中文字符本身就是 \w，"同时计算…" 里 "时/计" 之间没有边界，会导致
    # 整句中文夹带的算式被漏掉（多任务场景就踩过：算出了空结果）。
    _COMPUTE_REQUEST = re.compile(
        r"(?:\b(?:calculat\w*|comput\w*|evaluat\w+|sum|total|difference|product|"
        r"arithmetic|math\b|multiply|subtract|divide|averag\w+)\b|"
        r"计算|求和|差|积|商|算|数学)",
        re.IGNORECASE,
    )
    # Execution-check-c: "explain what python: means" ran
    # "means in a sentence" as code.  A directive is anchored
    # at the start / a sentence boundary / an explicit run
    # verb; prose mentioning the word is not a directive.
    _CODE_DIRECTIVE = re.compile(
        r"(?:^|[\n;。；]\s*|\b(?:run|execute)\s+)"
        r"(?:python|code)\s*:\s*(?P<code>.+)",
        re.IGNORECASE | re.DOTALL | re.MULTILINE,
    )

    @classmethod
    def _extract_compute(cls, text: str) -> Optional[Dict[str, Any]]:
        """Return ``{"expression": ...}`` or ``{"code": ...}`` for a compute goal.

        Two accepted shapes, in priority order:

        1. an explicit ``python:`` / ``code:`` directive -- passed through as
           ``code`` verbatim, exactly what ``tools_local._resolve_code`` wants;
        2. a stated arithmetic request (``calculate`` / ``计算`` / ...) that
           carries a well-formed numeric expression -- passed as ``expression``.

        Returns ``None`` when neither shape is present, so a vague goal such as
        "run some code" yields NO compute task rather than a fabricated one.
        """
        # Intent-check: negation judgement (sole authority
        # executor_value.verb_negated) gates compute too --
        # "do not calculate 2+3" / "never run python: ..."
        # conjured a Compute task and ran the very code the
        # goal forbade, because only keyword mentions and
        # the file verb were negation-aware.
        for m in cls._CODE_DIRECTIVE.finditer(text):
            if not _verb_negated(text, m.start()):
                return {"code": m.group("code").strip()}

        requests = [m for m in cls._COMPUTE_REQUEST.finditer(text)
                    if not _verb_negated(text, m.start())]
        if not requests:
            return None

        # "sum of 2 and 3" -> the operator is in the WORDS, not the digits.
        w = next((m for m in cls._WORD_ARITH.finditer(text)
                  if not _verb_negated(text, m.start())), None)
        if w:
            verb = w.group(0).lower()
            a, b = w.group("a"), w.group("b")
            if any(k in verb for k in ("averag", "平均")):
                # Average is (a+b)/2, NOT a sum. Getting this wrong would
                # return a confidently WRONG number, which is worse than
                # refusing -- so it is handled explicitly.
                expr = f"(({a}+{b})/2)"
            elif any(k in verb for k in ("difference", "minus", "subtract",
                                         "减去", "差")):
                expr = f"({a}-{b})"
            elif any(k in verb for k in ("times", "multiply", "product",
                                         "乘", "积")):
                expr = f"({a}*{b})"
            elif any(k in verb for k in ("divided", "divide", "除以", "商")):
                expr = f"({a}/{b})"
            else:
                expr = f"({a}+{b})"
            return {"expression": expr}

        # The expression belonging to a positive request wins;
        # an earlier negated request's expression ("do not
        # calculate 2+3, calculate 4+5") is never adopted.
        exprs = list(cls._ARITH_EXPR.finditer(text))
        e = next((m for m in exprs
                  if any(r.start() <= m.start() for r in requests)),
                 exprs[0] if exprs else None)
        if not e:
            return None
        return {"expression": re.sub(r"\s+", "", e.group("expr"))}

    @classmethod
    def _mentions(cls, text: str, keywords: Iterable[str]) -> bool:
        """True iff any keyword appears in ``text`` as a **whole word/phrase**.

        Why this is not ``any(kw in text for kw in keywords)``:
        substring matching cannot tell a keyword from a word that merely
        contains it, so it invented work the user never asked for. Measured on
        the real decomposer before this fix::

            "write a file named replan.txt containing done"
                -> ['Plan', 'WriteFile', 'WriteChecksum']
            "write a file named airplane.txt containing x"
                -> ['Plan', 'WriteFile', 'WriteChecksum']

        ``replan``/``airplane`` contain the substring "plan", so a phantom
        ``Plan`` task (``capability_id="execution_pipeline"``) was appended to a
        pure file-write goal. Two things then went wrong at once:

        1. **Intent drift** -- the plan executed a capability the user never
           asked for. The goal was not what the user said it was.
        2. **A false terminal state** -- no local tool serves
           ``execution_pipeline``, so that phantom task always fails, the
           context lands in ``PARTIAL`` with a failed task, and the runtime
           reports ``AgentRunState.FAILED`` even though the file the user asked
           for was written correctly. A goal that genuinely succeeded was
           reported as a failure.

        ASCII keywords are matched on word boundaries. CJK keywords have no word
        boundaries, so they keep substring semantics (Chinese has no spaces);
        multi-word ASCII keywords are matched as the whole phrase.
        """
        # Execution-check-c: negation judgement joins the
        # whole-word rule in the sole authority -- "do not
        # search" is not a Search instruction.
        return _intent_mentions(text, keywords)

    _QUOTED_SPAN = re.compile(
        r"(?<![A-Za-z0-9])'[^'\n]{1,2000}'(?![A-Za-z0-9])"
        r'|(?<![A-Za-z0-9])"[^"\n]{1,2000}"(?![A-Za-z0-9])'
        r"|「[^」\n]{1,2000}」|『[^』\n]{1,2000}』"
        r"|“[^”\n]{1,2000}”"
    )

    @classmethod
    def _mask_arguments(cls, text: str, file_write_inputs) -> str:
        """Mask literal arguments before keyword matching.

        Execution-check-c: quoted file content conjured the
        tasks it merely mentioned -- "write a file named
        a.txt containing 'search the web, plan it, remember
        this, calculate 2+3'" decomposed to Search + Plan +
        Memory + Compute + WriteFile.  Content (quoted or
        bare) and quoted speech are arguments, not
        instructions, exactly like the file path.
        """
        masked = cls._QUOTED_SPAN.sub(" ", text)
        if file_write_inputs:
            for key in ("path", "content"):
                value = file_write_inputs.get(key) or ""
                if value:
                    masked = masked.replace(value, " ")
                    masked = masked.replace(value.lower(), " ")
        return masked

    def decompose(self, goal: Goal) -> List[Task]:
        """Decompose goal into tasks using capability registry."""
        # This is a simplified decomposition - in production would use LLM
        tasks = []

        # Analyze goal for keywords to determine required capabilities.
        # Lower-cased for matching only; the original text is what tasks carry.
        # A file path in the goal is a literal ARGUMENT, not an instruction.
        # "write a file named plan.txt" asks for a file, not for a plan, so the
        # path is masked out before keyword matching -- otherwise the filename
        # alone would conjure a Plan task the user never mentioned.
        file_write_inputs = self._extract_file_write(goal.natural_language)
        masked_text = self._mask_arguments(
            goal.natural_language, file_write_inputs)
        search_text = masked_text.lower()
        mentions = lambda kws: self._mentions(search_text, kws)  # noqa: E731

        # Example decomposition patterns
        search_task: Optional[Task] = None
        plan_task: Optional[Task] = None
        if mentions((
            "search", "find", "lookup", "query",
            "查一下", "查询", "搜索", "搜一搜", "检索", "调研", "了解一下",
        )):
            search_task = Task(
                id=str(uuid.uuid4())[:8],
                goal_id=goal.id,
                name="Search",
                description="Search for information",
                capability_id="network_bus",
                capability_namespace="kernel",
                inputs={"query": goal.natural_language},
                scope=goal.scope,
            )
            tasks.append(search_task)

        if mentions((
            "plan", "schedule", "organize",
            "整理", "汇总", "总结", "归纳", "要点", "大纲", "梳理",
        )):
            plan_task = Task(
                id=str(uuid.uuid4())[:8],
                goal_id=goal.id,
                name="Plan",
                description="Organize upstream findings into the final deliverable",
                capability_id="execution_pipeline",
                capability_namespace="kernel",
                inputs={"goal": goal.natural_language},
                scope=goal.scope,
            )
            # "Research, then organize" is a real data dependency: the
            # organization step consumes the research output. Without it the
            # two tasks would race and the conclusion would be ungrounded.
            if search_task is not None:
                plan_task.dependencies.append(search_task.id)
            tasks.append(plan_task)

        # "save" is AMBIGUOUS: it is a FILE verb here (``_FILE_WRITE_A`` /
        # ``_FILE_WRITE_B`` match "save a file named X") and a MEMORY verb
        # ("save this to memory"). Treating it as a memory verb unconditionally
        # meant every file-save goal silently grew a second task the user never
        # asked for -- and memory was written with the raw sentence as content:
        #    "save a file named report.txt containing 'hello'"
        #        -> [Memory Store(content="save a file named report.txt ..."),
        #            WriteFile, WriteChecksum]
        # When the goal is recognised as a file write, "save" is spent on the
        # file task; memory still fires on the UNAMBIGUOUS memory verbs
        # (remember / store / memory), so "save x.txt and remember it" works.
        memory_keywords = ("remember", "store", "memory")
        if not (file_write_inputs and file_write_inputs.get("path")):
            memory_keywords = memory_keywords + ("save",)
        if mentions(memory_keywords):
            memory_task = Task(
                id=str(uuid.uuid4())[:8],
                goal_id=goal.id,
                name="Memory Store",
                description="Store in memory",
                capability_id="multi_tier_memory",
                capability_namespace="kernel",
                inputs={"content": goal.natural_language},
                scope=goal.scope,
            )
            # "store the result" stores what the previous steps produced, so it
            # is a real downstream consumer. Making that dependency explicit also
            # keeps crash-recovery semantics deterministic: Search -> Plan ->
            # Memory is a chain, so a process killed during Plan has exactly the
            # already-completed Search on disk.
            if plan_task is not None:
                memory_task.dependencies.append(plan_task.id)
            elif search_task is not None:
                memory_task.dependencies.append(search_task.id)
            tasks.append(memory_task)

        # Local computation: route to the real RestrictedPython-backed tool.
        #
        # The task's INPUTS are tool-shaped (`expression` / `code`) whenever the
        # goal actually yields one. Previously the whole sentence was forwarded
        # as `{"goal": ...}`, which matches none of the three shapes
        # `tools_local._resolve_code` accepts, so EVERY compute-shaped goal
        # failed with an honest "needs executable code" rejection and the
        # capability was unreachable. Extracting the expression is what makes it
        # real.
        #
        # When NO expression can be extracted, we still ROUTE the task -- the
        # keyword contract is unchanged and narrowing it here would silently
        # break goals that legitimately need a human/LLM to supply the code.
        # Such a task keeps the previous `{"goal": ...}` shape and therefore
        # still fails honestly at the tool, which is the correct outcome: better
        # a visible, explained failure than a silent mis-route.
        # An anchored code directive is the instruction itself;
        # anything else is judged on the argument-masked text so
        # quoted/content arithmetic conjures no Compute task.
        compute_inputs = self._extract_compute(
            goal.natural_language
            if self._CODE_DIRECTIVE.search(goal.natural_language)
            else masked_text)
        if compute_inputs is not None or mentions((
            "compute", "calculate", "calc", "transform", "run code",
            # shard40: a determiner between verb and noun ("run some
            # code") is still a stated code-run request; whole-phrase
            # matching missed it and the vague goal silently mis-routed
            # to the generic task instead of the honest-failure shape.
            "run some code", "run the code", "execute code",
            "execute some code", "execute the code",
            "run python", "execute python", "python code",
            "python script",
            "evaluate", "sum", "total", "difference", "product",
            "执行代码", "数学", "计算", "求和", "算", "差", "积", "商",
        )):
            tasks.append(Task(
                id=str(uuid.uuid4())[:8],
                goal_id=goal.id,
                name="Compute",
                description="Run a local computation",
                capability_id="python_compute",
                capability_namespace="kernel",
                inputs=compute_inputs or {"goal": goal.natural_language},
                scope=goal.scope,
            ))

        # File write: route to the real, workspace-contained local tool.
        # Inputs are TOOL-SHAPED (path/content), not the whole sentence -- the
        # previous "pass the goal through as {"goal": ...}" shape is why a
        # realistic goal could never actually execute.
        # (``file_write_inputs`` was already extracted above, for path masking.)
        if file_write_inputs is not None:
            tasks.append(Task(
                id=str(uuid.uuid4())[:8],
                goal_id=goal.id,
                name="WriteFile",
                description="Write a file inside the workspace",
                capability_id="file_write",
                capability_namespace="kernel",
                inputs=file_write_inputs,
                scope=goal.scope,
            ))

        # Default: at least one generic task
        if not tasks:
            tasks.append(Task(
                id=str(uuid.uuid4())[:8],
                goal_id=goal.id,
                name="Execute",
                description="Execute goal",
                capability_id="execution_pipeline",
                capability_namespace="kernel",
                inputs={"goal": goal.natural_language},
                scope=goal.scope,
            ))

        # Multi-agent observability: for a real file-write goal, append a DERIVED
        # integrity sidecar task so the goal is observably worked by >=2 distinct
        # agents and a combined result (the file + its sha256 sidecar) is
        # observable end to end. Both tasks are REAL file_write actions executed
        # by the local tool path -- no LLM, no simulation. The sidecar depends on
        # the primary write so it runs second (the plan honours the dependency).
        fw_inputs = self._extract_file_write(goal.natural_language)
        if fw_inputs is not None and tasks and tasks[-1].capability_id == "file_write":
            try:
                digest = hashlib.sha256(
                    fw_inputs["content"].encode("utf-8")
                ).hexdigest()
            except Exception:
                digest = ""
            sidecar = Task(
                id=str(uuid.uuid4())[:8],
                goal_id=goal.id,
                name="WriteChecksum",
                description="Write an integrity sidecar (sha256) for the produced file",
                capability_id="file_write",
                capability_namespace="kernel",
                inputs={"path": fw_inputs["path"] + ".sha256", "content": digest},
                scope=goal.scope,
            )
            sidecar.dependencies.append(tasks[-1].id)
            tasks.append(sidecar)

        # Assign distinct agent ids so the goal is observably worked by multiple
        # agents. Real ids (from the persisted Employee) are injected by the
        # gateway; absent that we fall back to deterministic synthetic ids.
        self._assign_agents(goal, tasks)

        # Emit event
        publish_event(
            type="goal_decomposed",
            source="execution_kernel",
            data=_with_agent(
                {"goal_id": goal.id, "task_count": len(tasks)},
                _event_agent_id(goal=goal), goal.correlation_id),
            correlation_id=goal.correlation_id,
            scope=EventScope(goal.scope),
        )

        return tasks

    def _assign_agents(self, goal: "Goal", tasks: List[Task]) -> None:
        """Assign distinct agent ids to every task in the plan.

        Uses the injected real agent pool when present, otherwise deterministic
        synthetic ids derived from the goal id. Never overwrites an agent id a
        caller already set.
        """
        if not tasks:
            return
        # ARM1: only an EXPLICITLY injected pool is a claim about who performs
        # the work. The synthetic fallback is a placeholder and makes no claim,
        # so it is not fail-closed -- otherwise every unpooled run would be
        # flagged, which would say nothing true about agent causality.
        # Execution-check-c: the pool is judged before it can
        # claim -- a bare string pool iterated characters and
        # namespace/leet/garbage ids claimed work beside the
        # bare identity.  A pool that judges empty makes no
        # claim and falls back to synthetic ids.
        pool = _agent_pool_or_empty(self.agent_ids)
        if pool:
            for i, t in enumerate(tasks):
                if t.assigned_agent is None:
                    t.assigned_agent = pool[i % len(pool)]
                    t.agent_claimed = True
        else:
            for i, t in enumerate(tasks):
                if t.assigned_agent is None:
                    t.assigned_agent = "%s-a%d" % (goal.id, i)
                    t.agent_claimed = False


class PlanBuilder:
    """Builds execution plans from tasks."""

    def __init__(self):
        pass

    def build(self, goal: Goal, tasks: List[Task], mode: str = "parallel") -> ExecutionPlan:
        """Build execution plan from tasks.

        execution-check-b: shadow/garbage mode spellings judged by
        the sole authority (garbage chains sequentially, never
        silently parallel); rebuilds never duplicate dependencies.
        """
        mode = _plan_mode_or_default(mode)
        tasks = ([task for task in list(tasks)[:10000]
                  if isinstance(task, Task)]
                 if isinstance(tasks, (list, tuple)) else [])
        plan = ExecutionPlan(
            id=str(uuid.uuid4())[:8],
            goal_id=goal.id,
            tasks=tasks,
        )

        def _depend(task: Task, dep_id: str) -> None:
            deps = _label_list_or_empty(task.dependencies)
            if dep_id and dep_id != task.id and dep_id not in deps:
                deps.append(dep_id)
            task.dependencies = deps

        # Set up dependencies based on mode
        if mode == "sequential":
            # Chain tasks sequentially
            for i in range(1, len(tasks)):
                _depend(tasks[i], tasks[i - 1].id)
        elif mode == "parallel":
            # No dependencies - all can run in parallel
            pass
        elif mode == "auto":
            # Smart dependency detection based on inputs/outputs
            for i, task in enumerate(tasks):
                for j, other in enumerate(tasks):
                    if i != j and self._output_feeds_input(other, task):
                        _depend(task, other.id)

        # Emit event
        publish_event(
            type="plan_created",
            source="execution_kernel",
            data=_with_agent(
                {"plan_id": plan.id, "goal_id": goal.id,
                 "task_count": len(tasks), "mode": mode},
                _event_agent_id(goal=goal), goal.correlation_id),
            correlation_id=goal.correlation_id,
            scope=EventScope(goal.scope),
        )

        return plan

    def _output_feeds_input(self, producer: Task, consumer: Task) -> bool:
        """Check if producer's output feeds consumer's input."""
        # Simplified: check if any expected output key matches input key
        # Shadow-folded keys: "Path" output feeds "path" input;
        # evil dict hooks never run (exact dicts only).
        def _keys(mapping: Any) -> set:
            if type(mapping) is not dict:
                return set()
            return {
                _executor_label_or_empty(key).casefold()
                for key in dict.keys(mapping)
                if type(key) is str and key
            }

        return bool(_keys(producer.expected_outputs)
                    & _keys(consumer.inputs))


class ActionExecutor:
    """Executes actions via capability registry."""

    def __init__(
        self,
        capability_executor: Optional[CapabilityExecutor] = None,
        journal: Optional[ExecutionJournal] = None,
    ) -> None:
        self.capability_registry = get_capability_registry()
        self.event_bus = get_event_bus()
        self._capability_executor = _callable_or_none(capability_executor)
        #: 幂等账本（与执行 journal 同一个 SQLite 文件）。None 时不做任何去重，
        #: 与不注入 journal 的历史行为完全一致。
        self._journal: Optional[ExecutionJournal] = _journal_or_none(journal)
        # ARM1: optional resolver mapping an assigned_agent id -> a callable that
        # performs the capability FOR that agent. When absent (the default), agent
        # attribution cannot be substantiated, so an action carrying an
        # assigned_agent is reported as UNATTRIBUTED rather than silently
        # credited to the named agent. Injecting a resolver is what makes
        # "assigned to agent X" a causal claim rather than a label.
        self._agent_resolver: Optional[Callable[[str], Optional[Callable[..., Any]]]] = None

    def set_capability_executor(self, capability_executor: Optional[CapabilityExecutor]) -> None:
        """Inject (or clear) the real capability executor after construction."""
        self._capability_executor = _callable_or_none(capability_executor)

    def set_journal(self, journal: Optional[ExecutionJournal]) -> None:
        """Attach (or detach) the idempotency ledger used for non-reentrant tools."""
        self._journal = _journal_or_none(journal)

    def set_agent_resolver(
        self,
        resolver: Optional[Callable[[str], Optional[Callable[..., Any]]]],
    ) -> None:
        """Inject a resolver that maps an agent id to that agent's own executor.

        ``resolver(agent_id)`` returns a callable ``(capability_id, inputs) ->
        output`` that genuinely performs the work for that agent, or ``None`` if
        the agent is unknown. Returning ``None`` is what makes a dangling agent
        reference fail loudly instead of silently succeeding.
        """
        self._agent_resolver = _callable_or_none(resolver)

    def resolve_agent_executor(self, agent_id: str) -> Optional[Callable[..., Any]]:
        """Return the agent-specific executor, or None when unresolvable."""
        resolver = _callable_or_none(self._agent_resolver)
        if resolver is None or not agent_id:
            return None
        try:
            resolved = resolver(agent_id)
            return _callable_or_none(resolved)
        except Exception:
            # A resolver that blows up must not be read as "agent exists".
            return None

    @property
    def has_capability_executor(self) -> bool:
        """True when a real capability executor has been injected."""
        return _callable_or_none(self._capability_executor) is not None

    @kernel_action("execution.execute")
    def execute(self, action: Action) -> ActionResult:
        """Execute a single action."""
        start_time = utc_now()

        # Shape gate first: garbage scope/inputs/timeout/attribution
        # refuses honestly with a failed result -- it never raises out
        # of execute() and the capability never runs on it.
        shape = _action_shape_or_none(action)
        if shape is None:
            return ActionResult(
                action_id=_executor_label_or_empty(
                    getattr(action, "id", None)),
                success=False,
                error="动作形状不合法，已拒绝执行（未产生副作用）",
                duration_ms=int(
                    (utc_now() - start_time).total_seconds() * 1000),
            )
        action = Action(**shape)

        # Check capability scope
        scope_check = check_capability_scope(
            action.capability_id,
            CapabilityScope(action.scope),
            action.capability_namespace
        )

        if not scope_check.allowed:
            return ActionResult(
                action_id=action.id,
                success=False,
                error=f"Scope check failed: {scope_check.reason}",
                duration_ms=int((utc_now() - start_time).total_seconds() * 1000),
            )

        # 真分发点：工具/能力开始执行（吉祥物 tool_running 生产者）。
        # scope 闸已过；账本拒绝等后续失败由 action_failed 收尾。
        publish_event(
            type="action_started",
            source="execution_kernel",
            data=_with_agent(
                {"action_id": action.id, "task_id": action.task_id,
                 "tool": action.capability_id,
                 "capability_id": action.capability_id},
                _event_agent_id(action=action), action.correlation_id),
            correlation_id=action.correlation_id,
            scope=EventScope(action.scope),
        )

        # In production, this would invoke the actual capability.
        # If a real capability executor was injected at assembly time, use it;
        # otherwise fall back to the simulated path (status stays "simulated").
        #
        # Honesty contract: an injected executor may signal failure either by
        # raising (handled below) or by returning a dict that carries an
        # explicit ``success: False``. We honour that explicit verdict instead
        # of masking it — a rejected/failed capability must never surface as a
        # successful action (the Verifier keys off ``ActionResult.success``).
        # A dict *without* a ``success`` key is NOT assumed successful: if an
        # executor cannot state success, the action is recorded as unconfirmed
        # and treated as failed (fail-closed).
        try:
            simulated = False
            timed_out = False
            error_code: Optional[str] = None
            retryable: Optional[bool] = None
            # ARM1: when the action is attributed to an agent, the agent's own
            # executor performs the capability -- this is what makes the pool
            # causal instead of decorative. An unresolvable agent does NOT block
            # the work (the gate forbids "passing" by refusing to execute at all),
            # but it must not be recorded as agent-performed either: we fall back
            # to the shared executor and flag the result as unattributed so the
            # task is not silently credited to an agent that does not exist.
            agent_executor = (
                self.resolve_agent_executor(action.assigned_agent)
                if action.assigned_agent and action.agent_claimed
                else None
            )
            # Only an EXPLICIT claim that cannot be substantiated is fail-closed.
            # A synthetic placeholder (agent_claimed=False) makes no claim, so it
            # is not flagged -- flagging it would be noise, not honesty.
            agent_unattributed = (
                bool(action.assigned_agent)
                and bool(action.agent_claimed)
                and agent_executor is None
            )

            executor = agent_executor if agent_executor is not None else _callable_or_none(self._capability_executor)
            journal = _journal_or_none(self._journal)

            if executor is not None:
                # ACTION-01 后续：账本缺席时分档处理。
                # 硬副作用能力（外发/外部写/写持久记忆/启动外部可见服务/消耗额度）
                # 重放无法撤销，必须在执行前拒绝；只读与可安全重入能力照常放行，
                # 但留一条健康/就绪面可见的告警（不阻断）。
                # 判定抽到 ``evaluate_ledger_gate``：直路由也走
                # 同一个函数，避免一条路径拒绝、另一条路径放行。
                gate = evaluate_ledger_gate(
                    action.capability_id,
                    journal_available=journal is not None,
                )
                if not gate.allowed:
                    return self._ledger_missing_refusal(action, start_time, gate)
                # Bounded worker admission (v54) BEFORE the
                # idempotency claim: a busy rejection must not burn
                # the claim, and the slot frees only when the
                # worker thread truly ends (done callback below),
                # never at timeout.
                release_slot = _try_acquire_action_slot()
                if release_slot is None:
                    return self._action_busy_result(action, start_time)
                # ACTION-01: 不可重入工具的稳定幂等键在此生效。先原子占坑再执行，
                # 重试/重启命中同一 action id 时直接返回首次结果，绝不再执行一次。
                idem_key = self._action_idempotency_key(action)
                if idem_key is not None and journal is not None:
                    try:
                        claimed = _claim_verdict(journal.claim_idempotency(
                            idem_key, action.execution_id or "", task_name=None
                        ))
                    except Exception as exc:
                        # 账本存在但写不进去（磁盘只读/权限不足）：无法证明
                        # "只执行一次"，不可重入动作一律 fail-closed 拒绝执行。
                        release_slot()
                        return self._ledger_unavailable_result(action, exc, start_time)
                    if claimed is None:
                        release_slot()
                        return self._ledger_unavailable_result(
                            action,
                            RuntimeError("journal claim verdict garbage"),
                            start_time)
                    if not claimed:
                        release_slot()
                        return self._replay_action(action, idem_key, start_time)
                # Real timeout enforcement: ``timeout_seconds`` used to be
                # metadata only, so a hung tool kept the whole goal hostage and
                # retries multiplied the wait. The worker cannot be killed in
                # Python, but the caller gets a verdict at the deadline and this
                # attempt is never retried (see ``ActionResult.timed_out``).
                timeout_seconds = action.timeout_seconds
                pool = ThreadPoolExecutor(
                    max_workers=1, thread_name_prefix="action-timeout"
                )
                try:
                    # Worker threads do not inherit ContextVars: carry
                    # the caller's context (bound Space scope,
                    # correlation id) into the executor thread, as the
                    # parallel-wave pool already does. Without this a
                    # goal bound to a Space loses its attribution at
                    # exactly the tool-execution hop.
                    try:
                        future = pool.submit(
                            contextvars.copy_context().run,
                            invoke_capability_executor,
                            executor,
                            action.capability_id,
                            action.inputs,
                            action.id,
                        )
                    except BaseException:
                        release_slot()
                        raise
                    # Slot frees when the worker truly ends; a
                    # timeout below only abandons the wait.
                    future.add_done_callback(release_slot)
                    try:
                        raw = future.result(timeout=timeout_seconds)
                    except FuturesTimeout:
                        raw = None
                        timed_out = True
                finally:
                    pool.shutdown(wait=False, cancel_futures=True)

                if timed_out:
                    output = {
                        "capability": action.capability_id,
                        "status": "timeout",
                        "timeout_seconds": timeout_seconds,
                        "executed": False,
                    }
                    ok = False
                    error = f"执行超时（{timeout_seconds} 秒），已中止本次尝试"
                elif isinstance(raw, dict):
                    output = _judged_output_or_empty(raw)
                    output.setdefault("capability", action.capability_id)
                    if agent_unattributed:
                        output["agent_attribution"] = "unattributed"
                        output["unattributed_agent"] = action.assigned_agent
                    explicit = _success_verdict(output.get("success", None))
                    if explicit is None:
                        # FAIL CLOSED: 没有 success 就无法证明成功，不得默认成功。
                        output["status"] = "unconfirmed"
                        output["executed"] = False
                        ok = False
                        error = (
                            "执行器返回结果缺少 success 字段，无法确认执行成功"
                            "（按失败处理）"
                        )
                    else:
                        ok = explicit
                        _reconcile_output_status(output, ok)
                        error = None if ok else (
                            _redacted_text_or_empty(output.get("error")) or None
                            or "capability reported failure"
                        )
                        if not ok:
                            # 结构化失败原样带出（未连模型停重试的依据）。
                            error_code = (
                                _error_code_or_none(output.get("code"))
                                or _error_code_or_none(
                                    output.get("error_code")))
                            retryable = _retryable_or_none(
                                output.get("retryable"))
                else:
                    output = {
                        "capability": action.capability_id,
                        "status": "unconfirmed",
                        "executed": False,
                        "result": _clean_value_or_none(raw),
                    }
                    ok = False
                    error = "执行器返回了非结构化结果，无法确认执行成功（按失败处理）"

                # 账本结清：成功 -> 立刻把首次结果落盘（崩溃后重试可直接复用）；
                # 明确失败 -> 释放占坑（工具明确说没做成）；超时/缺 success /
                # 异常抛出 -> 结果未知，保留占坑，绝不再执行一次。
                self._settle_idempotency(
                    idem_key,
                    ok=bool(ok),
                    output=output,
                    raw=raw,
                    timed_out=timed_out,
                )
            elif simulated_execution_enabled():
                output = self._simulate_capability(action.capability_id, action.inputs)
                simulated = True
                ok = True
                error = None
            else:
                # FAIL CLOSED -- an unwired kernel did not execute anything and
                # must not be allowed to say otherwise.
                output = {
                    "capability": action.capability_id,
                    "status": "unwired",
                    "executed": False,
                    "inputs_received": list(action.inputs.keys()),
                    "timestamp": utc_now().isoformat(),
                }
                simulated = False
                ok = False
                error = (
                    "no capability executor wired: the Execution Kernel cannot "
                    f"execute capability '{action.capability_id}'. Inject a real "
                    "capability_executor at assembly time to execute for real, or "
                    f"set {SIMULATION_OPT_IN_ENV}=1 to request the simulated path "
                    "explicitly (demo/test only -- a simulated result is NOT a real "
                    "execution)."
                )

            duration_ms = int((utc_now() - start_time).total_seconds() * 1000)

            # Emit event — reflect the *real* outcome, not a blanket success.
            if ok:
                publish_event(
                    type="action_completed",
                    source="execution_kernel",
                    data=_with_agent(
                        {"action_id": action.id, "task_id": action.task_id,
                         "success": True, "simulated": simulated,
                         "tool": action.capability_id},
                        _event_agent_id(action=action),
                        action.correlation_id),
                    correlation_id=action.correlation_id,
                    scope=EventScope(action.scope),
                )
            else:
                publish_event(
                    type="action_failed",
                    source="execution_kernel",
                    data=_with_agent(
                        {"action_id": action.id, "task_id": action.task_id,
                         "error": error, "tool": action.capability_id},
                        _event_agent_id(action=action),
                        action.correlation_id),
                    correlation_id=action.correlation_id,
                    scope=EventScope(action.scope),
                    priority=EventPriority.HIGH,
                )

            return ActionResult(
                action_id=action.id,
                success=ok,
                output=output,
                error=error,
                duration_ms=duration_ms,
                timed_out=timed_out,
                error_code=error_code,
                retryable=retryable,
            )

        except Exception as e:
            duration_ms = int((utc_now() - start_time).total_seconds() * 1000)
            # 原文（含 traceback）只进日志；任务结果只给人话。
            logger.exception(
                "evt=capability_executor_crashed capability=%s action_id=%s",
                action.capability_id,
                action.id,
            )
            human_error = humanize_executor_error(e)

            publish_event(
                type="action_failed",
                source="execution_kernel",
                data=_with_agent(
                    {"action_id": action.id, "task_id": action.task_id,
                     "error": human_error, "tool": action.capability_id},
                    _event_agent_id(action=action), action.correlation_id),
                correlation_id=action.correlation_id,
                scope=EventScope(action.scope),
                priority=EventPriority.HIGH,
            )

            return ActionResult(
                action_id=action.id,
                success=False,
                error=human_error,
                duration_ms=duration_ms,
                error_code=_error_code_or_none(getattr(e, "code", None)),
                retryable=_retryable_or_none(getattr(e, "retryable", None)),
            )

    def _action_idempotency_key(self, action: Action) -> Optional[str]:
        """The key that dedupes side effects, or ``None`` when dedupe does not apply.

        Only non-reentrant capabilities are deduped. ``file_write`` / pure
        computation / read-only tools are naturally idempotent, so forcing them
        through the ledger would turn a harmless retry into a false "replay".
        """
        if _journal_or_none(self._journal) is None:
            return None
        if not action.execution_id or not action.id:
            return None
        if capability_is_reentrant(action.capability_id):
            return None
        return action.id

    def _action_busy_result(
        self, action: Action, start_time: datetime
    ) -> ActionResult:
        """Worker slots full: fail fast retryable, work untouched.

        Returned before the idempotency claim, so retrying the
        same action later executes normally (v54).
        """
        duration_ms = int((utc_now() - start_time).total_seconds() * 1000)
        error = "执行线程已满（挂死动作占满槽位），本次未执行，请稍后重试"
        publish_event(
            type="action_failed",
            source="execution_kernel",
            data=_with_agent({
                "action_id": action.id,
                "task_id": action.task_id,
                "capability_id": action.capability_id,
                "status": "action_busy",
                "error": error,
            }, _event_agent_id(action=action), action.correlation_id),
            correlation_id=action.correlation_id,
            scope=EventScope(action.scope),
            priority=EventPriority.HIGH,
        )
        return ActionResult(
            action_id=action.id,
            success=False,
            output={
                "success": False,
                "status": "busy",
                "executed": False,
                "capability": action.capability_id,
            },
            error=error,
            duration_ms=duration_ms,
            error_code="action_busy",
            retryable=True,
        )

    def _ledger_missing_refusal(
        self,
        action: Action,
        start_time: datetime,
        decision: LedgerGateDecision,
    ) -> ActionResult:
        """账本未装配：拒绝执行硬副作用动作，并给出中文可读的解决办法。

        与 ``_ledger_unavailable_result`` 的区别是成因：这里根本没有账本
        （未注入），那里是账本存在但写不进去。两种都 fail-closed，因为都无法
        证明「这次只会执行一次」。

        文案与判定由 :func:`evaluate_ledger_gate` 统一提供（advisory 已在闸门里
        记录），这里只负责记录事件并转换成 ``ActionResult``。
        """
        logger.warning(
            "evt=idempotency_hard_side_effect_refused capability=%s action_id=%s",
            action.capability_id,
            action.id,
        )
        duration_ms = int((utc_now() - start_time).total_seconds() * 1000)
        error = decision.error
        publish_event(
            type="action_failed",
            source="execution_kernel",
            data=_with_agent({
                "action_id": action.id,
                "task_id": action.task_id,
                "capability_id": action.capability_id,
                "status": decision.status,
                "error": error,
            }, _event_agent_id(action=action), action.correlation_id),
            correlation_id=action.correlation_id,
            scope=EventScope(action.scope),
            priority=EventPriority.HIGH,
        )
        return ActionResult(
            action_id=action.id,
            success=False,
            output={
                "success": False,
                "status": decision.status,
                "executed": False,
                "capability": action.capability_id,
            },
            error=error,
            duration_ms=duration_ms,
        )

    def _ledger_unavailable_result(
        self, action: Action, exc: Exception, start_time: datetime
    ) -> ActionResult:
        """账本存在但写不进去：拒绝执行不可重入动作，并给出中文可读原因。

        技术异常只写日志；返回给用户的是"发生了什么 + 为什么拒绝 + 怎么修"。
        """
        _record_dedupe_advisory("journal_write_failed", action.capability_id)
        logger.warning(
            "evt=idempotency_ledger_write_failed capability=%s action_id=%s error=%s",
            action.capability_id,
            action.id,
            exc,
        )
        duration_ms = int((utc_now() - start_time).total_seconds() * 1000)
        error = ledger_unavailable_error(action.capability_id)
        publish_event(
            type="action_failed",
            source="execution_kernel",
            data=_with_agent({
                "action_id": action.id,
                "task_id": action.task_id,
                "capability": action.capability_id,
                "status": "idempotency_ledger_unavailable",
            }, _event_agent_id(action=action), action.correlation_id),
            correlation_id=action.correlation_id,
            scope=EventScope(action.scope),
            priority=EventPriority.HIGH,
        )
        return ActionResult(
            action_id=action.id,
            success=False,
            output={
                "success": False,
                "status": "idempotency_ledger_unavailable",
                "executed": False,
                "capability": action.capability_id,
            },
            error=error,
            duration_ms=duration_ms,
        )

    def _replay_action(
        self, action: Action, idem_key: str, start_time: datetime
    ) -> ActionResult:
        """Serve a previously settled side effect instead of running it again."""
        output, unknown = replay_from_journal(
            _journal_or_none(self._journal), idem_key)
        duration_ms = int((utc_now() - start_time).total_seconds() * 1000)
        if unknown:
            # Claimed but the result never landed (crash between the side effect
            # and the ledger write): the effect may already exist, so re-running
            # is forbidden. This is "结果未知", not a success and not a clean fail.
            publish_event(
                type="action_replayed_unknown",
                source="execution_kernel",
                data={"action_id": action.id, "task_id": action.task_id},
                correlation_id=action.correlation_id,
                scope=EventScope(action.scope),
                priority=EventPriority.HIGH,
            )
            return ActionResult(
                action_id=action.id,
                success=False,
                output={
                    "success": False,
                    "status": "replayed_unknown",
                    "replayed_from": action.id,
                    "capability": action.capability_id,
                },
                error=IDEMPOTENCY_UNKNOWN_MESSAGE,
                duration_ms=duration_ms,
                replayed=True,
            )
        output["replayed_from"] = action.id
        output["replayed"] = True
        publish_event(
            type="action_replayed",
            source="execution_kernel",
            data={"action_id": action.id, "task_id": action.task_id},
            correlation_id=action.correlation_id,
            scope=EventScope(action.scope),
        )
        return ActionResult(
            action_id=action.id,
            success=_success_verdict(output.get("success")) is True,
            output=output,
            duration_ms=duration_ms,
            replayed=True,
        )

    def _settle_idempotency(
        self,
        idem_key: Optional[str],
        *,
        ok: bool,
        output: Any,
        raw: Any,
        timed_out: bool,
    ) -> None:
        """Write the side-effect outcome into the ledger (or keep it unknown).

        结清规则本身抽到 :func:`settle_idempotency`，与直路由
        共用：只读/可重入路径不走账本，但一旦走了，两条路径的「成功落账 /
        明确失败释放 / 超时保留占坑」必须完全一致。
        """
        settle_idempotency(
            _journal_or_none(self._journal),
            idem_key,
            ok=ok,
            output=output,
            raw=raw,
            timed_out=timed_out,
        )

    def _simulate_capability(self, capability_id: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate capability execution -- **never** a real side effect.

        Only reachable when the caller explicitly opted in via
        ``JARVIS_ALLOW_SIMULATED_EXECUTION=1`` (see :meth:`execute`). The output
        is labelled ``status="simulated"`` *and* ``simulated=True`` so that no
        consumer can mistake it for a real execution.
        """
        return {
            "capability": capability_id,
            "status": "simulated",
            "simulated": True,
            "executed": False,
            "inputs_received": list(inputs.keys()),
            "timestamp": utc_now().isoformat(),
        }


#: Output-dict keys whose string value names a file the capability wrote.
#: Kept identical to ``Verifier._FILE_WRITE_KEYS`` on purpose: "what counts as a
#: claimed artifact" must not have two different answers in one kernel.
_FILE_WRITE_KEYS = ("written", "path", "file")


def artifact_path_from_output(output: Any) -> Optional[str]:
    """Best-effort extraction of the file a capability claims to have written.

    Returns ``None`` when the output declares no artifact -- which is a
    *statement about the contract*, not proof that nothing was produced. Used by
    Defect-E journal verification: only a task that DECLARES an artifact can have
    that artifact checked later.
    """
    # Verifier-check-b: shadow/encoded spellings are the same
    # claim (``Written`` claimed a missing file this read as no
    # artifact); judgement delegates to the executor authority.
    claimed = _claimed_artifact(output)
    return claimed if type(claimed) is str else None


def artifact_currently_exists(path: Optional[str]) -> Optional[bool]:
    """Prove a declared artifact still exists, or report that it cannot be proven.

    Returns:
      * ``True``  -- the file exists and is non-empty (proof it is still there).
      * ``False`` -- the file is absent or empty (proof the side effect is GONE).
      * ``None``  -- no artifact was declared, so there is nothing to prove.

    ``None`` is deliberately NOT ``True``: "cannot be checked" must never be
    silently upgraded to "verified". Callers decide what an unprovable claim
    means; they cannot mistake it for evidence.
    """
    judged = _artifact_path_or_none(path)
    if judged is None:
        # Verifier-check-b: ``not path`` ran an evil __bool__
        # hook and crashed; only absent/empty exact text is
        # "nothing declared", garbage declared is unproven.
        return None if path is None or (
            type(path) is str and not path) else False
    try:
        # Only a regular non-empty file proves the artifact: a
        # directory (getsize > 0) or fifo is not a written file.
        # Verifier-check: a symlink proves only that its target
        # exists -- a pre-existing file the action never wrote.
        return not os.path.islink(judged) \
            and os.path.isfile(judged) and os.path.getsize(judged) > 0
    except OSError:
        # A path we cannot even stat is not a path we can vouch for.
        return False


class Verifier:
    """Verifies task outcomes against criteria."""

    def __init__(self):
        pass

    def verify(
        self,
        task: Task,
        action_result: ActionResult,
        criteria: Optional[Dict[str, Any]] = None
    ) -> VerificationResult:
        """Verify task outcome."""
        # Verifier-check-b: evil property hooks / missing task
        # or result crashed verify() instead of failing closed.
        try:
            task_id = task.id
            success = action_result.success
            error_raw = action_result.error
            expected_outputs = task.expected_outputs
            output_raw = action_result.output
        except Exception:
            return VerificationResult(
                task_id="",
                result=VerifyResult.FAILED,
                score=0.0,
                feedback="Action result shape is not judged",
                replan_required=True,
            )
        # Verifier-check: fields tampered after construction judge
        # again here -- success="false"/1 bool()-read as success,
        # and an evil/container error crashed or repr-rode feedback.
        if not _flag_or_false(success):
            error = _error_text_or_none(error_raw)
            return VerificationResult(
                task_id=task_id,
                result=VerifyResult.FAILED,
                score=0.0,
                feedback=f"Action failed: {error}" if error
                else "Action failed",
                replan_required=True,
            )

        # Check against expected outputs.
        # Goal-level criteria act as base criteria; the task's own
        # expected_outputs refine/override them where both define the
        # same key.
        # execution-check-b: garbage criteria crashed verify() and
        # an evil dict subclass forged a full-match SUCCESS through
        # __contains__/__getitem__.  Criteria judge to exact shapes;
        # output reads through unbound base-class access, and a
        # dict subclass is judged to a clean copy first.
        expected: Dict[str, Any] = _merged_criteria_or_empty(
            criteria, expected_outputs)
        actual = output_raw
        if isinstance(actual, dict):
            # Verifier-check-c: shadow-duplicate output keys
            # contradicting the exact key were ignored beside
            # a matching exact value, and an evil str key
            # matched by hash/eq; judgement delegates to the
            # executor authority.
            actual = _criteria_actual_or_empty(actual)

        # Root-cause guard (Phase 3): a capability may return None or a
        # non-dict output (e.g. a real tool failure). The previous code did
        # `if key in actual` and raised TypeError, crashing the whole run
        # instead of failing the task gracefully. Treat non-dict output as a
        # verification failure that triggers replan — consistent with the
        # `action_result.success is False` branch above.
        if not isinstance(actual, dict):
            return VerificationResult(
                task_id=task_id,
                result=VerifyResult.FAILED,
                score=0.0,
                feedback=f"Action output is not a dict: {type(actual).__name__}",
                replan_required=True,
            )

        # Independent file-side-effect verification (additive).
        # A capability that merely *claims* success (e.g. returns
        # {"written": path}) must not self-prove verification. When the
        # outcome looks like a file write, re-read the disk to confirm the
        # artifact actually exists (and, optionally, matches expected content).
        file_failure, content_verified = self._verify_file_side_effect(
            task_id, output_raw, expected)
        if file_failure is not None:
            return file_failure

        if not expected:
            # HONESTY FIX (was: "No criteria - assume success if action
            # succeeded" -> SUCCESS/1.0).
            #
            # The defect: with no criteria there is nothing to check the output
            # against, so this branch could only ever return SUCCESS/1.0. An
            # executor that merely *claimed* success -- returning
            # {"success": True} and writing nothing -- therefore received a
            # fully-verified pass. "Nothing was proven" was reported as
            # "everything was proven".
            #
            # The fix: absence of criteria is NOT evidence of success. Report
            # UNVERIFIED (score 0.0) so the gap is visible and cannot be read
            # as a verified pass. We deliberately do NOT invent criteria here and
            # we do NOT fail the task -- the action may well have succeeded; it
            # simply is not provable from what this kernel can observe. Callers
            # that need a hard guarantee must supply expected_outputs.
            return VerificationResult(
                task_id=task_id,
                result=VerifyResult.UNVERIFIED,
                score=0.0,
                feedback=(
                    "action reported success but NO verification criteria were "
                    "defined, so its outcome cannot be independently confirmed; "
                    "reported as UNVERIFIED rather than a verified success"
                ),
                replan_required=False,
            )

        # Simple matching. The "content" key (when present) is consumed by the
        # independent file-side-effect check above and is not a dict-match
        # criterion, so exclude it from the remaining criteria set to avoid a
        # spurious "missing" detail against the action output.
        match_expected = dict(expected)
        match_expected.pop("content", None)
        if not match_expected:
            # Verifier-check: content was the only criterion.  It
            # proves success only when the file check actually
            # read it back; with no claimed artifact zero criteria
            # were checked and score 1.0 was verdict fabrication.
            if content_verified:
                return VerificationResult(
                    task_id=task_id,
                    result=VerifyResult.SUCCESS,
                    score=1.0,
                    details={"content": "match"},
                    feedback="File content matched",
                    replan_required=False,
                )
            return VerificationResult(
                task_id=task_id,
                result=VerifyResult.FAILED,
                score=0.0,
                details={"content": "missing"},
                feedback=(
                    "content criterion defined but no claimed "
                    "artifact file to verify it against"
                ),
                replan_required=True,
            )

        matches = 0
        total = len(match_expected)
        details = {}

        for key, expected_value in match_expected.items():
            if dict.__contains__(actual, key):
                actual_value = dict.__getitem__(actual, key)
                if self._values_match(expected_value, actual_value):
                    matches += 1
                    details[key] = "match"
                else:
                    details[key] = _mismatch_detail(
                        expected_value, actual_value)
            else:
                details[key] = "missing"

        score = matches / total if total > 0 else 1.0

        if score == 1.0:
            result = VerifyResult.SUCCESS
            feedback = "All criteria matched"
        elif score >= 0.7:
            result = VerifyResult.PARTIAL
            feedback = f"Partial match: {matches}/{total} criteria"
        elif score >= 0.3:
            result = VerifyResult.OFF_TRACK
            feedback = f"Off track: {matches}/{total} criteria"
        else:
            result = VerifyResult.FAILED
            feedback = f"Failed: {matches}/{total} criteria"

        return VerificationResult(
            task_id=task_id,
            result=result,
            score=score,
            details=details,
            feedback=feedback,
            replan_required=score < 0.7,
        )

    def _values_match(self, expected: Any, actual: Any) -> bool:
        """Check if values match (with type coercion).

        execution-check-b: judgement delegates to the sole
        authority -- evil __eq__ and bool==int forged matches and
        a huge int crashed the tolerance check.
        """
        return _values_match(expected, actual)

    # Keys whose string value is treated as a filesystem path for a file write.
    _FILE_WRITE_KEYS = ("written", "path", "file")

    def _verify_file_side_effect(
        self,
        task_id: Any,
        output: Any,
        expected: Dict[str, Any],
    ) -> Tuple[Optional["VerificationResult"], bool]:
        """Independently confirm a claimed file write actually hit the disk.

        This is the anti-self-proving check: verification must not trust the
        executor's returned ``output`` dict. When the outcome looks like a file
        write (a path under a write-key in the output or in the expected
        criteria), we re-read the disk.

        Returns ``(failure, content_verified)``: failure is ``None``
        when no file-write outcome is detected or the artifact
        proves out; content_verified is True only when expected
        content was actually read back and matched (verifier-check:
        content-only criteria scored 1.0 with zero checks).
        """
        # 1) Detect claimed paths: prefer write-keys in the
        #   action output, else in the expected criteria.
        #   Verifier-check-b: shadow/encoded spellings and
        #   garbage-typed claims were ignored beside a
        #   matching status; judgement delegates to the
        #   executor authority (False = invalid claim).
        #   Verifier-check-c: namespace/leet spellings were
        #   still ignored, and only the first alias was
        #   checked -- every claimed alias must prove.
        claimed_paths = _claimed_artifacts(output)
        if claimed_paths == []:
            claimed_paths = _claimed_artifacts(expected)
        if claimed_paths == []:
            return None, False
        if claimed_paths is False:
            return VerificationResult(
                task_id=task_id,
                result=VerifyResult.FAILED,
                score=0.0,
                feedback=(
                    "claimed artifact path is not a judged file path; "
                    "success cannot be proven"
                ),
                replan_required=True,
            ), False

        # 4) Optional content verification. ``content`` is the
        #   file's expected contents (not an output-dict key),
        #   provided via criteria.
        expected_content = expected.get("content")
        if expected_content is not None \
                and type(expected_content) is not str:
            return VerificationResult(
                task_id=task_id,
                result=VerifyResult.FAILED,
                score=0.0,
                feedback="expected content is not judged text",
                replan_required=True,
            ), False

        for claimed_path in claimed_paths:
            # Independent disk check. The capability claimed
            # to write a file; prove it. A missing artifact
            # means success was self-proclaimed. Only a
            # regular file proves it -- a directory is not a
            # written artifact. Verifier-check: an empty file
            # and a symlink to a pre-existing file also
            # verified here while artifact_currently_exists
            # read both unproven -- one judgement: non-empty
            # regular file, never a symlink (an explicitly
            # empty expected content is the one empty file
            # that proves itself by matching).
            try:
                proven_file = not os.path.islink(claimed_path) \
                    and os.path.isfile(claimed_path) \
                    and (os.path.getsize(claimed_path) > 0
                         or expected_content == "")
            except OSError:
                proven_file = False
            if not proven_file:
                return VerificationResult(
                    task_id=task_id,
                    result=VerifyResult.FAILED,
                    score=0.0,
                    feedback=(
                        "file not present on disk: action claimed "
                        "success but no artifact file at the "
                        "claimed path"
                    ),
                    replan_required=True,
                ), False
            if expected_content is not None:
                try:
                    # Bounded read: one char past the expected
                    # length proves mismatch without loading a
                    # huge file.
                    with open(claimed_path, "r",
                              encoding="utf-8") as f:
                        actual_content = f.read(
                            len(expected_content) + 1)
                except (OSError, UnicodeDecodeError):
                    return VerificationResult(
                        task_id=task_id,
                        result=VerifyResult.FAILED,
                        score=0.0,
                        feedback="could not read back the written file",
                        replan_required=True,
                    ), False
                if actual_content != expected_content:
                    return VerificationResult(
                        task_id=task_id,
                        result=VerifyResult.FAILED,
                        score=0.0,
                        feedback=(
                            "content mismatch for the written file: "
                            f"expected {len(expected_content)} chars"
                        ),
                        replan_required=True,
                    ), False

        # Artifact exists (and content matches, if requested). Let normal
        # dict-matching proceed for any remaining non-file criteria.
        return None, expected.get("content") is not None


class ExecutionEngine(Kernel):
    """Main execution engine orchestrating the full pipeline."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(
        self,
        scope: str = "L1",
        capability_executor: Optional[CapabilityExecutor] = None,
        journal: Optional[ExecutionJournal] = None,
        artifact_index: Any = None,
        checkpoint_interval: int = 100,
    ) -> None:
        # factory-check: judge scope before building sub-engines, so
        # garbage refuses neutrally instead of riding checkpoints.
        from src.common.factory_value import kernel_scope_or_none
        judged_scope = kernel_scope_or_none(scope)
        if judged_scope is None:
            raise ValueError("invalid execution scope")
        self.scope = judged_scope
        scope = judged_scope
        self.decomposer = GoalDecomposer()
        self.planner = PlanBuilder()
        self.executor = ActionExecutor(
            capability_executor=capability_executor, journal=journal
        )
        self.verifier = Verifier()
        self.context_kernel = create_context_kernel(scope=scope)
        # journal=None 时行为与历史完全逐字节一致（不注入即不生效），
        # 与 capability_executor 那条接缝同一哲学 —— 见 Round 83。
        self.journal: Optional[ExecutionJournal] = journal
        # 检查点间隔：每完成这么多个任务，往 journal 落一个水位行
        # （默认 100；journal=None 时无任何写操作）。
        # interval-check-b: garbage interval was stored raw and the
        # journal then refused every checkpoint (warning spam, no
        # watermark ever). Judge at construction, default 100.
        from src.common.journal_value import checkpoint_interval_or_none
        self.checkpoint_interval = (
            checkpoint_interval_or_none(checkpoint_interval) or 100)
        # 产物索引同样是可选旁路：None 时不做任何事，不改变执行语义。
        # 类型刻意留 Any —— 内核层不得反向依赖 ai/gateway 层（见上方分层注释）。
        self.artifact_index: Any = artifact_index
        self._execution_id: Optional[str] = None
        # Progress callbacks are called from parallel worker threads; serialising
        # them keeps a gateway observer from racing on its own snapshot list while
        # still letting the tasks themselves run concurrently.
        self._progress_lock = threading.Lock()

    def set_capability_executor(self, capability_executor: Optional[CapabilityExecutor]) -> None:
        """Inject (or clear) the real capability executor used by the pipeline."""
        self.executor.set_capability_executor(capability_executor)

    def set_journal(self, journal: Optional[ExecutionJournal]) -> None:
        """Attach (or detach) the durable journal that enables crash recovery."""
        self.journal = journal
        # 幂等账本与 journal 是同一个 SQLite 文件，必须同步切换。
        self.executor.set_journal(journal)

    def execute_goal(
        self,
        goal: Goal,
        plan_mode: str = "auto",
        verification_criteria: Optional[Dict[str, Any]] = None,
        stop_event: Optional[threading.Event] = None,
        on_task_progress: Optional[Callable[[List[Dict[str, Any]]], None]] = None,
        pinned_agent: Optional[str] = None,
        only_task_name: Optional[str] = None,
        only_task_names: Optional[Sequence[str]] = None,
        pinned_tasks: Optional[Sequence[Dict[str, Any]]] = None,
        avatar_agent_id: Optional[str] = None,
    ) -> ExecutionContext:
        """Execute a goal through the full pipeline.

        ``pinned_tasks`` 用于崩溃后的单任务重试：重启后拆解器可能给出与
        原计划不同的任务名，按名重试会找不到目标。调用方传入**原计划快照**
        时，这里原样重建任务（保留 id/依赖/inputs），不再重新拆解。

        ``only_task_names`` 是重试范围：目标任务 + 因中断而从未执行的
        下游任务（它们的依赖刚被补跑）。范围内的任务会执行，其余排队任务
        一律 SKIPPED —— 绝不顺带重跑已完成任务。
        """
        # 吉祥物归属：派活方确证的 bot.id 优先；只有 pinned_agent 时
        # 用它（真指派身份）。都没有则事件无归属、适配层丢弃计数。
        _avatar_id = str(avatar_agent_id or "").strip() or str(
            pinned_agent or "").strip()
        if _avatar_id:
            goal.metadata["avatar_agent_id"] = _avatar_id
        ctx = ExecutionContext(goal=goal, plan=None, context_kernel=self.context_kernel)
        # Audit traceability: thread the goal's correlation id into every
        # kernel-action audit event so the hash-chain audit can tie each action
        # back to the goal that ran it (goal -> action link). Backward compatible:
        # a direct action outside any goal still gets a per-action random id.
        with kernel_action_correlation_id(goal.correlation_id):
            # Step 1: Decompose
            publish_event(
                type="execution_started",
                source="execution_kernel",
                data=_with_agent(
                    {"goal_id": goal.id, "goal": goal.natural_language},
                    _event_agent_id(goal=goal), goal.correlation_id),
                correlation_id=goal.correlation_id,
                scope=EventScope(goal.scope),
            )

            # A single-task retry needs the *same* task names as the original
            # plan (the gateway retries by name). The hint is proxied to the
            # innermost decomposer so an LLM planner can defer to the deterministic
            # one when it has no cached plan for this goal.
            if pinned_tasks:
                tasks = self._tasks_from_pinned_specs(goal, pinned_tasks)
            else:
                if only_task_name:
                    try:
                        self.decomposer.only_task_name = only_task_name  # type: ignore[attr-defined]
                    except Exception:  # noqa: BLE001 - hint is best-effort
                        logger.debug("decomposer does not accept only_task_name hint")
                try:
                    tasks = self.decomposer.decompose(goal)
                finally:
                    if only_task_name:
                        try:
                            self.decomposer.only_task_name = None  # type: ignore[attr-defined]
                        except Exception:  # noqa: BLE001
                            pass

            # Never let an empty plan masquerade as an executed goal. This is the
            # last line of defence: every decomposer path is expected to produce
            # at least one task, but a silent "0 tasks / success" must be
            # impossible even if one does not.
            if not tasks:
                raise ValueError(
                    f"goal {goal.id} cannot be executed: the planner produced no "
                    f"executable subtasks for '{goal.natural_language}'. "
                    "请补充更明确的目标，或检查默认模型/拆解器配置后重试。"
                )

            # Step 2: Plan
            plan = self.planner.build(goal, tasks, mode=plan_mode)
            ctx.plan = plan
            plan.status = PlanStatus.ACTIVE
            plan.started_at = utc_now()

            # Budget guard (per goal): wall-clock deadline + total attempt cap.
            # Without these, 8 tasks × 4 retries × a 300s tool can run for hours.
            try:
                budget_seconds = float(os.environ.get("JARVIS_GOAL_MAX_SECONDS", "600"))
            except (TypeError, ValueError):
                budget_seconds = 600.0
            if budget_seconds != budget_seconds or budget_seconds in (float("inf"), float("-inf")):
                budget_seconds = 600.0
            ctx.deadline_monotonic = time.monotonic() + max(1.0, min(86400.0, budget_seconds))
            try:
                from src.common.limit_value import clamped_limit
                ctx.max_total_attempts = clamped_limit(
                    int(os.environ.get("JARVIS_GOAL_MAX_ATTEMPTS", "16")),
                    default=16, high=1000)
            except (TypeError, ValueError):
                ctx.max_total_attempts = 16

            # Explicit assignment (``POST /v1/goals/assign``): the caller named a
            # specific agent, so every task of this goal is claimed for it --
            # never silently redistributed across the pool. ``agent_claimed=True``
            # keeps the claim honest: the executor must be able to resolve it,
            # or the task lands as ``completed_unattributed`` instead of
            # pretending the named employee did the work.
            if pinned_agent:
                for t in plan.tasks:
                    t.assigned_agent = pinned_agent
                    t.agent_claimed = True

            # Incremental progress: the caller gets the full plan as soon as
            # tasks exist, so a UI can render queued cards instead of waiting
            # for the run to finish.
            self._notify_progress(on_task_progress, plan)

            # 任务层 queued 真生产者：计划已建、任务待执行（带归属才发，
            # 合成占位不发；queued 不是员工状态，不改变头像）。
            for _t in plan.tasks:
                _aid = _event_agent_id(goal=goal, task=_t)
                if _aid:
                    publish_event(
                        type="task_queued",
                        source="execution_kernel",
                        data=_with_agent(
                            {"task_id": _t.id, "goal_id": goal.id,
                             "name": _t.name},
                            _aid, goal.correlation_id),
                        correlation_id=goal.correlation_id,
                        scope=EventScope(goal.scope),
                    )

            # Single-task retry scope must be known BEFORE journal adoption: an
            # explicitly retried task may run even if a previous attempt left
            # only task_started behind (same task id = same idempotency key).
            retry_scope: Set[str] = set(only_task_names or ())
            if only_task_name:
                retry_scope.add(only_task_name)
            ctx.explicit_retry_names = set(retry_scope)

            # Step 2.5: Adopt durable progress (crash recovery)
            # execution_id 刻意取 goal.id（确定性）：同一个 goal 重启后再提交，
            # 才能对上上一次执行留下来的那串事件。
            #
            # 即使没接 journal 也要赋值：Action 需要它来判定「这个动作本来
            # 应该被幂等账本去重」。否则账本缺失会重新变成静默 —— advisory
            # 根本触发不了（这正是 ACTION-01 后续要修的那条）。
            ctx.execution_id = goal.id
            resumed_count = 0
            if self.journal is not None:
                # 归属只存在 ctx 上；实例字段仅作向后兼容的观测值，事件写入
                # 一律用 ctx.execution_id，避免并发目标互相覆盖。
                # 仅在真正接入 journal 时赋值：未接入时保持历史语义
                # （``_execution_id`` 为 None），避免把「账本不存在」伪装成存在。
                self._execution_id = goal.id
                self.journal.record(
                    ctx.execution_id,
                    "execution_started",
                    goal=goal.natural_language,
                    plan_id=plan.id,
                    task_count=len(plan.tasks),
                )
                resumed_count = self._adopt_journaled_progress(ctx)
                if resumed_count:
                    publish_event(
                        type="execution_resumed",
                        source="execution_kernel",
                        data=_with_agent({
                            "goal_id": goal.id,
                            "resumed_tasks": resumed_count,
                            "total_tasks": len(plan.tasks),
                        }, _event_agent_id(goal=goal),
                            goal.correlation_id),
                        correlation_id=goal.correlation_id,
                        scope=EventScope(goal.scope),
                    )

            # Single-task retry: only the named task(s) may run. Every other task
            # still PENDING after journal adoption is SKIPPED, never executed --
            # a retry of one failed card must not silently re-run the rest.
            if retry_scope:
                for t in plan.tasks:
                    if t.name not in retry_scope and t.status == TaskStatus.PENDING:
                        t.status = TaskStatus.SKIPPED

            # Step 3: Execute
            self._execute_plan(ctx, verification_criteria, stop_event, on_task_progress)

            # Step 4: Final verification
            plan.completed_at = utc_now()
            if ctx.failed_tasks:
                plan.status = PlanStatus.FAILED if len(ctx.failed_tasks) == len(ctx.plan.tasks) else PlanStatus.PARTIAL
            else:
                plan.status = PlanStatus.COMPLETED

            # Terminal snapshot: guarantees the caller's last-recorded state is
            # the real final task set, not the one before the last task landed.
            self._notify_progress(on_task_progress, plan)

            if self.journal is not None and ctx.execution_id is not None:
                self.journal.record(
                    ctx.execution_id,
                    "execution_completed",
                    plan_id=plan.id,
                    status=plan.status.value,
                    completed=len(ctx.completed_tasks),
                    failed=len(ctx.failed_tasks),
                    resumed=resumed_count,
                )
                # 终态检查点：无论完成数是否为间隔倍数，收尾必落一个水位，
                # 使「跑完」的执行一定有可校验的检查点（续跑入口不再报缺失）。
                try:
                    self.journal.record_completion_checkpoint(
                        ctx.execution_id,
                        interval=self.checkpoint_interval,
                        total_expected=len(ctx.plan.tasks) if ctx.plan else None,
                        force=True,
                    )
                except Exception:  # noqa: BLE001 - 检查点是旁路水位
                    logger.warning(
                        "final checkpoint write failed for execution %s",
                        ctx.execution_id,
                        exc_info=True,
                    )

            publish_event(
                type="execution_completed",
                source="execution_kernel",
                data=_with_agent({
                    "goal_id": goal.id,
                    "plan_id": plan.id,
                    "status": plan.status.value,
                    "completed": len(ctx.completed_tasks),
                    "failed": len(ctx.failed_tasks),
                }, _event_agent_id(goal=goal), goal.correlation_id),
                correlation_id=goal.correlation_id,
                scope=EventScope(goal.scope),
            )

            return ctx

    def _execute_plan(
        self,
        ctx: ExecutionContext,
        verification_criteria: Optional[Dict[str, Any]] = None,
        stop_event: Optional[threading.Event] = None,
        on_task_progress: Optional[Callable[[List[Dict[str, Any]]], None]] = None,
    ) -> None:
        """Execute all tasks in the plan."""
        max_iterations = 100  # Prevent infinite loops
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # Cooperative cancellation: a human operator (or the gateway) may
            # have asked this goal to stop. Honour it between tasks so we never
            # start a new task after a stop was requested.
            if stop_event is not None and stop_event.is_set():
                self._record_cancel(ctx)
                raise GoalCancelled(ctx.goal.id)

            ready_tasks = ctx.plan.get_ready_tasks(ctx.completed_tasks)
            pending_tasks = [t for t in ctx.plan.tasks if t.status == TaskStatus.PENDING]

            if not ready_tasks and not pending_tasks:
                break  # All done

            if not ready_tasks and pending_tasks:
                # No task can start. Distinguish the two genuinely different
                # causes: (a) a dependency FAILED -- that is not a deadlock, it
                # is a real upstream failure and the message must say so;
                # (b) the dependency graph is actually cyclic/unresolvable.
                # Statuses must be read from ONE snapshot: mutating a task to
                # FAILED inside this loop would otherwise make the next pending
                # task look like it failed because of a dependency, turning a
                # genuine cycle into a misleading "依赖任务失败".
                statuses = {t.id: t.status for t in ctx.plan.tasks}
                for task in pending_tasks:
                    failed_deps = [
                        dep for dep in ctx.plan.tasks
                        if dep.id in task.dependencies
                        and statuses.get(dep.id) in (TaskStatus.FAILED, TaskStatus.RETRYING)
                    ]
                    if failed_deps:
                        names = "、".join(dep.name for dep in failed_deps)
                        task.error = f"依赖任务失败（任务 {names}）"
                    else:
                        task.error = "Circular dependency or deadlock detected"
                    task.status = TaskStatus.FAILED
                    ctx.failed_tasks.add(task.id)
                    self._journal_event(
                        task,
                        "task_failed",
                        ctx.execution_id,
                        task_id=task.id,
                        goal_id=task.goal_id,
                        error=task.error,
                    )
                    publish_event(
                        type="task_failed",
                        source="execution_kernel",
                        data=_with_agent(
                            {"task_id": task.id, "goal_id": task.goal_id,
                             "error": task.error},
                            _event_agent_id(goal=ctx.goal, task=task),
                            ctx.goal.correlation_id),
                        correlation_id=ctx.goal.correlation_id,
                        scope=EventScope(task.scope),
                        priority=EventPriority.CRITICAL,
                    )
                self._notify_progress(on_task_progress, ctx.plan)
                break

            # Execute the ready wave concurrently. Tasks with no dependency run
            # at the same time (bounded by JARVIS_EXECUTION_MAX_PARALLEL), while
            # dependent tasks still wait for their predecessors -- the plan's DAG
            # semantics are unchanged.
            try:
                max_parallel = int(os.environ.get("JARVIS_EXECUTION_MAX_PARALLEL", "4"))
            except (TypeError, ValueError):
                max_parallel = 4
            max_parallel = bounded_workers(max_parallel, default=4)
            workers = min(max_parallel, len(ready_tasks))
            first_error: Optional[BaseException] = None
            executor = ThreadPoolExecutor(
                max_workers=workers, thread_name_prefix=f"goal-{ctx.goal.id}"
            )
            try:
                futures = [
                    # worker 线程默认**不继承** ContextVar：裸 submit 会让
                    # KERNEL_ACTION_CORRELATION_ID 在任务线程里为空，execution.execute
                    # 的审计事件退回随机 id，goal -> action 的链路在并发路径上悄然断开
                    # （串行路径看不出问题）。逐次复制调用方上下文再 run。
                    executor.submit(
                        contextvars.copy_context().run,
                        self._execute_task_attributed,
                        ctx,
                        task,
                        verification_criteria,
                        stop_event,
                        on_task_progress,
                    )
                    for task in ready_tasks
                ]
                for future in as_completed(futures):
                    try:
                        future.result()
                    except BaseException as exc:  # noqa: BLE001 - re-raised below
                        if first_error is None:
                            first_error = exc
                        else:
                            logger.error("parallel task failed: %s", exc)
            finally:
                # Waiting here is intentional: a goal must not be reported
                # finished while a worker is still writing an artifact.
                executor.shutdown(wait=True, cancel_futures=True)
            if first_error is not None:
                raise first_error

        if iteration >= max_iterations:
            # Timeout
            for task in ctx.plan.tasks:
                if task.status == TaskStatus.PENDING:
                    task.status = TaskStatus.FAILED
                    task.error = "Execution timeout"
                    ctx.failed_tasks.add(task.id)
            self._notify_progress(on_task_progress, ctx.plan)

    def _verify_or_rebuild_checkpoint(
        self, execution_id: str, done: Set[str]
    ) -> None:
        """Verify the journal checkpoint prefix; rebuild it when missing/corrupt.

        The journal events are the truth, so a rebuild loses nothing — but a
        missing/corrupt checkpoint must never pass silently: it is logged at
        ERROR (corrupt) / WARNING (missing, with completed work behind it) so
        the crash that damaged it stays visible, and the rebuild itself is a
        durable checkpoint row. A fresh execution (no completions, no
        checkpoint) is the normal case and logs nothing.
        """
        if self.journal is None:
            return
        try:
            self.journal.verify_checkpoint(execution_id)
        except CheckpointMissingError:
            if done:
                logger.warning(
                    "execution %s has %d completed task(s) but no checkpoint; "
                    "rebuilding the checkpoint from the journal replay",
                    execution_id,
                    len(done),
                )
                try:
                    self.journal.rebuild_checkpoint(execution_id)
                except Exception:  # noqa: BLE001 - 续跑不被检查点重建拖垮
                    logger.exception(
                        "checkpoint rebuild failed for %s", execution_id
                    )
        except CheckpointCorruptError as exc:
            logger.error(
                "execution %s checkpoint is corrupt (%s); rebuilding it from "
                "the journal replay — completed tasks are NOT re-run",
                execution_id,
                exc,
            )
            try:
                self.journal.rebuild_checkpoint(execution_id)
            except Exception:  # noqa: BLE001 - 续跑不被检查点重建拖垮
                logger.exception("checkpoint rebuild failed for %s", execution_id)

    def _adopt_journaled_progress(self, ctx: ExecutionContext) -> int:
        """把 journal 里已完成的任务直接标成 COMPLETED —— 崩溃续跑的核心。

        匹配依据是 **task 名字**而不是 id：id 每次都由 uuid4 生成，跨进程必然
        对不上；而 `GoalDecomposer` 对同一段目标描述是确定性的，名字稳定。

        返回跳过的任务数，并在 ctx 里放一个标明来自 journal 的 ActionResult，
        使后续 Verifier 看到的形状与真实执行一致（不是空成功，是「已恢复」）。

        TOOL-04 语义（定死，2026-11-08）
        ------------------------------
        * 只有 ``task_started``、没有 ``task_exec_started``：任务「已领取但执行尚未
          开始」，此时不可能有任何副作用 —— **允许自动重跑**。
        * 有 ``task_exec_started``（带 ``exec_started_at``）且能力非幂等：副作用
          可能已经发生，**必须转人工确认，不许自动重跑**。
        * 有 ``task_exec_started`` 但能力天然幂等（``file_write`` / 纯计算 / 只读）：
          重跑得到同一结果，**允许自动重跑**。
        * 人工显式重试（``ctx.explicit_retry_names``）：视为已确认，允许执行一次，
          并释放「已占坑但无结果」的幂等账（键不变）。
        """
        execution_id = ctx.execution_id or ctx.goal.id
        assert self.journal is not None and execution_id
        ctx.execution_id = execution_id
        done = self.journal.completed_task_names(execution_id)
        self._verify_or_rebuild_checkpoint(execution_id, done)
        artifacts = self.journal.completed_task_artifacts(execution_id)
        events = self.journal.events(execution_id)
        started = {
            ev.task_name
            for ev in events
            if ev.event_type == "task_started" and ev.task_name
        } - done
        #: 真正调用过执行器的任务 —— 「副作用可能已经发生」的分界线。
        exec_started = {
            ev.task_name
            for ev in events
            if ev.event_type == "task_exec_started" and ev.task_name
        } - done

        resumed = 0
        for task in ctx.plan.tasks:
            if task.status != TaskStatus.PENDING:
                continue
            if task.name in ctx.explicit_retry_names and self.journal is not None:
                # 显式重试 = 人工已经确认「可以再跑一次」。释放「已占坑但无结果」的
                # 旧账，允许本次真正执行；键本身不变，仍是同一个 action id / 幂等键。
                self.journal.release_idempotency(
                    make_action_id(task.goal_id, task.name)
                )
            if task.name not in done:
                if task.name in started and task.name not in ctx.explicit_retry_names:
                    # TOOL-04 语义（定死，2026-11-08）：
                    #  1) 任务已领取但执行尚未开始（只有 task_started，没有
                    #     task_exec_started）-> 没有任何副作用，允许重跑；
                    #  2) 执行已开始且能力天然幂等（file_write / 纯计算 / 只读）
                    #     -> 重跑得到同一结果，允许重跑；
                    #  3) 执行已开始且能力非幂等 -> 结果未知，必须转人工确认，
                    #     不许自动重跑（TOOL-05 的核心诉求）。
                    if (
                        task.name not in exec_started
                        or capability_is_reentrant(task.capability_id)
                    ):
                        self._journal_event(
                            task,
                            "task_requeued",
                            execution_id,
                            task_id=task.id,
                            goal_id=task.goal_id,
                            capability_id=task.capability_id,
                            reason=(
                                "no_exec_started"
                                if task.name not in exec_started
                                else "reentrant_capability"
                            ),
                        )
                        continue
                    task.status = TaskStatus.FAILED
                    task.error = (
                        "执行中断：结果未知（该任务已开始执行但没有完成记录），"
                        "已停止自动重跑；请人工确认后再决定是否重试该任务"
                    )
                    task.completed_at = utc_now()
                    ctx.failed_tasks.add(task.id)
                    self._journal_event(
                        task,
                        "task_interrupted_unknown",
                        execution_id,
                        task_id=task.id,
                        goal_id=task.goal_id,
                        capability_id=task.capability_id,
                        error=task.error,
                    )
                continue

            # DEFECT E -- "it finished once" is NOT "it is still finished".
            #
            # Previously ANY name match was stamped COMPLETED with a synthetic
            # success=True ActionResult and zero evidence, so an artifact that
            # had since been deleted (or never flushed) was reported as done and
            # the goal declared complete over work that is not there.
            #
            # Now a claim is only reclaimable when it is PROVEN:
            #  * the task declared an artifact  -> the file must still exist and
            #    be non-empty, else we do NOT reclaim (it stays PENDING and
            #    re-executes, which is what actually restores the artifact);
            #  * the task declared no artifact  -> there is no persistent side
            #    effect that could have gone away, so there is nothing to prove.
            #    Note this is NOT the same as "verified"; it is "nothing was
            #    claimed", and it is kept distinct so the two are never conflated.
            declared_path = artifacts.get(task.name)
            still_there = artifact_currently_exists(declared_path)
            if still_there is False:
                # Proven ABSENT -- refuse the claim. Leaving it PENDING means it
                # re-runs, which is the only way the missing artifact comes back.
                self._journal_event(
                    task,
                    "journal_claim_unverified",
                    ctx.execution_id,
                    task_id=task.id,
                    goal_id=task.goal_id,
                    artifact_path=declared_path,
                    reason="declared artifact missing or empty on resume",
                )
                continue

            task.status = TaskStatus.COMPLETED
            task.started_at = task.started_at or utc_now()
            task.completed_at = utc_now()
            task.result = {"restored_from_journal": True}
            ctx.completed_tasks.add(task.id)
            ctx.task_results[task.id] = ActionResult(
                action_id=f"restored:{task.id}",
                success=True,
                output={
                    "restored_from_journal": True,
                    "task_name": task.name,
                    # Honest provenance of HOW this was accepted back:
                    # "verified" (artifact proved present) vs "unverifiable"
                    # (nothing was declared, so nothing could be checked).
                    "resume_basis": (
                        "artifact_verified" if still_there is True
                        else "no_artifact_declared"
                    ),
                    "artifact_path": declared_path,
                },
                duration_ms=0,
            )
            resumed += 1
        return resumed

    def _journal_event(
        self, task: Task, event_type: str, execution_id: Optional[str] = None, **payload: Any
    ) -> None:
        """写一条任务级事件 —— journal 未挂载时必须是彻底的 no-op。

        ``execution_id`` 必须由调用方从自己的 ``ExecutionContext`` 传进来；
        绝不读实例字段，否则并发目标会把事件写到别人的执行记录下。
        未显式传入时用 ``task.goal_id``（journal 的 execution id 就是 goal id）：
        这是该任务天然且唯一的归属，仍然与"当前引擎正在跑哪个目标"无关。
        """
        if self.journal is None:
            return
        execution_id = execution_id or task.goal_id
        if not execution_id:
            return
        self.journal.record(execution_id, event_type, task_name=task.name, **payload)

    def _record_cancel(self, ctx: ExecutionContext) -> None:
        """Write a goal-level CANCELLED marker to the journal (no-op if unjournaled).

        同时发 execution_cancelled 事件（吉祥物 idle 生产者：用户中止
        后员工回待命；waiting/blocked 锁定不由此退出，引擎规则管）。
        """
        publish_event(
            type="execution_cancelled",
            source="execution_kernel",
            data=_with_agent(
                {"goal_id": ctx.goal.id,
                 "completed": len(ctx.completed_tasks),
                 "failed": len(ctx.failed_tasks)},
                _event_agent_id(goal=ctx.goal), ctx.goal.correlation_id),
            correlation_id=ctx.goal.correlation_id,
            scope=EventScope(ctx.goal.scope),
        )
        execution_id = ctx.execution_id or ctx.goal.id
        if self.journal is None or not execution_id:
            return
        try:
            self.journal.record(
                execution_id,
                "execution_cancelled",
                status="cancelled",
                completed=len(ctx.completed_tasks),
                failed=len(ctx.failed_tasks),
            )
        except Exception:
            # Journal write must never crash a cancellation.
            pass

    def _record_task_artifacts(
        self, task: Task, result: Any, execution_id: Optional[str]
    ) -> None:
        """把本任务声明的产物写入旁路索引（``artifact_index=None`` 时彻底 no-op）。

        索引是观测旁路，不是执行依赖：任何异常（导入失败、磁盘满、库损坏）都
        只记警告，绝不把一次已经成功的执行改判为失败。

        ``execution_id`` 由调用方传 ``ctx.goal.id``：与 journal 的确定性
        ``execution_id = goal.id`` 同一口径，且**不接 journal 时也不丢归属**。
        """
        if self.artifact_index is None:
            return
        try:
            # 内核层不得反向 import AI 应用层（分层门禁 B1，
            # `.semgrep/jarvis.yml` 的 jarvis-kernel-imports-ai-layer；
            # 文本护栏 tests/test_execution_tool_bridge.py 同禁）。工作区根的
            # 解析由索引模块自己完成（``workspace=None`` 时它自己取），
            # 内核只传事实（output/ids），不把应用层依赖带进来。

            # 与执行链同一口径：归属不成立的 agent 不许写进索引（否则索引会
            # 替一个不存在的执行者背书，正是 COMPLETED_UNATTRIBUTED 要防的事）。
            agent_id = None
            if isinstance(result.output, dict) and (
                result.output.get("agent_attribution") != "unattributed"
            ):
                agent_id = task.assigned_agent

            self.artifact_index.record_from_task_output(
                workspace=None,
                output=result.output,
                execution_id=execution_id,
                goal_id=task.goal_id,
                correlation_id=task.correlation_id,
                task_id=task.id,
                task_name=task.name,
                capability_id=task.capability_id,
                agent_id=agent_id,
                # journal.record() 不返回 seq，这里不编造序号。
                journal_seq=None,
            )
        except Exception as exc:  # noqa: BLE001 - 旁路失败不得上升为主流程失败
            logger.warning(
                "artifact index write failed (task=%s, goal=%s): %s",
                task.id, task.goal_id, exc,
            )

    @staticmethod
    def _tasks_from_pinned_specs(
        goal: Goal, specs: Sequence[Dict[str, Any]]
    ) -> List[Task]:
        """用调用方给的原计划快照重建任务（崩溃恢复场景，不再重新拆解）。

        保留原 ``id`` 与 ``dependencies``，让日志/产物里完成的任务仍能按名
        被采纳；``status`` 一律回到 PENDING，完成度由 journal 决定。
        """
        # Execution-check-c: recovery specs are a read surface.
        # An evil/non-dict spec crashed with its own hook, a
        # bare-string dependency iterated characters, duplicate
        # names both adopted one journal completion (the second
        # task never ran), and namespace/leet name/capability
        # spellings rode beside the bare identity.  Shadow keys
        # are the same field; conflicts refuse the snapshot.
        if type(specs) not in (list, tuple):
            raise ValueError("重试计划快照缺少任务名或能力 id")
        tasks: List[Task] = []
        seen_names = set()
        for spec in list(specs)[:10000]:
            fields = _spec_fields_or_none(spec)
            if fields is None:
                raise ValueError("重试计划快照缺少任务名或能力 id")
            name = _task_name_or_none(fields.get("name"))
            capability_raw = fields.get("capability_id")
            alias = fields.get("capability")
            if capability_raw is not None and alias is not None \
                    and capability_raw != alias:
                raise ValueError("重试计划快照缺少任务名或能力 id")
            capability = _capability_label_or_empty(
                capability_raw if capability_raw is not None else alias)
            if not name or not capability:
                raise ValueError("重试计划快照缺少任务名或能力 id")
            if name.casefold() in seen_names:
                raise ValueError("重试计划快照任务名重复")
            seen_names.add(name.casefold())
            description = fields.get("description")
            tasks.append(Task(
                id=_executor_label_or_empty(fields.get("id"))
                or str(uuid.uuid4()),
                goal_id=goal.id,
                name=name,
                description=description
                if type(description) is str and description else name,
                capability_id=capability,
                dependencies=_label_list_or_empty(
                    fields.get("dependencies")),
                inputs=_json_safe_inputs(fields.get("inputs")),
                scope=goal.scope,
                max_retries=_max_retries_or_default(
                    fields.get("max_retries")),
                timeout_seconds=_timeout_or_default(
                    fields.get("timeout_seconds")),
            ))
        return tasks

    @staticmethod
    def _task_snapshots(plan: Any) -> List[Dict[str, Any]]:
        """Serialize every plan task into the SAME shape ``GET /v1/goals/{id}``
        already returns (see ``AIStateManager._result_to_dict``).

        One contract for both the incremental and the terminal snapshot means a
        UI never has to branch on "is this still running". Values are kept
        JSON-safe here (datetimes stringified, results truncated) because this
        list is written to disk by the caller while execution continues.
        """
        # Execution-check-c: direct assignment after Task
        # construction bypassed its shape judgement, so a
        # labelled error and a namespace assigned_agent rode
        # the snapshot written to disk.  Read surfaces judge
        # again, through the same authority.
        out: List[Dict[str, Any]] = []
        tasks = getattr(plan, "tasks", None)
        for t in list(tasks)[:10000] if isinstance(
                tasks, (list, tuple)) else []:
            if not isinstance(t, Task):
                continue
            assigned = _optional_label_or_none(t.assigned_agent)
            out.append({
                "id": _executor_label_or_empty(t.id),
                "name": _bounded_text_or_empty(t.name, _MAX_NAME),
                "description": _bounded_text_or_empty(
                    t.description, _MAX_DESCRIPTION),
                "status": _enum_or_default(
                    t.status, TaskStatus, TaskStatus.PENDING).value,
                "capability_id": _capability_label_or_empty(
                    t.capability_id),
                "assigned_agent": assigned if assigned else None,
                "inputs": _json_safe_inputs(t.inputs),
                "dependencies": _label_list_or_empty(t.dependencies),
                "max_retries": _max_retries_or_default(t.max_retries),
                "attempt_count": _retry_count_or_zero(getattr(t, "attempt_count", 0)),
                "error_code": _error_code_or_none(
                    getattr(t, "error_code", None)),
                "retryable": _retryable_or_none(
                    getattr(t, "retryable", None)),
                "timeout_seconds": _timeout_or_default(t.timeout_seconds),
                "result": task_result_text(t.result)[:500] if t.result else None,
                "error": _redacted_text_or_empty(t.error) or None,
                "started_at": str(t.started_at) if t.started_at else None,
                "completed_at": str(t.completed_at) if t.completed_at else None,
            })
        return out

    def _notify_progress(
        self,
        callback: Optional[Callable[[List[Dict[str, Any]]], None]],
        plan: Any,
    ) -> None:
        """Hand a task snapshot to the caller. Never allowed to break a goal."""
        if callback is None or plan is None:
            return
        try:
            with self._progress_lock:
                callback(self._task_snapshots(plan))
        except Exception as exc:  # noqa: BLE001 - progress is an observer
            logger.warning("task progress callback failed: %s", exc)

    @staticmethod
    def _task_inputs(ctx: ExecutionContext, task: Task) -> Dict[str, Any]:
        """Task inputs plus the REAL outputs of its dependencies.

        A synthesis task cannot produce a grounded conclusion if it cannot see
        what the upstream research task actually returned. We inject the
        dependency outputs under ``upstream`` without mutating ``task.inputs``
        (so retries and snapshots stay stable; executors that ignore extra keys
        keep working).
        """
        # Execution-check-c: a shadow "Upstream" input rode
        # beside the real upstream, duplicate dependencies
        # duplicated entries, and labelled/bank output rode
        # downstream verbatim.  Judged inputs, one entry per
        # dependency, cleaned output.
        judged = _inputs_or_none(task.inputs) or {}
        inputs: Dict[str, Any] = {
            key: value for key, value in judged.items()
            if not (type(key) is str
                    and key.strip().casefold() == "upstream")
        }
        dependencies = _label_list_or_empty(task.dependencies)
        if not dependencies:
            return inputs
        upstream: List[Dict[str, Any]] = []
        for dependency_id in dependencies:
            dependency = ctx.plan.get_task(dependency_id)
            if dependency is None:
                continue
            result = ctx.task_results.get(dependency_id)
            if result is None or not result.success:
                continue
            output = result.output
            upstream.append(
                {
                    "task": _bounded_text_or_empty(
                        dependency.name, _MAX_NAME),
                    "capability": _capability_label_or_empty(
                        dependency.capability_id),
                    "output": _clean_mapping_or_empty(output)
                    if isinstance(output, dict)
                    else _clean_value_or_none(output),
                }
            )
        if upstream:
            inputs["upstream"] = upstream
        return inputs

    def _execute_task_attributed(
        self,
        ctx: ExecutionContext,
        task: Task,
        verification_criteria: Optional[Dict[str, Any]] = None,
        stop_event: Optional[threading.Event] = None,
        on_task_progress: Optional[Callable[[List[Task]], None]] = None,
    ) -> None:
        """给任务内的动作打上「哪个员工、哪个任务、哪条 goal」再执行。

        全权模式下员工/定时任务自己触发的动作不再被拦，事后能不能说清
        「谁干的」全靠这层归属。``assigned_agent`` 是拆解器/点名指派留下的
        员工标识；没有就记 None，绝不拿用户身份顶替（principal_class 固定
        ``SYSTEM_PRINCIPAL``）。
        """
        with task_attribution(
            employee=task.assigned_agent,
            task_id=task.id,
            goal_id=task.goal_id,
        ):
            self._execute_task(
                ctx, task, verification_criteria, stop_event, on_task_progress
            )

    def _execute_task(
        self,
        ctx: ExecutionContext,
        task: Task,
        verification_criteria: Optional[Dict[str, Any]] = None,
        stop_event: Optional[threading.Event] = None,
        on_task_progress: Optional[Callable[[List[Dict[str, Any]]], None]] = None,
    ) -> None:
        """Execute a single task with retries."""
        task.status = TaskStatus.RUNNING
        task.started_at = utc_now()
        # Join the goal's correlation chain so task lifecycle events are
        # traceable end to end (Definition Lock section 112).
        task.correlation_id = ctx.goal.correlation_id
        # Queue → running is the transition a UI renders as "this card is now
        # moving"; emit it before any work starts.
        self._notify_progress(on_task_progress, ctx.plan)

        # 先记 task_started 再动手：崩溃时才能知道「当时正在跑哪个任务」，
        # 以及区分「从没开始」和「开始了但没完成」——后者可能需要人工看一眼副作用。
        self._journal_event(task, "task_started", ctx.execution_id, task_id=task.id, goal_id=task.goal_id)

        publish_event(
            type="task_started",
            source="execution_kernel",
            data=_with_agent(
                {"task_id": task.id, "goal_id": task.goal_id,
                 "name": task.name},
                _event_agent_id(goal=ctx.goal, task=task),
                task.correlation_id),
            correlation_id=task.correlation_id,
            scope=EventScope(task.scope),
        )

        # Create action. ARM1: carry the assigned agent across the Action
        # boundary so it actually reaches the executor (previously it stopped at
        # the Task dataclass and was physically unable to influence execution).
        # Deterministic action id = stable idempotency key. Task ids are uuid4
        # per run and are NOT stable across restarts; goal id + task name are
        # (the decomposer/retry snapshot preserves both), so derive the key
        # from them. Same task + same attempt => same key on replay.
        action = Action(
            id=make_action_id(task.goal_id, task.name, task.retry_count),
            task_id=task.id,
            capability_id=task.capability_id,
            capability_namespace=task.capability_namespace,
            inputs=self._task_inputs(ctx, task),
            correlation_id=task.correlation_id,
            scope=task.scope,
            timeout_seconds=task.timeout_seconds,
            assigned_agent=task.assigned_agent,
            agent_claimed=task.agent_claimed,
            execution_id=ctx.execution_id,
            avatar_agent_id=_event_agent_id(goal=ctx.goal, task=task),
        )

        # TOOL-04: ``task_started`` 只表示「任务被领取」，不代表副作用已经开始。
        # 真正调用执行器之前再落一条 ``task_exec_started``（带 exec_started_at）。
        # 恢复时据此区分两件事：
        #  * 只有 task_started        -> 没有任何副作用，允许重跑；
        #  * task_exec_started 且非幂等 -> 结果未知，转人工确认、不许自动重跑。
        exec_started_marked = False

        # Execute with retries
        while task.retry_count <= task.max_retries:
            # Per-goal budget: wall clock + cumulative attempts across ALL tasks.
            with ctx.budget_lock:
                over_deadline = (
                    ctx.deadline_monotonic is not None
                    and time.monotonic() > ctx.deadline_monotonic
                )
                over_attempts = ctx.attempts_used >= ctx.max_total_attempts
                if not (over_deadline or over_attempts):
                    ctx.attempts_used += 1
            if over_deadline or over_attempts:
                reason = (
                    "执行超出时间预算"
                    if over_deadline
                    else "执行超出总尝试次数预算"
                )
                task.status = TaskStatus.FAILED
                task.error = f"{reason}（不重试）：未开始本次尝试"
                task.completed_at = utc_now()
                ctx.failed_tasks.add(task.id)
                self._journal_event(
                    task,
                    "task_budget_exhausted",
                    ctx.execution_id,
                    task_id=task.id,
                    goal_id=task.goal_id,
                    error=task.error,
                )
                publish_event(
                    type="task_failed",
                    source="execution_kernel",
                    data=_with_agent(
                        {"task_id": task.id, "goal_id": task.goal_id,
                         "error": task.error},
                        _event_agent_id(goal=ctx.goal, task=task),
                        task.correlation_id),
                    correlation_id=task.correlation_id,
                    scope=EventScope(task.scope),
                    priority=EventPriority.CRITICAL,
                )
                self._notify_progress(on_task_progress, ctx.plan)
                return
            # Honour a stop request before each attempt.
            if stop_event is not None and stop_event.is_set():
                self._record_cancel(ctx)
                raise GoalCancelled(ctx.goal.id)
            if not exec_started_marked:
                self._journal_event(
                    task,
                    "task_exec_started",
                    ctx.execution_id,
                    task_id=task.id,
                    goal_id=task.goal_id,
                    capability_id=task.capability_id,
                    exec_started_at=utc_now().isoformat(),
                )
                exec_started_marked = True
            task.attempt_count += 1
            result = self.executor.execute(action)
            ctx.task_results[task.id] = result
            task.error_code = getattr(result, "error_code", None)
            task.retryable = getattr(result, "retryable", None)

            if result.success:
                # ARM1 honesty: the side effects are real, but if the task was
                # attributed to an agent that could not be resolved, do NOT
                # record it as an ordinary COMPLETED task -- that is exactly the
                # "ghost id still completes cleanly" defect. Record it as
                # UNATTRIBUTED: the work happened, the claimed performer did not
                # exist. The task still counts as completed for the goal (the
                # bytes are on disk) so we never fake a failure either.
                _unattributed = (
                    isinstance(result.output, dict)
                    and result.output.get("agent_attribution") == "unattributed"
                )
                task.status = (
                    TaskStatus.COMPLETED_UNATTRIBUTED
                    if _unattributed
                    else TaskStatus.COMPLETED
                )
                task.result = result.output
                task.completed_at = utc_now()
                ctx.completed_tasks.add(task.id)
                artifact_path = artifact_path_from_output(result.output)
                # 副作用已发生，但「执行过」不等于「完成」。先记 task_executed；
                # 只有验证通过后才写 task_completed —— 崩溃恢复只认
                # task_completed，否则一个验证失败的任务会被当成已完成收养。
                self._journal_event(
                    task,
                    "task_executed",
                    ctx.execution_id,
                    task_id=task.id,
                    goal_id=task.goal_id,
                    artifact_path=artifact_path,
                )

                # Verify
                verification = self.verifier.verify(task, result, verification_criteria)
                ctx.verification_results[task.id] = verification

                if verification.replan_required:
                    # 验证未通过 = 没有交付。子任务与目标必须一起降级，
                    # 不能留下 state=completed + summary「均已产出」。
                    task.status = TaskStatus.FAILED
                    ctx.completed_tasks.discard(task.id)
                    ctx.failed_tasks.add(task.id)
                    reason = (
                        verification.feedback
                        or (verification.details or {}).get("reason")
                        or ""
                    )
                    detail = (
                        f"（{getattr(verification.result, 'value', verification.result)}，"
                        f"得分 {verification.score:.2f}）"
                    )
                    task.error = "验证未通过" + detail + (
                        f"：{reason}" if reason else ""
                    )
                    task.completed_at = utc_now()
                    self._journal_event(
                        task,
                        "task_verification_failed",
                        ctx.execution_id,
                        task_id=task.id,
                        goal_id=task.goal_id,
                        error=task.error,
                        artifact_path=artifact_path,
                    )
                    # 也让重启路径的 failed_task_names 看到它。
                    self._journal_event(
                        task,
                        "task_failed",
                        ctx.execution_id,
                        task_id=task.id,
                        goal_id=task.goal_id,
                        error=task.error,
                    )
                    publish_event(
                        type="task_failed",
                        source="execution_kernel",
                        data=_with_agent({
                            "task_id": task.id,
                            "goal_id": task.goal_id,
                            "error": task.error,
                            "verification": getattr(
                                verification.result, "value", str(verification.result)
                            ),
                        }, _event_agent_id(goal=ctx.goal, task=task),
                            task.correlation_id),
                        correlation_id=task.correlation_id,
                        scope=EventScope(task.scope),
                        priority=EventPriority.CRITICAL,
                    )
                    self._notify_progress(on_task_progress, ctx.plan)
                    return

                # 验证通过后才是真正的完成：此时写 task_completed。
                self._journal_event(
                    task,
                    "task_completed",
                    ctx.execution_id,
                    task_id=task.id,
                    goal_id=task.goal_id,
                    artifact_path=artifact_path,
                )

                # 检查点：每 N 个完成写一次水位（默认 100）。写失败绝不拖垮
                # 任务本身 —— 事件已落盘，检查点只是水位，下次完成/终态还会再写。
                if self.journal is not None:
                    try:
                        self.journal.record_completion_checkpoint(
                            ctx.execution_id,
                            interval=self.checkpoint_interval,
                            total_expected=len(ctx.plan.tasks) if ctx.plan else None,
                        )
                    except Exception:  # noqa: BLE001 - 检查点是旁路水位
                        logger.warning(
                            "checkpoint write failed for execution %s",
                            ctx.execution_id,
                            exc_info=True,
                        )

                # 旁路：只有验证通过的产物才记录产物归属。
                self._record_task_artifacts(task, result, ctx.goal.id)

                publish_event(
                    type="task_completed",
                    source="execution_kernel",
                    data=_with_agent({
                        "task_id": task.id,
                        "goal_id": task.goal_id,
                        "verification": verification.result.value,
                        "score": verification.score,
                    }, _event_agent_id(goal=ctx.goal, task=task),
                        task.correlation_id),
                    correlation_id=task.correlation_id,
                    scope=EventScope(task.scope),
                )
                self._notify_progress(on_task_progress, ctx.plan)
                return

            if result.timed_out:
                # 超时不重试：重试只会把 1 次超时放大成 4 次。
                break

            if getattr(result, "retryable", None) is False:
                # 结构化不可重试（如未连模型）：停重试，原因原样
                # 上屏，绝不烧满次数再被「重试耗尽」覆盖。
                break

            # Retry
            task.retry_count += 1
            if task.retry_count <= task.max_retries:
                task.status = TaskStatus.RETRYING
                publish_event(
                    type="task_retrying",
                    source="execution_kernel",
                    data=_with_agent(
                        {"task_id": task.id, "attempt": task.retry_count,
                         "max": task.max_retries},
                        _event_agent_id(goal=ctx.goal, task=task),
                        task.correlation_id),
                    correlation_id=task.correlation_id,
                    scope=EventScope(task.scope),
                    priority=EventPriority.HIGH,
                )
                self._notify_progress(on_task_progress, ctx.plan)

        # All retries exhausted - preserve the root cause of the last
        # failed attempt alongside the exhaustion notice.
        last_result = ctx.task_results.get(task.id)
        raw_cause = (last_result.error if last_result and last_result.error
                     else "unknown error")
        root_cause = humanize_executor_error(raw_cause)
        task.status = TaskStatus.FAILED
        if getattr(task, "retryable", None) is False:
            # 不可重试失败：原因本身就是完整说明（如去连接模型），
            # 不加尝试次数/重试耗尽尾巴覆盖它。
            task.error = root_cause
        else:
            # 人话在前；括号里只放真实发生过的尝试次数，不能把
            # max_retries 说成「已重试 N 次」（超时不重试，实际 1 次）。
            attempts = task.attempt_count or min(
                task.retry_count + 1, task.max_retries + 1)
            if task.retry_count >= task.max_retries:
                tail = f"（重试耗尽：Max retries ({task.max_retries}) exceeded）"
            else:
                tail = ""
            task.error = f"任务执行失败（已尝试 {attempts} 次）：{root_cause}{tail}"
        logger.warning(
            "evt=task_failed task_id=%s capability=%s raw_error=%s",
            task.id, task.capability_id, raw_cause,
        )
        task.completed_at = utc_now()
        ctx.failed_tasks.add(task.id)
        self._journal_event(
            task, "task_failed", ctx.execution_id, task_id=task.id, goal_id=task.goal_id, error=task.error
        )

        publish_event(
            type="task_failed",
            source="execution_kernel",
            data=_with_agent(
                {"task_id": task.id, "goal_id": task.goal_id,
                 "error": task.error},
                _event_agent_id(goal=ctx.goal, task=task),
                task.correlation_id),
            correlation_id=task.correlation_id,
            scope=EventScope(task.scope),
            priority=EventPriority.CRITICAL,
        )
        self._notify_progress(on_task_progress, ctx.plan)

    @kernel_action("execution.create_checkpoint")
    def create_checkpoint(self, ctx: ExecutionContext) -> Dict[str, Any]:
        """Create execution checkpoint for rollback."""
        # Execution-check-c: raw __dict__ serialization rode
        # labelled/bank output and feedback into the checkpoint
        # verbatim.  Judged shapes only, same authority as the
        # snapshot read surface.
        def _result_row(v: Any) -> Dict[str, Any]:
            output = getattr(v, "output", None)
            return {
                "action_id": _executor_label_or_empty(
                    getattr(v, "action_id", None)),
                "success": _flag_or_false(getattr(v, "success", None)),
                "output": _clean_mapping_or_empty(output)
                if isinstance(output, dict)
                else _clean_value_or_none(output),
                "error": _error_text_or_none(getattr(v, "error", None)),
                "duration_ms": _non_negative_int_or_zero(
                    getattr(v, "duration_ms", 0)),
                "retry_count": _non_negative_int_or_zero(
                    getattr(v, "retry_count", 0)),
                "error_code": _error_code_or_none(
                    getattr(v, "error_code", None)),
                "retryable": _retryable_or_none(
                    getattr(v, "retryable", None)),
                "timed_out": _flag_or_false(
                    getattr(v, "timed_out", None)),
                "replayed": _flag_or_false(
                    getattr(v, "replayed", None)),
            }

        def _verification_row(v: Any) -> Dict[str, Any]:
            return {
                "task_id": _executor_label_or_empty(
                    getattr(v, "task_id", None)),
                "result": _enum_or_default(
                    getattr(v, "result", None), VerifyResult,
                    VerifyResult.UNVERIFIED).value,
                "score": _score_or_zero(getattr(v, "score", 0)),
                "details": _clean_mapping_or_empty(
                    getattr(v, "details", None)),
                "feedback": _redacted_text_or_empty(
                    getattr(v, "feedback", None)),
                "replan_required": _flag_or_false(
                    getattr(v, "replan_required", None)),
                "escalation_required": _flag_or_false(
                    getattr(v, "escalation_required", None)),
            }

        checkpoint = {
            "id": str(uuid.uuid4())[:8],
            "timestamp": utc_now().isoformat(),
            "goal_id": _executor_label_or_empty(ctx.goal.id),
            "plan_id": _executor_label_or_empty(ctx.plan.id),
            "completed_tasks": _label_list_or_empty(
                ctx.completed_tasks),
            "failed_tasks": _label_list_or_empty(ctx.failed_tasks),
            "task_results": {
                label: _result_row(v)
                for k, v in list(ctx.task_results.items())[:10000]
                if (label := _executor_label_or_none(k)) is not None
                and isinstance(v, ActionResult)},
            "verification_results": {
                label: _verification_row(v)
                for k, v in list(
                    ctx.verification_results.items())[:10000]
                if (label := _executor_label_or_none(k)) is not None
                and isinstance(v, VerificationResult)},
        }
        ctx.checkpoints.append(checkpoint)
        return checkpoint


# Convenience functions
def create_execution_engine(
    scope: str = "L1",
    journal: Optional[ExecutionJournal] = None,
) -> ExecutionEngine:
    """Factory function to create ExecutionEngine."""
    return ExecutionEngine(scope=scope, journal=journal)


def execute_goal(
    natural_language: str,
    scope: str = "L1",
    plan_mode: str = "auto"
) -> ExecutionContext:
    """Convenience function to execute a goal."""
    goal = Goal(
        id=str(uuid.uuid4())[:8],
        natural_language=natural_language,
        scope=scope,
    )
    engine = create_execution_engine(scope)
    return engine.execute_goal(goal, plan_mode=plan_mode)
