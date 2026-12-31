"""任务台账（Task Ledger）——SQLite 真持久化的任务/子步骤/执行记录。

背景
====
* ``/v1/goals*``（``src/gateway/ai_management.py``）把目标写成
  ``jarvis_goals.json``（热文件 + 归档 JSONL 分片）。它是**执行真源**：
  AgentRuntime / journal / 多进程文件锁 / 损坏隔离 / 中断收敛都绑在这份
  数据上，但"按状态查、按负责人查、分页、执行记录、人工接管"这些台账能力
  它给不了。
* 旧 ``src/api`` 任务内存 scaffold 已删（backend-five11），不再有第二任务面。

本模块提供**独立、可查询的台账真源**（SQLite，WAL）：

* 任务（Task）——一条 = 一个 Goal 的工作单（与 ``AgentRunState`` 的 goal 级
  生命周期一一对应）；
* 子步骤（Step）——执行内核 plan 里的每个 task（真实拆解结果，不造步骤）；
* 执行记录（Run）——状态迁移事件：created / started / finished / failed /
  cancelled / retried / takeover / status_change / migrated。

与 ``jarvis_goals.json`` 的关系（本次定案）
==========================================
**并存 + 写穿透 + 一次性幂等迁移**，本次不替换 goals 的底层存储：

1. goals JSON 仍是执行真源；台账是它的投影，不参与执行调度；
2. ``AIStateManager`` 在创建 / 进度快照 / 终态 / 重试 / 中止处调用
   :meth:`TaskLedger.sync_goal` 写穿透（失败只记日志，不打断执行）；
3. :meth:`TaskLedger.migrate_from_goals` 只读旧 JSON 与归档分片，按
   ``(goal_id, step_key)`` upsert，单事务、可重跑、失败回滚；旧文件一字不动，
   回滚 = 删导入行或删 DB 文件，因此**现网数据不会因为迁移而丢**。

七态与现有状态机的映射
======================
统一七态只做投影，不新增第三套状态机（现有 goal 级状态机是
``src/ai/agent_runtime.py::AgentRunState``）：

    待分配 ← created / unknown（且无负责人）
    待执行 ← planning / waiting / pending / planned（有负责人）
    执行中 ← executing / running / retrying
    待审核 ← verifying / reviewing
    已完成 ← completed / completed_unattributed
    失败   ← failed / interrupted / error
    已取消 ← cancelled / stopped / skipped

子步骤用执行内核的 ``TaskStatus`` 走同一张映射表。

Task 五账定版（B-08，2026-12-19，工程内定）
============================================
任务实体 / 状态 / 查询的**唯一权威账 = 本台账**
（``jarvis_tasks.db`` 的 ``tasks`` / ``task_steps`` / ``task_runs``）。
理由：五账中只有它同时有 owner、space_id、assignee、子步骤、执行
记录与统一七态，且 ``/v1/tasks`` 已是工作台查询权威，跨设备 / 总览 /
例程等待任务等读面已迁到它。其余四账是执行域，不是第二套任务账：

1. ``jarvis_goals.json`` —— goal 执行真源，经既有 ``sync_goal``
   投影进台账（不新增双写）；
2. ``src/ai/team_store.py``（``jarvis_team.db`` ``team_tasks``）——
   固定角色队员派活的执行记录；
3. ``src/team/store.py``（``team_tasks.db`` ``team_tasks`` /
   ``team_subtasks`` / ``team_events``）——小队拆解执行记录；
4. 任务墙 ``space_records(kind='space_task')``（company_space.db）——
   Space 待办条目；legacy ``spaces.db`` ``space_tasks`` 只读、写 409。

附加面：旧 ``src/api`` 任务 scaffold 已删（backend-five11）；``task_drafts`` 是任务前置草稿；
``local_jobs`` / ``routines`` 是调度队列（B-09/B-10），
不是任务账。**禁止新 task 表**：新任务实体一律进本台账，登记表
:data:`TASK_LEDGER_AUTHORITY` 为机器可查的唯一登记，守卫测试扫描
``src`` 的 task 类建表语句与登记对账。队员派活 / 小队任务迁入台账
须等价替代 + 数据迁移另批，禁止靠新增双写硬塞。
"""

from __future__ import annotations

import gzip
import hashlib
import json
import logging
import os
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import (
    Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple,
)

from src.common.sqlite_connection import connect_sqlite
from src.common.atomic_write import load_json_file
from src.common.coded_error import CodedError
from src.common.deliverable_value import (
    MAX_ERROR as _MAX_ERROR_TEXT,
    MAX_RESULT as _MAX_RESULT_TEXT,
    artifact_key as _deliverable_key,
    artifact_keys as _deliverable_keys,
    attempt_count_or_zero as _attempt_count,
    bounded_text_or_none as _bounded_text,
    dict_rows as _dict_rows,
    is_review_step as _deliverable_review_step,
    person_id_or_empty as _person_id_value,
    token_or_empty as _token,
)
from src.common.data_paths import workspace_store_path
from src.common.filter_value import enum_filter
from src.common.iso_time import parse_iso_datetime
from src.common.json_codec import loads_or as _json_loads
from src.common.pagination import clamp_limit, clamp_offset
from src.common.sqlite_no_mmap import apply_no_mmap
from src.common.sqlite_store import SqliteTxMixin
from src.common.task_priority import (
    AGING_PROMOTION_SECONDS,
    DEFAULT_PRIORITY,
    PRIORITIES,
    effective_priority,
    normalize_priority,
)

logger = logging.getLogger(__name__)

#: Archive shard line cap (chars), same bound as the skill-audit
#: line cap: a longer line is corruption, never a real entry.
_ARCHIVE_LINE_CAP = 4 * 1024 * 1024

LEDGER_FILENAME = "jarvis_tasks.db"
LEDGER_ENV_VAR = "JARVIS_TASK_LEDGER_DB"
SCHEMA_VERSION = 3

#: B-08 Task 五账唯一权威登记（机器可查；改账必须先改这里并过守卫测试）。
#: role: authority=唯一权威账；execution=执行域（非任务账）；
#: wall=Space 待办墙；legacy_readonly=旧写面已降只读；
#: pre_task=任务前置；scheduling=调度队列（非任务账）。
TASK_LEDGER_AUTHORITY: Dict[str, Dict[str, str]] = {
    "task_ledger": {
        "role": "authority",
        "store": "jarvis_tasks.db: tasks/task_steps/task_runs",
        "write": "sync_goal 投影 + POST /v1/tasks 创建 + 空间/团队视图同步 + 子任务/批量/接管",
        "read": "/v1/tasks（工作台查询权威）",
    },
    "goals_json": {
        "role": "execution",
        "store": "jarvis_goals.json + 归档 JSONL",
        "write": "AIStateManager（goal 执行真源）",
        "read": "/v1/goals*、owner 执行视图；经 sync_goal 投影进台账",
    },
    "ai_team_store": {
        "role": "execution",
        "store": "jarvis_team.db: team_members/team_messages"
                 "（A team_tasks 已删：新装不建，存量观察零+对账零差"
                 "+备份后自动 DROP，观察账本随表删）",
        "write": "队员/队内消息写 jarvis_team.db；任务实体+执行记录"
                 "只写台账 source=team（steps/runs）",
        "read": "/v1/team/members/tasks（台账执行记录；删表前存量只读并入）",
    },
    "team_store": {
        "role": "execution",
        "store": "team_tasks.db: team_tasks/team_subtasks/team_events",
        "write": "小队 dispatcher 执行域；任务实体同步台账 source=team，旧编号保留",
        "read": "/v1/team/tasks（视图）+ /v1/tasks（台账全量）",
    },
    "space_task_wall": {
        "role": "wall",
        "store": "company_space.db: space_records(kind=space_task)",
        "write": "spaces adapter 任务墙视图；同步台账 source=space_wall，旧编号保留",
        "read": "Space 详情任务墙（视图）+ /v1/tasks?space_id=（台账）",
    },
    "legacy_space_tasks": {
        "role": "legacy_readonly",
        "store": "spaces.db: space_tasks",
        "write": "禁止（409 legacy_space_read_only）",
        "read": "legacy Space 只读可见",
    },
    "task_drafts": {
        "role": "pre_task",
        "store": "task_drafts.db: task_drafts",
        "write": "外部渠道草稿落库",
        "read": "确认后转小队任务",
    },
    "task_queue": {
        "role": "scheduling",
        "store": "local_jobs/routines",
        "write": "调度器（B-09/B-10）",
        "read": "调度面",
    },
}


class LedgerStatus(str, Enum):
    """统一七态（台账唯一状态机）。"""

    PENDING_ASSIGNMENT = "pending_assignment"  # 待分配
    PENDING = "pending"                        # 待执行
    RUNNING = "running"                        # 执行中
    REVIEWING = "reviewing"                    # 待审核
    COMPLETED = "completed"                    # 已完成
    FAILED = "failed"                          # 失败
    CANCELLED = "cancelled"                    # 已取消


ALL_STATUSES = tuple(item.value for item in LedgerStatus)
TERMINAL_STATUSES = frozenset({
    LedgerStatus.COMPLETED.value,
    LedgerStatus.FAILED.value,
    LedgerStatus.CANCELLED.value,
})
RETRYABLE_STATUSES = frozenset({LedgerStatus.FAILED.value})
TAKEOVER_STATUSES = frozenset({
    LedgerStatus.PENDING.value,
    LedgerStatus.PENDING_ASSIGNMENT.value,
    LedgerStatus.REVIEWING.value,
    LedgerStatus.FAILED.value,
})

#: goal 级状态（AgentRunState + 网关落盘态）→ 七态
_GOAL_STATE_MAP: Dict[str, LedgerStatus] = {
    "": LedgerStatus.PENDING,
    "created": LedgerStatus.PENDING_ASSIGNMENT,
    "unknown": LedgerStatus.PENDING_ASSIGNMENT,
    "planning": LedgerStatus.PENDING,
    "waiting": LedgerStatus.PENDING,
    "pending": LedgerStatus.PENDING,
    "planned": LedgerStatus.PENDING,
    "queued": LedgerStatus.PENDING,
    "executing": LedgerStatus.RUNNING,
    "running": LedgerStatus.RUNNING,
    "retrying": LedgerStatus.RUNNING,
    "verifying": LedgerStatus.REVIEWING,
    "reviewing": LedgerStatus.REVIEWING,
    "pending_review": LedgerStatus.REVIEWING,
    "completed": LedgerStatus.COMPLETED,
    "completed_unattributed": LedgerStatus.COMPLETED,
    "failed": LedgerStatus.FAILED,
    "interrupted": LedgerStatus.FAILED,
    "error": LedgerStatus.FAILED,
    "cancelled": LedgerStatus.CANCELLED,
    "stopped": LedgerStatus.CANCELLED,
    "skipped": LedgerStatus.CANCELLED,
}

#: 子步骤状态（内核 TaskStatus）→ 七态，与 goal 级共用同一张映射
_STEP_STATE_MAP: Dict[str, LedgerStatus] = dict(_GOAL_STATE_MAP)
_STEP_STATE_MAP.update({
    "draft": LedgerStatus.PENDING,
    "blocked": LedgerStatus.PENDING,
})


def map_goal_state(raw_state: Any) -> LedgerStatus:
    """goal 级状态 → 七态。未知状态按"待执行"如实降级，不猜测成功。"""
    key = str(raw_state or "").strip().lower()
    return _GOAL_STATE_MAP.get(key, LedgerStatus.PENDING)


def map_step_status(raw_state: Any, *, has_assignee: bool = True) -> LedgerStatus:
    """子步骤状态 → 七态。没有负责人且尚未开始的步骤落"待分配"。"""
    key = str(raw_state or "").strip().lower()
    mapped = _STEP_STATE_MAP.get(key, LedgerStatus.PENDING)
    if mapped is LedgerStatus.PENDING and not has_assignee:
        return LedgerStatus.PENDING_ASSIGNMENT
    return mapped


#: 审查子任务标记（自动派审查者落点）：capability_id / status_source /
#: inputs.kind / kind 任一为此值即审查步骤——不是作者、不进步骤计数、
#: 其 artifacts 不是交付物。旧版无标记审查子任务由 task_detail 按
#: review_assigned 事件的 step_key 补标 kind 后再投影。
PEER_REVIEW_KIND = "peer_review"


def _is_review_step(step: Dict[str, Any]) -> bool:
    return _deliverable_review_step(step)


def _artifact_key(item: Any) -> Optional[str]:
    """交付物规范化身份：判定唯一权威 deliverable_value。"""
    return _deliverable_key(item)


def _artifact_keys(value: Any) -> List[str]:
    return _deliverable_keys(value)


def _person_id(value: Any) -> str:
    return _person_id_value(value)


def verification_conclusion(task: Dict[str, Any]) -> Dict[str, Any]:
    """一句话验证结论（主人视角遗留，2026-12-24）。

    纯投影：只读任务详情既有字段（status / artifacts / steps /
    reviews / attempt_count），不写第二份状态、不造证据。
    ``reviews`` 新→旧，条目或为审查结论（verdict）或为 escalate
    裁决（kind=escalation_decision + decision）——裁决参与投影：
    批准接受交付不冒充独立审查通过，拒绝打回不再说等裁定。
    四态诚实口径——没有独立审查 pass 就绝不说「已验证通过」：

    * ``verified_pass`` 已验证通过：已完成、最新事件为 pass、
      有交付证据（规范化交付物或已完成工作步骤）、且 pass 审查者
      非空且与作者集（负责人/创建者/工作步执行者）不交；
    * ``verification_failed`` 验证失败：最新审查 fail、裁决打回
      或任务失败；
    * ``insufficient_evidence`` 证据不足：审查升级待裁定，或已完成
      却无交付证据；
    * ``unverified`` 未验证：未完成、待审核、已取消、裁决接受
      交付，或已完成但未经独立审查。
    """
    if not isinstance(task, dict):
        task = {}
    status = _token(task.get("status"))
    steps = [st for st in _dict_rows(task.get("steps"))
             if not _is_review_step(st)]
    # 交付物：任务级 + 工作步骤级合并，规范化去空去重。
    artifact_keys = _artifact_keys(task.get("artifacts"))
    for st in steps:
        for key in _artifact_keys(st.get("artifacts")):
            if key not in artifact_keys:
                artifact_keys.append(key)
    reviews = _dict_rows(task.get("reviews"))
    verdicts: List[str] = []
    decisions: List[str] = []
    latest_kind = ""
    latest_pass_reviewers: List[str] = []
    seen_pass = False
    for entry in reviews:
        verdict = _token(entry.get("verdict"))
        decision = _token(entry.get("decision"))
        if decision in ("approved", "rejected") and (
                _token(entry.get("kind")) == "escalation_decision"
                or not verdict):
            decisions.append(decision)
            if not latest_kind:
                latest_kind = "decision"
            continue
        verdicts.append(verdict)
        if not latest_kind:
            latest_kind = "verdict"
        if verdict == "pass" and not seen_pass:
            seen_pass = True
            raw_reviewers = entry.get("reviewers")
            if isinstance(raw_reviewers, (list, tuple)):
                for item in raw_reviewers:
                    rid = _person_id(item)
                    if rid and rid not in latest_pass_reviewers:
                        latest_pass_reviewers.append(rid)
    latest = verdicts[0] if verdicts else ""
    latest_decision = decisions[0] if decisions else ""
    steps_completed = sum(
        1 for st in steps if _token(st.get("status")) == "completed")
    counts = {
        "artifacts": len(artifact_keys),
        "steps_total": len(steps),
        "steps_completed": steps_completed,
        "steps_failed": sum(
            1 for st in steps if _token(st.get("status")) == "failed"),
        "reviews_total": len(verdicts),
        "reviews_pass": verdicts.count("pass"),
        "reviews_fail": verdicts.count("fail"),
        "reviews_escalate": verdicts.count("escalate"),
        "reviews_unknown": sum(
            1 for v in verdicts
            if v not in ("pass", "fail", "escalate")),
        "escalation_decisions": len(decisions),
        "attempts": _attempt_count(task.get("attempt_count")),
    }
    basis = (
        f"交付物 {counts['artifacts']} 件、步骤 "
        f"{counts['steps_completed']}/{counts['steps_total']} 完成、"
        f"审查 {counts['reviews_total']} 次"
        f"（通过 {counts['reviews_pass']} / 不通过 "
        f"{counts['reviews_fail']} / 升级 {counts['reviews_escalate']}"
    )
    if counts["reviews_unknown"]:
        basis += f" / 未知 {counts['reviews_unknown']}"
    basis += "）"
    if counts["escalation_decisions"]:
        basis += f"、裁决 {counts['escalation_decisions']} 次"
    authors = {_person_id(task.get("assignee")),
               _person_id(task.get("owner_account_id"))}
    authors.update(_person_id(st.get("assignee")) for st in steps)
    authors.discard("")
    has_evidence = bool(artifact_keys) or steps_completed > 0
    independent_pass = (
        latest_kind == "verdict" and latest == "pass"
        and bool(latest_pass_reviewers)
        and not (set(latest_pass_reviewers) & authors))
    if latest_kind == "decision" and latest_decision == "approved":
        state, label = "unverified", "未验证"
        if status == "completed":
            sentence = (
                "已完成（经你裁决接受交付），但未经独立审查通过，"
                f"不能说已验证通过。依据：{basis}。")
        else:
            sentence = (
                f"已按你的裁决批准，但任务尚未完成，未验证。依据：{basis}。")
    elif latest_kind == "decision" and latest_decision == "rejected" \
            and status != "completed":
        state, label = "verification_failed", "验证失败"
        sentence = f"经你裁决打回重做，尚未交付。依据：{basis}。"
    elif latest_kind == "verdict" and latest == "fail" \
            or status == "failed":
        state, label = "verification_failed", "验证失败"
        why = "最新审查不通过" if latest == "fail" else "任务执行失败"
        sentence = f"{why}，尚未交付。依据：{basis}。"
    elif latest_kind == "verdict" and latest == "escalate":
        state, label = "insufficient_evidence", "证据不足"
        sentence = f"审查证据不足、已升级等你裁定。依据：{basis}。"
    elif status == "completed" and latest_kind == "verdict" \
            and latest == "pass" and not has_evidence:
        state, label = "insufficient_evidence", "证据不足"
        sentence = (
            "审查结论为通过，但没有任何交付物或已完成步骤证据，"
            f"不能确认真做完。依据：{basis}。")
    elif status == "completed" and independent_pass and has_evidence:
        state, label = "verified_pass", "已验证通过"
        sentence = f"已完成并经独立审查通过。依据：{basis}。"
    elif status == "completed" and not artifact_keys and not steps \
            and not reviews:
        state, label = "insufficient_evidence", "证据不足"
        sentence = "标记已完成，但没有任何交付物、步骤或审查证据，不能确认真做完。"
    elif status == "completed":
        state, label = "unverified", "未验证"
        if latest_kind == "verdict" and latest == "pass":
            sentence = (
                "已完成且审查结论为通过，但审查者缺失或与作者重叠，"
                f"不能确认是独立审查，未验证。依据：{basis}。")
        else:
            sentence = f"已完成，但未经独立审查验证。依据：{basis}。"
    elif status == "reviewing":
        state, label = "unverified", "未验证"
        sentence = f"已提交、待审核，还没验证。依据：{basis}。"
    elif status == "cancelled":
        state, label = "unverified", "未验证"
        sentence = f"已取消，未验证。依据：{basis}。"
    else:
        state, label = "unverified", "未验证"
        sentence = f"还没做完，未验证。依据：{basis}。"
    return {
        "state": state,
        "label": label,
        "sentence": sentence,
        "basis_counts": counts,
        "latest_verdict": latest or None,
        "latest_decision": latest_decision or None,
    }


#: outcome.state 统一枚举（复核接力②）：台账七态与队员任务
#: done/awaiting_approval 别名归一到同一组，界面只认这一组。
OUTCOME_STATES = ("pending", "running", "reviewing", "completed",
                  "failed", "cancelled", "unknown")
_OUTCOME_ALIASES = {
    "pending": "pending", "pending_assignment": "pending",
    "running": "running", "reviewing": "reviewing",
    "awaiting_approval": "reviewing", "completed": "completed",
    "done": "completed", "failed": "failed",
    "cancelled": "cancelled",
}
_OUTCOME_LABELS = {
    "pending": "待执行", "running": "执行中", "reviewing": "待审核",
    "completed": "已完成", "failed": "失败", "cancelled": "已取消",
    "unknown": "未知",
}
_VERIFICATION_STATES = ("verified_pass", "verification_failed",
                        "insufficient_evidence", "unverified")


def task_outcome(task: Dict[str, Any]) -> Dict[str, Any]:
    """成果统一字段（复核接力②，2026-12-25）。

    纯投影、单一权威：任务详情 / 列表 / 队员任务三面共用同一
    形状 ``{state,label,result_text,artifacts,error,
    verification_state}``，不写第二份状态。``state`` 为
    OUTCOME_STATES 枚举（台账七态与队员 done/awaiting_approval
    别名归一，未知状态诚实 ``unknown``）；``result_text`` 只认
    字符串型既有字段，缺失/空/非字符串诚实 ``None``（绝不拿
    标题冒充成果）；``artifacts`` 为任务级+非审查步骤级交付物
    规范化去重（与 verification 计数同口径）；``error`` 空诚实
    ``None``；``verification_state`` 只透传既有 verification
    投影的合法四态，无投影（列表/队员面未查审查史）诚实
    ``None``——与 ``verification.state`` 同源，绝不另行推导
    验证结论，更不把 completed 说成已验证通过。
    """
    if not isinstance(task, dict):
        task = {}
    raw_status = _token(task.get("status"))
    state = _OUTCOME_ALIASES.get(raw_status, "unknown")
    label = "待指派" if raw_status == "pending_assignment" \
        else _OUTCOME_LABELS[state]
    result_text = _bounded_text(task.get("result_text"), _MAX_RESULT_TEXT)
    artifact_keys = _artifact_keys(task.get("artifacts"))
    for step in _dict_rows(task.get("steps")):
        if _is_review_step(step):
            continue
        for key in _artifact_keys(step.get("artifacts")):
            if key not in artifact_keys and len(artifact_keys) < 1000:
                artifact_keys.append(key)
    error = _bounded_text(task.get("error"), _MAX_ERROR_TEXT)
    verification = task.get("verification")
    ver_state = _token(verification.get("state")) \
        if isinstance(verification, dict) else ""
    return {
        "state": state,
        "label": label,
        "result_text": result_text,
        "artifacts": artifact_keys,
        "error": error,
        "verification_state": ver_state
        if ver_state in _VERIFICATION_STATES else None,
    }


class LedgerError(CodedError):
    """台账操作的稳定错误（API 层直接翻译成 HTTP）。"""


# ── 时间与序列化 ─────────────────────────────────────────────


def _epoch(value: Any) -> Optional[float]:
    """把 epoch / 数字字符串 / ISO 8601 统一成 epoch 秒；认不出就返回 None。"""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if number > 0 else None
    text = str(value).strip()
    if not text:
        return None
    try:
        number = float(text)
        return number if number > 0 else None
    except ValueError:
        pass
    try:
        parsed = parse_iso_datetime(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def _iso(value: Any) -> Optional[str]:
    stamp = _epoch(value)
    if stamp is None:
        return None
    return datetime.fromtimestamp(stamp, tz=timezone.utc).isoformat()


def _json_list(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str) and item.strip()]


def _json_dumps(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError, OverflowError):
        return "null"


def _resolve_assignee(entry: Dict[str, Any]) -> Tuple[str, str, str]:
    """从 goal / step 记录里取负责人：``(type, id, name)``。

    身份统一口径：``assigned_employee_id``（不可变 Agent ID）是
    关联键，``assigned_employee`` 只是展示名；新记录两者都带，
    台账 assignee_id 存 id、assignee_name 存名。旧记录只有名字时
    兼容沿用名字填 id（可查询、不伪造 id），存量行靠
    ``backfill_assignee_ids`` 唯一名解析后改成真 id。没有归属就
    如实记 ``none``，绝不把"不知道"猜成默认管家。
    """
    employee = str(entry.get("assigned_employee") or "").strip()
    employee_id = str(entry.get("assigned_employee_id") or "").strip()
    agent = str(entry.get("assigned_agent") or "").strip()
    if employee_id:
        return "employee", employee_id, employee
    if employee:
        return "employee", employee, employee
    if agent:
        return "agent", agent, ""
    names = [
        str(name).strip()
        for name in (entry.get("assigned_employees") or [])
        if str(name).strip()
    ]
    if names:
        unique = sorted(set(names))
        return "employee", unique[0], "、".join(unique)
    return "none", "", ""


def _resolve_task_assignee(
    entry: Dict[str, Any], steps: Sequence[Dict[str, Any]]
) -> Tuple[str, str, str]:
    """任务负责人：goal 级没写就从子步骤反推（真实执行者，不猜默认人）。"""
    resolved = _resolve_assignee(entry)
    if resolved[0] != "none":
        return resolved
    pairs: List[Tuple[str, str]] = []
    for step in steps:
        step_type, step_id, step_name = _resolve_assignee(step)
        if step_type == "none":
            continue
        pairs.append((step_id, step_name or step_id))
    if not pairs:
        return "none", "", ""
    unique_ids = sorted({pid for pid, _name in pairs if pid})
    unique_names = sorted({name for _pid, name in pairs if name})
    return "employee", unique_ids[0], "、".join(unique_names)


def default_ledger_path() -> str:
    return workspace_store_path(LEDGER_FILENAME, env_var=LEDGER_ENV_VAR)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    task_id           TEXT PRIMARY KEY,
    goal_id           TEXT NOT NULL,
    title             TEXT NOT NULL DEFAULT '',
    description       TEXT NOT NULL DEFAULT '',
    status            TEXT NOT NULL,
    status_source     TEXT NOT NULL DEFAULT '',
    assignee_type     TEXT NOT NULL DEFAULT 'none',
    assignee_id       TEXT NOT NULL DEFAULT '',
    assignee_name     TEXT NOT NULL DEFAULT '',
    owner_account_id  TEXT NOT NULL DEFAULT '',
    space_id          TEXT,
    project_id        TEXT,
    artifacts_json    TEXT NOT NULL DEFAULT '[]',
    error             TEXT,
    technical_detail  TEXT,
    created_at        REAL,
    started_at        REAL,
    completed_at      REAL,
    updated_at        REAL NOT NULL,
    attempt_count     INTEGER NOT NULL DEFAULT 0,
    archived          INTEGER NOT NULL DEFAULT 0,
    human_hold        INTEGER NOT NULL DEFAULT 0,
    deferred          INTEGER NOT NULL DEFAULT 0,
    priority          TEXT NOT NULL DEFAULT 'medium',
    source            TEXT NOT NULL DEFAULT 'goal',
    migration_id      TEXT,
    last_seen_at      REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assignee_type, assignee_id);
CREATE INDEX IF NOT EXISTS idx_tasks_goal ON tasks(goal_id);
CREATE INDEX IF NOT EXISTS idx_tasks_created ON tasks(created_at);
CREATE INDEX IF NOT EXISTS idx_tasks_owner ON tasks(owner_account_id);

CREATE TABLE IF NOT EXISTS task_steps (
    step_id           TEXT PRIMARY KEY,
    task_id           TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    step_key          TEXT NOT NULL,
    seq               INTEGER NOT NULL DEFAULT 0,
    name              TEXT NOT NULL DEFAULT '',
    description       TEXT NOT NULL DEFAULT '',
    status            TEXT NOT NULL,
    status_source     TEXT NOT NULL DEFAULT '',
    capability_id     TEXT,
    assignee_type     TEXT NOT NULL DEFAULT 'none',
    assignee_id       TEXT NOT NULL DEFAULT '',
    assignee_name     TEXT NOT NULL DEFAULT '',
    dependencies_json TEXT NOT NULL DEFAULT '[]',
    inputs_json       TEXT NOT NULL DEFAULT '{}',
    artifacts_json    TEXT NOT NULL DEFAULT '[]',
    error             TEXT,
    technical_detail  TEXT,
    started_at        REAL,
    completed_at      REAL,
    attempt_count     INTEGER NOT NULL DEFAULT 0,
    human_hold        INTEGER NOT NULL DEFAULT 0,
    last_seen_at      REAL NOT NULL,
    UNIQUE(task_id, step_key)
);
CREATE INDEX IF NOT EXISTS idx_steps_task ON task_steps(task_id, seq);
CREATE INDEX IF NOT EXISTS idx_steps_status ON task_steps(status);

CREATE TABLE IF NOT EXISTS task_runs (
    run_id       TEXT PRIMARY KEY,
    task_id      TEXT NOT NULL,
    step_id      TEXT,
    step_key     TEXT,
    event        TEXT NOT NULL,
    status_from  TEXT,
    status_to    TEXT,
    actor_type   TEXT NOT NULL DEFAULT 'system',
    actor_id     TEXT NOT NULL DEFAULT '',
    reason       TEXT,
    error        TEXT,
    attempt      INTEGER NOT NULL DEFAULT 0,
    detail_json  TEXT NOT NULL DEFAULT '{}',
    at           REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_runs_task ON task_runs(task_id, at);

CREATE TABLE IF NOT EXISTS migration_runs (
    migration_id     TEXT PRIMARY KEY,
    source_path      TEXT NOT NULL,
    source_sha256    TEXT NOT NULL,
    started_at       REAL NOT NULL,
    finished_at      REAL,
    status           TEXT NOT NULL,
    entries_scanned  INTEGER NOT NULL DEFAULT 0,
    tasks_imported   INTEGER NOT NULL DEFAULT 0,
    steps_imported   INTEGER NOT NULL DEFAULT 0,
    runs_imported    INTEGER NOT NULL DEFAULT 0,
    skipped          INTEGER NOT NULL DEFAULT 0,
    error            TEXT
);
CREATE INDEX IF NOT EXISTS idx_migration_hash ON migration_runs(source_sha256, status);
"""


class TaskLedger(SqliteTxMixin):
    """SQLite 任务台账。线程安全（单连接 + RLock + WAL）。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = str(db_path or default_ledger_path())
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None
        # 写穿透失败计数（自检接口用）：只统计"台账缺一条"，不影响执行。
        self._write_failures = 0
        self._last_failure_at: Optional[float] = None
        self._last_failure_reason = ""
        # realfix2-B：space_id 迁移证据（备份路径/本次回填行数）
        self.space_migration_backup = ""
        self.space_backfill_count = 0
        self.priority_migration_backup = ""
        self._ensure_schema()

    # ── 连接 / 事务 ─────────────────────────────────────────

    @property
    def path(self) -> str:
        return self._db_path

    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            directory = os.path.dirname(os.path.abspath(self._db_path))
            if directory:
                os.makedirs(directory, exist_ok=True)
            conn = connect_sqlite(str(self._db_path), timeout=10.0, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            apply_no_mmap(conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=10000")
            self._conn = conn
        return self._conn

    def _ensure_schema(self) -> None:
        with self._lock:
            conn = self._connection()
            # realfix2-B：老库加 space_id 列前先整库备份（只备一次，
            # .pre-space-id.bak；回滚=停服后用备份文件覆盖原 DB）。
            # 新库 CREATE 已含该列，不触发备份。只加列不删数据。
            _tables = {r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "tasks" in _tables:
                _cols = {r[1] for r in conn.execute("PRAGMA table_info(tasks)")}
                if "space_id" not in _cols:
                    backup_path = f"{self._db_path}.pre-space-id.bak"
                    if not os.path.exists(backup_path):
                        dest = connect_sqlite(str(backup_path), timeout=5.0)
                        try:
                            conn.backup(dest)
                        finally:
                            dest.close()
                    self.space_migration_backup = backup_path
            conn.executescript(_SCHEMA)
            # v2：已有库补一列 `deferred`（“以后再说”分桶，0=进行中，1=以后再说）。
            # CREATE TABLE 里已有该列时 ALTER 会报 duplicate column，拦下即可。
            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
            }
            if "deferred" not in columns:
                conn.execute(
                    "ALTER TABLE tasks ADD COLUMN deferred INTEGER NOT NULL DEFAULT 0"
                )
            if "space_id" not in columns:
                conn.execute("ALTER TABLE tasks ADD COLUMN space_id TEXT")
            # v3：priority 列（重要先做调度）。老库加列前整库备份
            # 一次（.pre-priority.bak，回滚=停服后覆盖原 DB）；
            # 只加列 + 默认 medium，不删不改既有数据。已有列时
            # 把非法值归一（别名 urgent/normal 转 canonical，
            # 认不出落 medium），幂等。
            if "priority" not in columns:
                if "tasks" in _tables:
                    backup_path = f"{self._db_path}.pre-priority.bak"
                    if not os.path.exists(backup_path):
                        dest = connect_sqlite(str(backup_path), timeout=5.0)
                        try:
                            conn.backup(dest)
                        finally:
                            dest.close()
                    self.priority_migration_backup = backup_path
                conn.execute(
                    "ALTER TABLE tasks ADD COLUMN priority "
                    "TEXT NOT NULL DEFAULT 'medium'"
                )
            for _row in conn.execute(
                    "SELECT task_id, priority FROM tasks").fetchall():
                _norm = normalize_priority(_row[1]) or DEFAULT_PRIORITY
                if _norm != _row[1]:
                    conn.execute(
                        "UPDATE tasks SET priority=? WHERE task_id=?",
                        (_norm, _row[0]))
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tasks_space ON tasks(space_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tasks_priority "
                "ON tasks(status, priority, created_at)"
            )
            conn.execute(
                "INSERT INTO schema_meta(key, value) VALUES('schema_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (str(SCHEMA_VERSION),),
            )
            conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            conn.commit()
            # 存量回填：assignee 员工 -> 其 Space；无主/未绑定留 NULL。
            self.space_backfill_count = self._backfill_space_ids_locked(conn)

    @staticmethod
    def _resolve_space(assignee_type: str, assignee_id: str,
                       explicit: Any = None) -> Optional[str]:
        """任务归属 Space：显式 space_id 优先，否则按负责人员工绑定解析；
        人类/无负责人/未绑定员工 -> None（不进任何 Space）。"""
        explicit = str(explicit or "").strip()
        if explicit:
            return explicit
        if str(assignee_type or "") in ("", "none", "human"):
            return None
        try:
            from ..company_space import resolve_bot_space
            return resolve_bot_space(str(assignee_id or ""))
        except Exception:
            return None

    def _backfill_space_ids_locked(self, conn) -> int:
        """存量行 space_id 回填（只填 NULL，幂等）；返回本次回填行数。"""
        try:
            from ..company_space import bot_space_map_if_exists
            mapping = bot_space_map_if_exists()
        except Exception:
            mapping = {}
        if not mapping:
            return 0
        filled = 0
        for bot_id, space_id in mapping.items():
            cur = conn.execute(
                "UPDATE tasks SET space_id=? WHERE space_id IS NULL "
                "AND assignee_id=? AND assignee_type NOT IN ('', 'none', 'human')",
                (space_id, bot_id),
            )
            filled += int(cur.rowcount or 0)
        conn.commit()  # 即使 0 行也要关事务，否则后续 BEGIN IMMEDIATE 嵌套报错
        return filled

    def backfill_space_ids(self) -> int:
        """公开回填口（公司/绑定后建时列表端点触发）；返回本次行数。"""
        with self._lock:
            n = self._backfill_space_ids_locked(self._connection())
            self.space_backfill_count += n
            return n

    def backfill_assignee_ids(
        self,
        *,
        bots: Iterable[Any] = (),
        employees: Iterable[Any] = (),
    ) -> Dict[str, Any]:
        """存量回填：assignee_id 存的是员工名的旧行改成不可变 Agent ID。

        只改 ``assignee_type='employee'`` 且 assignee_id 与
        assignee_name 相同（或 name 为空、id 即旧名引用）的行；
        唯一名解析到 Bot id / employee_id 才改，重名歧义与无此人
        跳过并计数（绝不猜）。改前用 SQLite backup API 整库备份，
        返回含 ``backup_path``；回滚用
        :meth:`rollback_assignee_backfill`。幂等：已是真 id 的行
        不再动。
        """
        from src.workbench.agent_identity import canonical_agent_id

        bots = list(bots or ())
        employees = list(employees or ())
        with self._lock:
            conn = self._connection()
            result: Dict[str, Any] = {
                "backup_path": None,
                "updated": 0,
                "skipped_ambiguous": 0,
                "skipped_unknown": 0,
            }
            plan = []
            for table in ("tasks", "task_steps"):
                rows = conn.execute(
                    f"SELECT rowid, assignee_id, assignee_name FROM {table} "
                    "WHERE assignee_type = 'employee' AND assignee_id != ''"
                ).fetchall()
                for row in rows:
                    assignee_id = str(row[1] or "").strip()
                    assignee_name = str(row[2] or "").strip()
                    if assignee_name and assignee_id != assignee_name:
                        continue
                    ref = assignee_name or assignee_id
                    resolution = canonical_agent_id(
                        ref, bots=bots, employees=employees
                    )
                    if resolution.ambiguous:
                        result["skipped_ambiguous"] += 1
                        continue
                    if not resolution.agent_id:
                        result["skipped_unknown"] += 1
                        continue
                    if resolution.agent_id == assignee_id:
                        continue
                    plan.append((table, row[0], resolution.agent_id))
            if not plan:
                return result
            stamp = int(time.time())
            backup_path = f"{self._db_path}.bak-identity-backfill-{stamp}"
            seq = 1
            while os.path.exists(backup_path):
                seq += 1
                backup_path = f"{self._db_path}.bak-identity-backfill-{stamp}-{seq}"
            dest = connect_sqlite(str(backup_path), timeout=5.0)
            try:
                conn.backup(dest)
            finally:
                dest.close()
            result["backup_path"] = backup_path
            for table, rowid, agent_id in plan:
                conn.execute(
                    f"UPDATE {table} SET assignee_id = ? WHERE rowid = ?",
                    (agent_id, rowid),
                )
                result["updated"] += 1
            conn.commit()
            return result

    def rollback_assignee_backfill(self, backup_path: str) -> None:
        """回滚 assignee 回填：关连接、整库恢复备份、重开并验 schema。"""
        from src.workbench.agent_identity import rollback_file

        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None
            rollback_file(self._db_path, backup_path)
            self._ensure_schema()

    # ── 写穿透自检 / 补偿 ───────────────────────────────────

    def note_write_failure(self, exc: BaseException) -> None:
        """记录一次写穿透失败（调用方保证不影响热路径）。"""
        with self._lock:
            self._write_failures += 1
            self._last_failure_at = time.time()
            self._last_failure_reason = f"{type(exc).__name__}: {exc}"

    def lag_report(
        self, goals_path: str, *, default_owner: str = ""
    ) -> Dict[str, Any]:
        """台账落后自检：热文件里的目标在台账中缺多少 / 状态偏差多少。

        只读热文件（活跃目标都在这里），不解析归档分片，保证自检接口轻量。
        归档目标是否已导入，看 ``summary().recent_migrations``。
        """
        hot_path, _full, _index = self._source_paths(goals_path)
        hot_entries: List[Dict[str, Any]] = []
        if os.path.exists(hot_path):
            try:
                data = self._read_json_file(hot_path)
            except (OSError, ValueError) as exc:
                raise LedgerError(
                    500, "lag_source_unreadable",
                    f"目标记录文件无法读取：{hot_path}（{exc}）",
                ) from exc
            if isinstance(data, dict):
                for goal_id, entry in data.items():
                    if isinstance(entry, dict):
                        item = dict(entry)
                        item.setdefault("goal_id", str(goal_id))
                        hot_entries.append(item)
        with self._lock:
            rows = self._connection().execute(
                "SELECT task_id, status, human_hold, owner_account_id FROM tasks"
            ).fetchall()
            failures = self._write_failures
            last_failure_at = self._last_failure_at
            last_failure_reason = self._last_failure_reason
        by_id = {str(row["task_id"]): row for row in rows}
        missing: List[str] = []
        stale: List[Dict[str, Any]] = []
        for entry in hot_entries:
            goal_id = str(entry.get("goal_id") or "").strip()
            if not goal_id:
                continue
            row = by_id.get(goal_id)
            if row is None:
                missing.append(goal_id)
                continue
            if row["human_hold"]:
                continue
            expected = map_goal_state(entry.get("state"))
            if str(row["status"]) != expected.value:
                stale.append({
                    "task_id": goal_id,
                    "source_state": str(entry.get("state") or ""),
                    "expected": expected.value,
                    "ledger": str(row["status"]),
                })
        return {
            "hot_goals": len(hot_entries),
            "ledger_tasks": len(by_id),
            "missing_in_ledger": missing,
            "stale": stale,
            "lag_total": len(missing) + len(stale),
            "write_failures": failures,
            "last_failure_at": _iso(last_failure_at),
            "last_failure_reason": last_failure_reason,
            "default_owner": default_owner,
        }

    def repair_from_source(
        self, goals_path: str, *, default_owner: str = ""
    ) -> Dict[str, Any]:
        """用热文件补齐/纠正台账（写穿透失败后的补偿；幂等）。"""
        hot_path, _full, _index = self._source_paths(goals_path)
        if not os.path.exists(hot_path):
            return {"status": "no_source", "goals": 0, "tasks": 0, "steps": 0, "runs": 0}
        try:
            data = self._read_json_file(hot_path)
        except (OSError, ValueError) as exc:
            raise LedgerError(
                500, "repair_source_unreadable",
                f"目标记录文件无法读取：{hot_path}（{exc}）",
            ) from exc
        counts = {"goals": 0, "tasks": 0, "steps": 0, "runs": 0}
        if isinstance(data, dict):
            for goal_id, entry in data.items():
                if not isinstance(entry, dict):
                    continue
                item = dict(entry)
                item.setdefault("goal_id", str(goal_id))
                projected = self.sync_goal(item, default_owner=default_owner)
                counts["goals"] += 1
                counts["tasks"] += projected.get("tasks", 0)
                counts["steps"] += projected.get("steps", 0)
                counts["runs"] += projected.get("runs", 0)
        return {"status": "repaired", **counts}

    # ── 投影（goals → ledger） ──────────────────────────────

    def sync_goal(
        self, entry: Dict[str, Any], *, default_owner: str = ""
    ) -> Dict[str, int]:
        """把一个 goal 记录投影进台账（幂等；按状态迁移补执行记录）。

        幂等口径：同一条记录重复投影不会新增 run；只有状态/负责人/错误/
        产物确实变化时才写一条 ``status_change`` 或对应的开始/结束事件。
        人工接管（``human_hold=1``）的任务不被自动投影覆盖，除非真实执行
        重新开始（running）或已经到达真实终态。
        """
        if not isinstance(entry, dict):
            return {"tasks": 0, "steps": 0, "runs": 0}
        goal_id = str(entry.get("goal_id") or "").strip()
        if not goal_id:
            return {"tasks": 0, "steps": 0, "runs": 0}
        raw_state = str(entry.get("state") or "").strip().lower()
        mapped = map_goal_state(raw_state)
        steps = [task for task in (entry.get("tasks") or []) if isinstance(task, dict)]
        assignee_type, assignee_id, assignee_name = _resolve_task_assignee(entry, steps)
        if mapped is LedgerStatus.PENDING_ASSIGNMENT and assignee_type != "none":
            mapped = LedgerStatus.PENDING
        started_at = _epoch(entry.get("started_at"))
        completed_at = _epoch(entry.get("completed_at"))
        if started_at is None:
            started_at = min(
                (value for value in (_epoch(s.get("started_at")) for s in steps)
                 if value is not None),
                default=None,
            )
        if completed_at is None and mapped.value in TERMINAL_STATUSES:
            completed_at = max(
                (value for value in (_epoch(s.get("completed_at")) for s in steps)
                 if value is not None),
                default=None,
            )
        now = time.time()
        counts = {"tasks": 0, "steps": 0, "runs": 0}
        with self._tx() as conn:
            previous = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (goal_id,)
            ).fetchone()
            hold = bool(previous["human_hold"]) if previous is not None else False
            proj_status = mapped
            proj_assignee = (assignee_type, assignee_id, assignee_name)
            if hold and mapped.value not in (
                LedgerStatus.RUNNING.value,
                LedgerStatus.COMPLETED.value,
                LedgerStatus.CANCELLED.value,
            ):
                proj_status = LedgerStatus.PENDING
                proj_assignee = (
                    str(previous["assignee_type"]),
                    str(previous["assignee_id"]),
                    str(previous["assignee_name"]),
                )
            payload = {
                "goal_id": goal_id,
                "title": str(entry.get("natural_language") or "") or goal_id,
                "description": str(entry.get("description") or ""),
                "status": proj_status.value,
                "status_source": raw_state or "unknown",
                "assignee_type": proj_assignee[0],
                "assignee_id": proj_assignee[1],
                "assignee_name": proj_assignee[2],
                # space_id 是任务归属的公司/Space，不是当前执行者绑定：
                # 解析不到（接管后负责人是人类/未绑定）时保留既有归属，
                # 与 sync_view_task/sync_team_execution 的 COALESCE
                # 同口径，不把任务 evict 出原 Space 变成全局 NULL 行。
                "space_id": self._resolve_space(
                    proj_assignee[0], proj_assignee[1], entry.get("space_id")
                ) or (previous["space_id"] if previous is not None else None),
                "owner_account_id": str(entry.get("owner_account_id") or "")
                or str(default_owner or ""),
                "project_id": entry.get("project_id"),
                "artifacts_json": _json_dumps(_json_list(entry.get("artifacts"))),
                "error": entry.get("error"),
                "technical_detail": entry.get("technical_detail"),
                "created_at": _epoch(entry.get("created_at")),
                "started_at": started_at,
                "completed_at": completed_at if proj_status.value in TERMINAL_STATUSES else None,
                "updated_at": now,
                "archived": 1 if entry.get("archived") else 0,
                # 优先级：entry 显式带才更新；没带保留台账现值
                # （人工 PATCH 定的不被投影冲掉），新行落 medium。
                "priority": (
                    normalize_priority(entry.get("priority"))
                    or (str(previous["priority"])
                        if previous is not None
                        and "priority" in previous.keys()
                        else DEFAULT_PRIORITY)
                ),
                "last_seen_at": now,
            }
            if previous is None:
                conn.execute(
                    "INSERT INTO tasks(task_id, goal_id, title, description, status, "
                    "status_source, assignee_type, assignee_id, assignee_name, "
                    "owner_account_id, space_id, project_id, artifacts_json, error, technical_detail, "
                    "created_at, started_at, completed_at, updated_at, attempt_count, "
                    "archived, human_hold, priority, source, migration_id, last_seen_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        goal_id, payload["goal_id"], payload["title"],
                        payload["description"], payload["status"],
                        payload["status_source"], payload["assignee_type"],
                        payload["assignee_id"], payload["assignee_name"],
                        payload["owner_account_id"], payload["space_id"],
                        payload["project_id"],
                        payload["artifacts_json"], payload["error"],
                        payload["technical_detail"], payload["created_at"],
                        payload["started_at"], payload["completed_at"],
                        payload["updated_at"],
                        1 if proj_status is LedgerStatus.RUNNING else 0,
                        payload["archived"], 0, payload["priority"], "goal", None, payload["last_seen_at"],
                    ),
                )
                counts["tasks"] += 1
                counts["runs"] += self._append_run(
                    conn,
                    task_id=goal_id,
                    step_id=None,
                    step_key=None,
                    event="created",
                    status_from=None,
                    status_to=proj_status.value,
                    actor_type="system",
                    actor_id="",
                    attempt=0,
                    detail={"source": "goal", "raw_state": raw_state},
                )
            else:
                changed = self._task_changed(previous, payload)
                if changed:
                    attempt = int(previous["attempt_count"] or 0)
                    if (
                        proj_status is LedgerStatus.RUNNING
                        and str(previous["status"]) != LedgerStatus.RUNNING.value
                    ):
                        attempt += 1
                    conn.execute(
                        "UPDATE tasks SET goal_id=?, title=?, description=?, status=?, "
                        "status_source=?, assignee_type=?, assignee_id=?, assignee_name=?, "
                        "owner_account_id=?, space_id=?, project_id=?, artifacts_json=?, error=?, "
                        "technical_detail=?, created_at=?, started_at=?, completed_at=?, "
                        "updated_at=?, archived=?, attempt_count=?, priority=?, last_seen_at=? "
                        "WHERE task_id=?",
                        (
                            payload["goal_id"], payload["title"], payload["description"],
                            payload["status"], payload["status_source"],
                            payload["assignee_type"], payload["assignee_id"],
                            payload["assignee_name"], payload["owner_account_id"],
                            payload["space_id"], payload["project_id"],
                            payload["artifacts_json"],
                            payload["error"], payload["technical_detail"],
                            payload["created_at"], payload["started_at"],
                            payload["completed_at"], payload["updated_at"],
                            payload["archived"], attempt, payload["priority"], payload["last_seen_at"],
                            goal_id,
                        ),
                    )
                    counts["tasks"] += 1
                    if str(previous["status"]) != proj_status.value:
                        counts["runs"] += self._transition_runs(
                            conn,
                            task_id=goal_id,
                            step_id=None,
                            step_key=None,
                            status_from=str(previous["status"]),
                            status_to=proj_status.value,
                            error=payload["error"],
                            attempt=attempt,
                        )
            counts["steps"], step_runs = self._sync_steps(
                conn, task_id=goal_id, steps=steps, now=now
            )
            counts["runs"] += step_runs
        return counts

    @staticmethod
    def _task_changed(previous: sqlite3.Row, payload: Dict[str, Any]) -> bool:
        for column in (
            "title", "description", "status", "status_source", "assignee_type",
            "assignee_id", "assignee_name", "owner_account_id", "space_id",
            "artifacts_json",
            "error", "technical_detail", "project_id", "archived", "priority", "started_at",
            "completed_at",
        ):
            old = previous[column]
            new = payload.get(column)
            if column == "completed_at":
                if old is None and new is None:
                    continue
            if old != new:
                return True
        return False

    def _sync_steps(
        self,
        conn: sqlite3.Connection,
        *,
        task_id: str,
        steps: List[Dict[str, Any]],
        now: float,
    ) -> Tuple[int, int]:
        changed_steps = 0
        runs = 0
        for index, step in enumerate(steps):
            step_key = str(step.get("id") or "").strip()
            if not step_key:
                # 没有稳定 id 的步骤无法幂等投影：记一条告警，不编造 id。
                logger.warning(
                    "task_ledger: goal %s step at index %d has no id; skipped",
                    task_id, index,
                )
                continue
            status_raw = str(step.get("status") or "").strip().lower()
            assignee_type, assignee_id, assignee_name = _resolve_assignee(step)
            mapped = map_step_status(
                status_raw, has_assignee=assignee_type != "none"
            )
            payload = {
                "task_id": task_id,
                "step_key": step_key,
                "seq": index,
                "name": str(step.get("name") or "") or step_key,
                "description": str(step.get("description") or ""),
                "status": mapped.value,
                "status_source": status_raw or "unknown",
                "capability_id": step.get("capability_id"),
                "assignee_type": assignee_type,
                "assignee_id": assignee_id,
                "assignee_name": assignee_name,
                "dependencies_json": _json_dumps(list(step.get("dependencies") or [])),
                "inputs_json": _json_dumps(step.get("inputs") or {}),
                "artifacts_json": _json_dumps(_json_list(step.get("artifacts"))),
                "error": step.get("error"),
                "technical_detail": step.get("technical_detail"),
                "started_at": _epoch(step.get("started_at")),
                "completed_at": _epoch(step.get("completed_at")),
                "last_seen_at": now,
            }
            previous = conn.execute(
                "SELECT * FROM task_steps WHERE task_id = ? AND step_key = ?",
                (task_id, step_key),
            ).fetchone()
            if previous is None:
                step_id = uuid.uuid4().hex
                conn.execute(
                    "INSERT INTO task_steps(step_id, task_id, step_key, seq, name, "
                    "description, status, status_source, capability_id, assignee_type, "
                    "assignee_id, assignee_name, dependencies_json, inputs_json, "
                    "artifacts_json, error, technical_detail, started_at, completed_at, "
                    "attempt_count, human_hold, last_seen_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        step_id, task_id, step_key, index, payload["name"],
                        payload["description"], payload["status"],
                        payload["status_source"], payload["capability_id"],
                        payload["assignee_type"], payload["assignee_id"],
                        payload["assignee_name"], payload["dependencies_json"],
                        payload["inputs_json"], payload["artifacts_json"],
                        payload["error"], payload["technical_detail"],
                        payload["started_at"], payload["completed_at"],
                        1 if mapped is LedgerStatus.RUNNING else 0, 0, now,
                    ),
                )
                changed_steps += 1
                runs += self._append_run(
                    conn, task_id=task_id, step_id=step_id, step_key=step_key,
                    event="created", status_from=None, status_to=mapped.value,
                    actor_type="system", actor_id="", attempt=0,
                    detail={"source": "goal"},
                )
                continue
            hold = bool(previous["human_hold"])
            if hold and mapped.value not in (
                LedgerStatus.RUNNING.value,
                LedgerStatus.COMPLETED.value,
                LedgerStatus.CANCELLED.value,
            ):
                payload["status"] = LedgerStatus.PENDING.value
                payload["assignee_type"] = str(previous["assignee_type"])
                payload["assignee_id"] = str(previous["assignee_id"])
                payload["assignee_name"] = str(previous["assignee_name"])
            if not self._step_changed(previous, payload):
                continue
            attempt = int(previous["attempt_count"] or 0)
            if (
                payload["status"] == LedgerStatus.RUNNING.value
                and str(previous["status"]) != LedgerStatus.RUNNING.value
            ):
                attempt += 1
            conn.execute(
                "UPDATE task_steps SET seq=?, name=?, description=?, status=?, "
                "status_source=?, capability_id=?, assignee_type=?, assignee_id=?, "
                "assignee_name=?, dependencies_json=?, inputs_json=?, artifacts_json=?, "
                "error=?, technical_detail=?, started_at=?, completed_at=?, "
                "attempt_count=?, last_seen_at=? WHERE step_id=?",
                (
                    payload["seq"], payload["name"], payload["description"],
                    payload["status"], payload["status_source"],
                    payload["capability_id"], payload["assignee_type"],
                    payload["assignee_id"], payload["assignee_name"],
                    payload["dependencies_json"], payload["inputs_json"],
                    payload["artifacts_json"], payload["error"],
                    payload["technical_detail"], payload["started_at"],
                    payload["completed_at"], attempt, payload["last_seen_at"],
                    previous["step_id"],
                ),
            )
            changed_steps += 1
            if str(previous["status"]) != payload["status"]:
                runs += self._transition_runs(
                    conn, task_id=task_id, step_id=str(previous["step_id"]),
                    step_key=step_key, status_from=str(previous["status"]),
                    status_to=payload["status"], error=payload["error"],
                    attempt=attempt,
                )
        return changed_steps, runs

    @staticmethod
    def _step_changed(previous: sqlite3.Row, payload: Dict[str, Any]) -> bool:
        for column in (
            "seq", "name", "description", "status", "status_source",
            "capability_id", "assignee_type", "assignee_id", "assignee_name",
            "dependencies_json", "inputs_json", "artifacts_json", "error",
            "technical_detail", "started_at", "completed_at",
        ):
            if previous[column] != payload.get(column):
                return True
        return False

    def _transition_runs(
        self,
        conn: sqlite3.Connection,
        *,
        task_id: str,
        step_id: Optional[str],
        step_key: Optional[str],
        status_from: str,
        status_to: str,
        error: Any,
        attempt: int,
    ) -> int:
        runs = 0
        common = dict(
            task_id=task_id, step_id=step_id, step_key=step_key,
            status_from=status_from, status_to=status_to,
            actor_type="system", actor_id="", error=error, attempt=attempt,
        )
        if status_to == LedgerStatus.RUNNING.value:
            runs += self._append_run(conn, event="started", **common)
        if status_to in (LedgerStatus.COMPLETED.value, LedgerStatus.FAILED.value,
                         LedgerStatus.CANCELLED.value):
            event = {
                LedgerStatus.COMPLETED.value: "finished",
                LedgerStatus.FAILED.value: "failed",
                LedgerStatus.CANCELLED.value: "cancelled",
            }[status_to]
            runs += self._append_run(conn, event=event, **common)
        runs += self._append_run(
            conn, event="status_change",
            **{**common, "detail": {"from": status_from, "to": status_to}},
        )
        return runs

    def _append_run(
        self,
        conn: sqlite3.Connection,
        *,
        task_id: str,
        step_id: Optional[str],
        step_key: Optional[str],
        event: str,
        status_from: Optional[str],
        status_to: Optional[str],
        actor_type: str = "system",
        actor_id: str = "",
        reason: Optional[str] = None,
        error: Any = None,
        attempt: int = 0,
        detail: Optional[Dict[str, Any]] = None,
    ) -> int:
        conn.execute(
            "INSERT INTO task_runs(run_id, task_id, step_id, step_key, event, "
            "status_from, status_to, actor_type, actor_id, reason, error, attempt, "
            "detail_json, at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                uuid.uuid4().hex, task_id, step_id, step_key, event,
                status_from, status_to, actor_type, actor_id, reason,
                None if error is None else str(error), attempt,
                _json_dumps(detail or {}), time.time(),
            ),
        )
        return 1

    # ── 查询 ────────────────────────────────────────────────

    # 审查子任务排除谓词（task_steps 别名 s）：标记列命中，或旧版
    # 无标记但 review_assigned 事件 detail.step_key 指认。审查步骤
    # 不是作者、不进步骤计数。
    _REVIEW_STEP_SQL = (
        "(COALESCE(s.capability_id, '') = 'peer_review' "
        "OR s.status_source = 'peer_review' "
        "OR s.inputs_json LIKE '%\"kind\":\"peer_review\"%' "
        "OR s.inputs_json LIKE '%\"kind\": \"peer_review\"%' "
        "OR s.step_key IN (SELECT json_extract(r.detail_json, "
        "'$.step_key') FROM task_runs r WHERE r.task_id = s.task_id "
        "AND r.event = 'review_assigned' "
        "AND json_extract(r.detail_json, '$.step_key') IS NOT NULL))"
    )

    def _subtask_progress_map(
        self, conn: sqlite3.Connection, task_ids: Sequence[str]
    ) -> Dict[str, Dict[str, int]]:
        """一批任务的子任务进度：{task_id: {total, completed}}，一次查询。

        列表页每行都要显示“2/3 完成”，不能每行再查一次。
        审查子任务不进计数（只数真工作步骤）。
        """
        ids = list(dict.fromkeys(str(item) for item in task_ids))
        if not ids:
            return {}
        rows = conn.execute(
            "SELECT s.task_id AS task_id, COUNT(*) AS total, "
            "SUM(CASE WHEN s.status='completed' THEN 1 ELSE 0 END) AS done "
            "FROM task_steps s WHERE s.task_id IN ("
            + ",".join("?" for _ in ids) + ") "
            f"AND NOT {self._REVIEW_STEP_SQL} GROUP BY s.task_id",
            ids,
        ).fetchall()
        return {
            str(row["task_id"]): {
                "total": int(row["total"] or 0),
                "completed": int(row["done"] or 0),
            }
            for row in rows
        }

    def _attach_subtask_progress(
        self,
        conn: sqlite3.Connection,
        tasks: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        progress = self._subtask_progress_map(
            conn, [str(item["task_id"]) for item in tasks]
        )
        for task in tasks:
            counts = progress.get(str(task["task_id"]), {"total": 0, "completed": 0})
            task["subtask_total"] = counts["total"]
            task["subtask_completed"] = counts["completed"]
        return tasks

    def _task_row_to_dict(self, row: sqlite3.Row,
                          now: Optional[float] = None) -> Dict[str, Any]:
        keys = set(row.keys())
        task = {
            "task_id": row["task_id"],
            "goal_id": row["goal_id"],
            "title": row["title"],
            "description": row["description"],
            "status": row["status"],
            "status_source": row["status_source"],
            "assignee": {
                "type": row["assignee_type"],
                "id": row["assignee_id"],
                "name": row["assignee_name"],
            },
            "owner_account_id": row["owner_account_id"],
            "space_id": row["space_id"] if "space_id" in keys else None,
            "project_id": row["project_id"],
            "artifacts": _json_loads(row["artifacts_json"], []),
            "error": row["error"],
            "technical_detail": row["technical_detail"],
            "created_at": _iso(row["created_at"]),
            "started_at": _iso(row["started_at"]),
            "completed_at": _iso(row["completed_at"]),
            "updated_at": _iso(row["updated_at"]),
            "created_at_epoch": row["created_at"],
            "started_at_epoch": row["started_at"],
            "updated_at_epoch": row["updated_at"],
            "completed_at_epoch": row["completed_at"],
            "attempt_count": int(row["attempt_count"] or 0),
            "archived": bool(row["archived"]),
            "human_hold": bool(row["human_hold"]),
            "deferred": bool(row["deferred"]) if "deferred" in keys else False,
            "priority": (normalize_priority(row["priority"])
                         if "priority" in keys else None) or DEFAULT_PRIORITY,
            "effective_priority": effective_priority(
                row["priority"] if "priority" in keys else None,
                row["created_at"] if row["created_at"] else row["updated_at"],
                now=now),
            "source": row["source"],
        }
        task["outcome"] = task_outcome(task)
        return task

    def _step_row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "step_id": row["step_id"],
            "task_id": row["task_id"],
            "step_key": row["step_key"],
            "seq": int(row["seq"] or 0),
            "name": row["name"],
            "description": row["description"],
            "status": row["status"],
            "status_source": row["status_source"],
            "capability_id": row["capability_id"],
            "assignee": {
                "type": row["assignee_type"],
                "id": row["assignee_id"],
                "name": row["assignee_name"],
            },
            "dependencies": _json_loads(row["dependencies_json"], []),
            "inputs": _json_loads(row["inputs_json"], {}),
            "artifacts": _json_loads(row["artifacts_json"], []),
            "error": row["error"],
            "technical_detail": row["technical_detail"],
            "started_at": _iso(row["started_at"]),
            "completed_at": _iso(row["completed_at"]),
            "attempt_count": int(row["attempt_count"] or 0),
            "human_hold": bool(row["human_hold"]),
        }

    def _run_row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "run_id": row["run_id"],
            "task_id": row["task_id"],
            "step_id": row["step_id"],
            "step_key": row["step_key"],
            "event": row["event"],
            "status_from": row["status_from"],
            "status_to": row["status_to"],
            "actor": {"type": row["actor_type"], "id": row["actor_id"]},
            "reason": row["reason"],
            "error": row["error"],
            "attempt": int(row["attempt"] or 0),
            "detail": _json_loads(row["detail_json"], {}),
            "at": _iso(row["at"]),
            "at_epoch": row["at"],
        }

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connection()
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                return None
            tasks = self._attach_subtask_progress(
                conn, [self._task_row_to_dict(row)]
            )
        return tasks[0]

    def list_tasks(
        self,
        *,
        status: Optional[str] = None,
        assignee_type: Optional[str] = None,
        assignee_id: Optional[str] = None,
        assignee_name: Optional[str] = None,
        goal_id: Optional[str] = None,
        owners: Optional[Sequence[str]] = None,
        assignee_ids: Optional[Sequence[str]] = None,
        space_id: Optional[str] = None,
        visible_space_ids: Optional[Sequence[str]] = None,
        deferred: Optional[bool] = None,
        priority: Optional[str] = None,
        source: Optional[str] = None,
        completed_since: Optional[float] = None,
        completed_until: Optional[float] = None,
        limit: int = 20,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        where: List[str] = []
        params: List[Any] = []
        if status:
            where.append("status = ?")
            params.append(status)
        if source:
            # 任务合一读面：按来源域取实体（如 source=team 队员派活）。
            where.append("source = ?")
            params.append(source)
        # enum-check: unknown assignee_type used to read as a
        # silent empty list (and "Employee" matched nothing);
        # judgement goes through filter_value.enum_filter like
        # status/priority.  Empty = no filter.
        try:
            assignee_type = enum_filter(
                assignee_type,
                ("employee", "agent", "bot", "human", "none"))
        except ValueError:
            raise LedgerError(
                400, "invalid_assignee_type",
                f"未知负责人类型：{assignee_type}；可选 "
                "employee, agent, bot, human, none")
        if assignee_type:
            where.append("assignee_type = ?")
            params.append(assignee_type)
        if assignee_id:
            where.append("assignee_id = ?")
            params.append(assignee_id)
        if assignee_ids is not None:
            ids = list(dict.fromkeys(str(i) for i in assignee_ids if str(i)))
            if not ids:
                return {"total": 0, "limit": limit, "offset": offset, "items": []}
            where.append(f"assignee_id IN ({','.join('?' for _ in ids)})")
            params.extend(ids)
        if space_id:
            # realfix2-B 真列过滤（不再靠 assignee 推导）；NULL 无主行不进。
            where.append("space_id = ?")
            params.append(space_id)
        if visible_space_ids is not None:
            # backend-five10：非 root 列表只含本人 membership 的
            # Space 任务 + 无 Space 行；owner 命中不绕 Space 门。
            allowed = list(dict.fromkeys(
                str(i) for i in visible_space_ids if str(i)))
            if allowed:
                where.append(
                    "(space_id IS NULL OR space_id = '' OR space_id IN "
                    f"({','.join('?' for _ in allowed)}))")
                params.extend(allowed)
            else:
                where.append("(space_id IS NULL OR space_id = '')")
        if assignee_name:
            where.append("assignee_name = ?")
            params.append(assignee_name)
        if goal_id:
            where.append("goal_id = ?")
            params.append(goal_id)
        if deferred is not None:
            where.append("deferred = ?")
            params.append(1 if deferred else 0)
        if priority is not None:
            _prio = normalize_priority(priority)
            if _prio is None:
                raise LedgerError(400, "invalid_priority",
                                  f"未知优先级：{priority}；可选 {', '.join(PRIORITIES)}")
            where.append("priority = ?")
            params.append(_prio)
        if completed_since is not None:
            # 主人汇总「昨夜完成」窗：只认真实 completed_at，
            # NULL 行不进（不拿 created_at 冒充完成时间）。
            where.append("completed_at IS NOT NULL AND completed_at >= ?")
            params.append(float(completed_since))
        if completed_until is not None:
            where.append("completed_at IS NOT NULL AND completed_at <= ?")
            params.append(float(completed_until))
        if owners is not None:
            owners = list(dict.fromkeys(owners))
            if not owners:
                return {"total": 0, "limit": limit, "offset": offset, "items": []}
            where.append(f"owner_account_id IN ({','.join('?' for _ in owners)})")
            params.extend(owners)
        clause = f" WHERE {' AND '.join(where)}" if where else ""
        _sorts = {"created_at", "updated_at", "completed_at", "status",
                  "title", "priority"}
        if sort_by not in _sorts:
            raise LedgerError(400, "invalid_sort",
                              f"未知排序字段：{sort_by}；可选 {', '.join(sorted(_sorts))}")
        if str(sort_order).lower() not in {"asc", "desc"}:
            raise LedgerError(400, "invalid_sort_order",
                              f"未知排序方向：{sort_order}；可选 asc, desc")
        if int(limit) < 1 or int(offset) < 0:
            raise LedgerError(400, "invalid_pagination",
                              "limit 须 >=1、offset 须 >=0")
        # 上界钳制：巨 limit/offset 不得溢出 SQLite 绑定（路由层
        # 已 le 校验，此处是内部调用方的最后一道）。
        limit = clamp_limit(limit)
        offset = clamp_offset(offset)
        sort_column = sort_by
        direction = "ASC" if str(sort_order).lower() == "asc" else "DESC"
        # 旧数据没有 completed_at 时读侧退回 created_at，不伪造完成时间。
        order_expr = (
            "COALESCE(completed_at, created_at)"
            if sort_column == "completed_at" else sort_column
        )
        order_params: List[Any] = []
        if sort_column == "priority":
            # 调度序（task_priority 唯一口径的 SQL 式）：有效档
            # = min(3, 基础档 + 等待//4h)，降序；同档 FIFO。
            _now = time.time() if now is None else float(now)
            order_expr = (
                "MIN(3, (CASE priority WHEN 'critical' THEN 3 "
                "WHEN 'high' THEN 2 WHEN 'low' THEN 0 ELSE 1 END) + "
                "MAX(0, CAST((? - COALESCE(created_at, updated_at)) / "
                f"{AGING_PROMOTION_SECONDS} AS INTEGER))) DESC, "
                "COALESCE(created_at, updated_at) ASC, task_id ASC"
            )
            order_params = [_now]
        with self._lock:
            conn = self._connection()
            total = int(
                conn.execute(f"SELECT COUNT(*) AS c FROM tasks{clause}", params)
                .fetchone()["c"]
            )
            if sort_column == "priority":
                rows = conn.execute(
                    f"SELECT * FROM tasks{clause} ORDER BY {order_expr} "
                    "LIMIT ? OFFSET ?",
                    params + order_params + [int(limit), int(offset)],
                ).fetchall()
            else:
                rows = conn.execute(
                    f"SELECT * FROM tasks{clause} ORDER BY {order_expr} {direction}, "
                    f"task_id {direction} LIMIT ? OFFSET ?",
                    params + [int(limit), int(offset)],
                ).fetchall()
            items = self._attach_subtask_progress(
                conn, [self._task_row_to_dict(row, now=now) for row in rows]
            )
        return {
            "total": total,
            "limit": int(limit),
            "offset": int(offset),
            "items": items,
        }

    def list_steps(self, task_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._connection().execute(
                "SELECT * FROM task_steps WHERE task_id = ? ORDER BY seq ASC",
                (task_id,),
            ).fetchall()
        return [self._step_row_to_dict(row) for row in rows]

    def list_runs(self, task_id: str, *, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._connection().execute(
                # 同刻事件以 rowid（插入序）定序，新→旧确定性。
                "SELECT * FROM task_runs WHERE task_id = ? "
                "ORDER BY at DESC, rowid DESC LIMIT ?",
                (task_id, clamp_limit(limit)),
            ).fetchall()
        return [self._run_row_to_dict(row) for row in rows]

    def task_detail(self, task_id: str, *, run_limit: int = 50) -> Optional[Dict[str, Any]]:
        task = self.get_task(task_id)
        if task is None:
            return None
        task["steps"] = self.list_steps(task_id)
        task["runs"] = self.list_runs(task_id, limit=run_limit)
        # 审查投影独立全量查询：run_limit 只截 runs 展示，绝不截断
        # reviews / review_assignment（普通事件再多也不丢审查史）。
        with self._lock:
            review_rows = self._connection().execute(
                "SELECT * FROM task_runs WHERE task_id = ? AND event IN "
                "('review_verdict', 'review_escalation_decided', "
                "'review_assigned', 'review_assignment_unavailable') "
                "ORDER BY at DESC, rowid DESC",
                (task_id,),
            ).fetchall()
        review_runs = [self._run_row_to_dict(row) for row in review_rows]
        # Peer-review verdicts + escalate decisions (V4): projection
        # of review events on this one ledger; no second review store.
        # 裁决条目 kind=escalation_decision，与 verdict 同序参与
        # verification 投影（批准不冒充独立通过）。
        task["reviews"] = []
        for run in review_runs:
            detail = run.get("detail") or {}
            if run.get("event") == "review_verdict":
                task["reviews"].append({
                    "kind": "verdict",
                    "verdict": str(detail.get("verdict") or "")
                    .strip().lower() or None,
                    "reviewers": detail.get("reviewers", []),
                    "pass_rate": detail.get("pass_rate"),
                    "avg_score": detail.get("avg_score"),
                    "status_from": run.get("status_from"),
                    "status_to": run.get("status_to"),
                    "at": run.get("at"),
                })
            elif run.get("event") == "review_escalation_decided":
                task["reviews"].append({
                    "kind": "escalation_decision",
                    "verdict": None,
                    "decision": str(detail.get("decision") or "")
                    .strip().lower() or None,
                    "decided_by": (run.get("actor") or {}).get("id", ""),
                    "approval_id": detail.get("approval_id", ""),
                    "comment": detail.get("comment", ""),
                    "status_from": run.get("status_from"),
                    "status_to": run.get("status_to"),
                    "at": run.get("at"),
                })
        # Latest auto reviewer assignment (or honest unavailable)
        # for the current attempt; same one-ledger projection.
        task["review_assignment"] = next(
            (
                {
                    "assigned": run.get("event") == "review_assigned",
                    **(run.get("detail") or {}),
                    "at": run.get("at"),
                }
                for run in review_runs
                if run.get("event") in (
                    "review_assigned", "review_assignment_unavailable")
            ),
            None,
        )
        # 旧版无标记审查子任务按 assignment step_key 补标，投影
        # 计数/作者集一律排除审查步骤。
        assigned_step_keys = {
            str((run.get("detail") or {}).get("step_key") or "")
            for run in review_runs
            if run.get("event") == "review_assigned"
        }
        assigned_step_keys.discard("")
        for step in task["steps"]:
            if _is_review_step(step) or str(
                    step.get("step_key") or "") in assigned_step_keys:
                step["kind"] = PEER_REVIEW_KIND
        task["verification"] = verification_conclusion(task)
        task["outcome"] = task_outcome(task)
        return task

    # ── 人工动作 ────────────────────────────────────────────

    def set_assignee(
        self, task_id: str, *, assignee_type: str, assignee_id: str,
        assignee_name: str, actor: str = "",
    ) -> Dict[str, Any]:
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            conn.execute(
                "UPDATE tasks SET assignee_type=?, assignee_id=?, assignee_name=?, "
                "space_id=?, updated_at=? WHERE task_id=?",
                (assignee_type, assignee_id, assignee_name,
                 # 改派到有明确 Space 的员工才跟随迁移；派给人类/未绑定
                 # 保留原归属，不 evict 出原 Space（同 takeover 口径）。
                 self._resolve_space(assignee_type, assignee_id)
                 or row["space_id"],
                 time.time(), task_id),
            )
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=None,
                event="assignee_changed", status_from=str(row["status"]),
                status_to=str(row["status"]), actor_type="human",
                actor_id=actor, detail={
                    "from": {
                        "type": row["assignee_type"], "id": row["assignee_id"],
                        "name": row["assignee_name"],
                    },
                    "to": {
                        "type": assignee_type, "id": assignee_id,
                        "name": assignee_name,
                    },
                },
            )
        return self.get_task(task_id) or {}

    def takeover(
        self, task_id: str, *, principal: str, reason: str = ""
    ) -> Dict[str, Any]:
        """人工接管：把任务从自动执行者转给人类操作员（不伪造执行）。

        * 只有非终态/失败/待审核任务可以接管；执行中 409（先中止再接管），
          已完成 409（没有可接管的活），已取消 409；
        * 接管后状态落"待执行"，负责人变成人类，并给每个未完成子步骤打上
          人工保持（``human_hold``），后续 goal 投影不会把接管改回去；
        * ``space_id`` 保留原归属：它是任务所属公司/Space，不是执行者
          绑定。置 NULL 会让任务从原 Space 视图消失（主人接管后在原
          上下文找不到），且 NULL 行对所有 visible_space_ids 可见，
          隔离反被放宽成全局——故不置 NULL、不走全局可见；
        * 真实执行重新开始（running）或任务到达真实终态时，人工保持解除。
        """
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            current = str(row["status"])
            if current == LedgerStatus.RUNNING.value:
                raise LedgerError(
                    409, "task_running",
                    "任务仍在执行中，请先中止执行再人工接管",
                )
            if current == LedgerStatus.COMPLETED.value:
                raise LedgerError(409, "task_completed", "任务已完成，无需人工接管")
            if current == LedgerStatus.CANCELLED.value:
                raise LedgerError(409, "task_cancelled", "任务已取消，不能人工接管")
            conn.execute(
                "UPDATE tasks SET status=?, assignee_type='human', assignee_id=?, "
                "assignee_name=?, human_hold=1, updated_at=?, last_seen_at=? "
                "WHERE task_id=?",
                (LedgerStatus.PENDING.value, principal, principal, now, now, task_id),
            )
            conn.execute(
                "UPDATE task_steps SET status=?, status_source='human_takeover', "
                "assignee_type='human', assignee_id=?, assignee_name=?, human_hold=1, "
                "last_seen_at=? WHERE task_id=? AND status NOT IN (?,?)",
                (
                    LedgerStatus.PENDING.value, principal, principal, now, task_id,
                    LedgerStatus.COMPLETED.value, LedgerStatus.CANCELLED.value,
                ),
            )
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=None,
                event="takeover", status_from=current,
                status_to=LedgerStatus.PENDING.value, actor_type="human",
                actor_id=principal, reason=reason or None,
                detail={"previous_assignee": {
                    "type": row["assignee_type"], "id": row["assignee_id"],
                    "name": row["assignee_name"],
                }, "space_id": row["space_id"]},
            )
        return self.get_task(task_id) or {}

    def record_retry_request(
        self, task_id: str, *, step_key: Optional[str], principal: str,
        reason: str = "",
    ) -> None:
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=step_key,
                event="retry_requested", status_from=str(row["status"]),
                status_to=None, actor_type="human", actor_id=principal,
                reason=reason or None,
            )

    # -- 独立审查强制门（任务市场分片B，Hughes 2026-12-19）--
    # 唯一强制点在本账本：TS 判定核只判票面（author 由服务端真值
    # 传入），自审/跨 Space 审查者在此拒绝且零副作用；API 预检与
    # 落裁决共用 _check_review_independence 一处实现，不重复校验。

    @staticmethod
    def _normalize_reviewers(
        reviewers: Optional[Sequence[str]],
        detail: Optional[Dict[str, Any]],
    ) -> List[str]:
        raw: Sequence[Any] = reviewers or ()
        if not raw and detail:
            raw = detail.get("reviewers") or ()
        seen: List[str] = []
        for item in raw:
            rid = str(item or "").strip()
            if rid and rid not in seen:
                seen.append(rid)
        return seen

    def _check_review_independence(
        self, conn: sqlite3.Connection, row: sqlite3.Row,
        reviewers: List[str],
        member_check: Optional[Callable[[str, str], bool]],
    ) -> None:
        """审查独立性：审查者非空、不得是执行者/创建者/步执行者、
        必须是任务 Space 成员。任一不合规 raise，事务回滚零副作用。"""
        if not reviewers:
            raise LedgerError(
                400, "reviewers_required",
                "审查必须给出审查者，匿名裁决不落账",
            )
        authors = {
            str(row["assignee_id"] or "").strip(),
            str(row["owner_account_id"] or "").strip(),
        }
        # 工作步执行者算作者；审查子任务（标记或 assignment 指认）
        # 的 assignee 是审查者本人，绝不进作者集——否则自动派的
        # 审查者落结论必被自审门拒。
        authors.update(
            str(r[0] or "").strip()
            for r in conn.execute(
                "SELECT s.assignee_id FROM task_steps s "
                f"WHERE s.task_id=? AND NOT {self._REVIEW_STEP_SQL}",
                (row["task_id"],),
            )
        )
        authors.discard("")
        clash = [r for r in reviewers if r in authors]
        if clash:
            raise LedgerError(
                403, "self_review_forbidden",
                f"执行者/创建者不得审查自己的任务：{', '.join(clash)}",
            )
        check = member_check
        if check is None:
            from src.company_space import is_space_member

            check = is_space_member
        space_id = str(row["space_id"] or "")
        for reviewer in reviewers:
            try:
                member = bool(check(space_id, reviewer))
            except Exception:  # noqa: BLE001 - 成员判定失败即拒绝
                member = False
            if not member:
                raise LedgerError(
                    403, "reviewer_not_in_space",
                    f"审查者不是该 Space 成员：{reviewer}",
                )

    def _reviewing_row(
        self, conn: sqlite3.Connection, task_id: str, space_id: str,
    ) -> sqlite3.Row:
        row = conn.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        # Neutral 404 for missing or cross-Space (no existence leak).
        if row is None or str(row["space_id"] or "") != str(space_id or ""):
            raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
        if str(row["status"]) != LedgerStatus.REVIEWING.value:
            raise LedgerError(
                409, "task_not_reviewing",
                f"任务不在待审核状态：{row['status']}",
            )
        return row

    def assert_review_independence(
        self, task_id: str, *, space_id: str,
        reviewers: Sequence[str],
        member_check: Optional[Callable[[str, str], bool]] = None,
    ) -> None:
        """落裁决前预检（API 在调用 TS 判定核前用）：与
        record_review_verdict 同一实现，拒绝时任务零变化。"""
        normalized = self._normalize_reviewers(reviewers, None)
        with self._tx() as conn:
            row = self._reviewing_row(conn, task_id, space_id)
            self._check_review_independence(
                conn, row, normalized, member_check)

    @staticmethod
    def _escalate_to_approval(
        task: Dict[str, Any], reviewers: List[str],
        detail: Dict[str, Any],
    ) -> Dict[str, Any]:
        """escalate 汇入既有 workflow_approvals 审批面（唯一待决
        账，kind='task_review'、ref_id=task_id）；同任务已有
        pending 待办则复用，重复 escalate 不重复建单。"""
        from src.workflow.store import get_workflow_store

        store = get_workflow_store()
        task_id = str(task.get("task_id") or "")
        for existing in store.list_approvals(status="pending", limit=200):
            if (existing.get("kind") in ("task_review", "review_escalation")
                    and existing.get("ref_id") == task_id):
                return existing
        owner = str(task.get("owner_account_id") or "")
        assignee = task.get("assignee") or {}
        return store.create_approval(
            run_id="", step_id="", node_id="",
            def_id="task-review-escalation",
            title=f"审查升级待裁决：{task.get('title') or task_id}",
            operation="task_review_escalation",
            reason=(
                "独立审查分歧升级（escalate），任务保持待审核；"
                f"审查者：{', '.join(reviewers)}"
            ),
            approvers=[owner] if owner else [],
            submitted_by=reviewers[0] if reviewers else "",
            owner_account_id=owner,
            timeout_seconds=0,
            kind="task_review",
            proposer=reviewers[0] if reviewers else "",
            impact="裁决前任务不完成、不打回，保持 human_hold",
            consequence="批准/拒绝后由审查面按裁决续走 pass/fail",
            targets=[task_id],
            action_text="裁决审查升级（通过交付或打回重做）",
            source="task_review",
            ref_id=task_id,
            space_id=str(task.get("space_id") or ""),
            agent_id=str(assignee.get("id") or ""),
        )

    def record_review_verdict(
        self, task_id: str, *, space_id: str, verdict: str,
        reviewers: Optional[Sequence[str]] = None,
        detail: Optional[Dict[str, Any]] = None,
        member_check: Optional[Callable[[str, str], bool]] = None,
        approval_sink: Optional[
            Callable[[Dict[str, Any], List[str], Dict[str, Any]],
                     Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Peer-review gate (V4 review/debate, Hughes 2026-12-19).

        The verdict itself is judged ONLY by the TS review core
        (src/dual_engine/review_debate.py); this ledger is the
        single truth that applies it AND the single independence
        gate: reviewers must be named, must not be the assignee /
        creator (owner_account_id) / any step assignee, and must
        be members of the task Space -- self-review or cross-Space
        reviewers are rejected with zero side effects. Only a
        ``reviewing`` task in the caller's Space may be judged:
        ``pass`` completes it, ``fail`` sends it back to
        ``running`` for rework (attempt_count + 1), ``escalate``
        keeps it ``reviewing`` under human_hold and files one
        pending todo on the existing workflow_approvals surface
        (kind='task_review', returned as ``review_approval``).
        Cross-Space / non-reviewing / unknown verdict fail closed
        with no state change. Every verdict lands as a
        ``review_verdict`` task_runs event on this one ledger.
        """
        verdict_value = str(verdict or "").strip().lower()
        if verdict_value not in ("pass", "fail", "escalate"):
            raise LedgerError(
                400, "invalid_review_verdict",
                f"未知审查结论：{verdict_value}；可选 pass, fail, escalate",
            )
        normalized = self._normalize_reviewers(reviewers, detail)
        now = time.time()
        with self._tx() as conn:
            row = self._reviewing_row(conn, task_id, space_id)
            self._check_review_independence(
                conn, row, normalized, member_check)
            status_to = {
                "pass": LedgerStatus.COMPLETED.value,
                "fail": LedgerStatus.RUNNING.value,
                "escalate": LedgerStatus.REVIEWING.value,
            }[verdict_value]
            conn.execute(
                "UPDATE tasks SET status=?, human_hold=?, updated_at=?, "
                "completed_at=?, attempt_count=attempt_count+?, "
                "last_seen_at=? WHERE task_id=?",
                (
                    status_to,
                    1 if verdict_value == "escalate" else int(row["human_hold"] or 0),
                    now,
                    now if status_to == LedgerStatus.COMPLETED.value else None,
                    1 if verdict_value == "fail" else 0,
                    now,
                    task_id,
                ),
            )
            event_detail = {
                "verdict": verdict_value,
                **(detail or {}),
                "reviewers": normalized,
            }
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=None,
                event="review_verdict",
                status_from=LedgerStatus.REVIEWING.value,
                status_to=status_to, actor_type="review",
                actor_id=",".join(normalized),
                attempt=int(row["attempt_count"] or 0),
                detail=event_detail,
            )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101 - 刚更新的行不可能消失
        if verdict_value == "escalate":
            sink = approval_sink or self._escalate_to_approval
            try:
                task["review_approval"] = sink(task, normalized, event_detail)
            except LedgerError:
                raise
            except Exception as exc:  # noqa: BLE001
                # 裁决已落账且任务 human_hold 保持 reviewing；
                # 审批待办建单失败如实报错，重复 escalate 会
                # 复用/补建同一待办（去重见 _escalate_to_approval）。
                raise LedgerError(
                    503, "review_escalation_failed",
                    f"审查升级待办创建失败，任务保持待审核：{exc}",
                ) from exc
        return task

    # ── 任务市场：信誉投影 + 原子认领（2026-12-19）────────────
    # 信誉只从本台账既有任务/审查事件投影，不建第二账本/第二存储；
    # 认领是单条条件 UPDATE（Paperclip checkout 原子认领语义），
    # 并发只有一个成功。认领只定负责人、不执行：执行仍走
    # TeamOrchestrator + 审批既有通道，human_hold 任务拒绝认领。

    def reputation_projection(
        self, *, space_id: Optional[str] = None,
        assignee_ids: Optional[Sequence[str]] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """员工信誉投影：{assignee_id: 计数}，纯读本台账。

        completed/failed = 该员工名下终态任务；review_pass/fail =
        review_verdict 事件（归属任务当时的负责人）；current_load =
        pending/running/reviewing 在手任务。判定口径（调用方经
        rate_judgement.judge_rate）：successes=completed，
        trials=completed+failed+review_fail——review_pass 会把任务
        置 completed，计入 successes 即重复计数，故只作展示计数；
        review_fail 是额外一次失败尝试，计入 trials。
        space_id 给定时只投影该 Space 的任务（跨 Space 不串账）。
        """
        where = ["assignee_type IN ('employee','agent')", "assignee_id != ''"]
        params: List[Any] = []
        if space_id:
            where.append("space_id = ?")
            params.append(space_id)
        if assignee_ids is not None:
            ids = list(dict.fromkeys(str(i) for i in assignee_ids if str(i)))
            if not ids:
                return {}
            where.append(f"assignee_id IN ({','.join('?' for _ in ids)})")
            params.extend(ids)
        clause = " AND ".join(where)
        out: Dict[str, Dict[str, Any]] = {}

        def _bucket(aid: str) -> Dict[str, Any]:
            return out.setdefault(aid, {
                "assignee_id": aid, "completed": 0, "failed": 0,
                "review_pass": 0, "review_fail": 0, "current_load": 0,
            })

        with self._lock:
            conn = self._connection()
            for row in conn.execute(
                "SELECT assignee_id, status, COUNT(*) AS c FROM tasks "
                f"WHERE {clause} GROUP BY assignee_id, status", params,
            ):
                bucket = _bucket(str(row["assignee_id"]))
                status = str(row["status"])
                if status == LedgerStatus.COMPLETED.value:
                    bucket["completed"] += int(row["c"])
                elif status == LedgerStatus.FAILED.value:
                    bucket["failed"] += int(row["c"])
                elif status in (LedgerStatus.PENDING.value,
                                LedgerStatus.RUNNING.value,
                                LedgerStatus.REVIEWING.value):
                    bucket["current_load"] += int(row["c"])
            review_where = clause.replace("assignee_", "t.assignee_")
            review_where = review_where.replace("space_id", "t.space_id")
            for row in conn.execute(
                "SELECT t.assignee_id AS aid, "
                "json_extract(r.detail_json, '$.verdict') AS verdict, "
                "COUNT(*) AS c FROM task_runs r "
                "JOIN tasks t ON t.task_id = r.task_id "
                f"WHERE r.event = 'review_verdict' AND {review_where} "
                "GROUP BY t.assignee_id, verdict", params,
            ):
                bucket = _bucket(str(row["aid"]))
                if str(row["verdict"]) == "pass":
                    bucket["review_pass"] += int(row["c"])
                elif str(row["verdict"]) == "fail":
                    bucket["review_fail"] += int(row["c"])
        for bucket in out.values():
            bucket["successes"] = bucket["completed"]
            bucket["trials"] = (bucket["completed"] + bucket["failed"]
                                + bucket["review_fail"])
        return out

    def claim_task(
        self, task_id: str, *, assignee_id: str, assignee_name: str = "",
        claimant_space_id: str = "", actor: str = "", via: str = "claim",
        detail: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """原子认领一件待分配任务（市场 claim / auto-assign 共用）。

        只有 pending_assignment 且非 human_hold 的任务可认领；任务
        Space 非空时认领者 Space 必须一致，否则中性 404（与不存在
        同形，不泄露）；任务无 Space 时认领者 Space 成为任务 Space。
        已被自己/他人认领或状态已变一律 409。条件 UPDATE 单条原子
        执行，并发认领只有一个 rowcount=1。成功落 task_claimed
        事件（同一台账），状态 pending_assignment → pending。
        """
        claimant_space = str(claimant_space_id or "").strip()
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            task_space = str(row["space_id"] or "").strip() if row else ""
            if row is None or (task_space and claimant_space != task_space):
                raise LedgerError(404, "task_not_found",
                                  f"任务不存在：{task_id}")
            if int(row["human_hold"] or 0):
                raise LedgerError(
                    409, "task_human_hold",
                    "任务在人工保持中，认领不能绕过审批/接管边界")
            if str(row["status"]) != LedgerStatus.PENDING_ASSIGNMENT.value:
                if str(row["assignee_id"] or "") == str(assignee_id):
                    raise LedgerError(
                        409, "task_already_claimed_by_self",
                        "这件任务已经由该员工认领，不能重复认领")
                raise LedgerError(
                    409, "task_not_claimable",
                    f"任务不在待分配状态：{row['status']}")
            cur = conn.execute(
                "UPDATE tasks SET status=?, assignee_type='employee', "
                "assignee_id=?, assignee_name=?, space_id=?, "
                "updated_at=?, last_seen_at=? WHERE task_id=? "
                "AND status=? AND human_hold=0",
                (LedgerStatus.PENDING.value, str(assignee_id),
                 str(assignee_name or ""), task_space or claimant_space or None,
                 now, now, task_id,
                 LedgerStatus.PENDING_ASSIGNMENT.value),
            )
            if int(cur.rowcount or 0) != 1:
                raise LedgerError(409, "task_claim_conflict",
                                  "任务已被他人认领")
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=None,
                event="task_claimed",
                status_from=LedgerStatus.PENDING_ASSIGNMENT.value,
                status_to=LedgerStatus.PENDING.value,
                actor_type="human", actor_id=actor,
                detail={"via": via, "assignee_id": str(assignee_id),
                        **(detail or {})},
            )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101 - 刚更新的行不可能消失
        return task

    def claim_next_task(
        self, *, assignee_id: str, assignee_name: str = "",
        claimant_space_id: str = "", actor: str = "",
        via: str = "claim_next", now: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        """按调度序认领下一件待分配任务（重要先做真消费点）。

        候选 = pending_assignment + 非 human_hold + 非 deferred，
        Space 收敛同 claim_task（任务 Space 非空须与认领者一致，
        无 Space 任务可认领）；排序 = 有效优先级（含 aging）
        降序、同档 FIFO。逐个走 claim_task 原子条件 UPDATE，
        被抢（409）顺延下一件；无候选返回 None，不造假。
        """
        claimant_space = str(claimant_space_id or "").strip()
        page = self.list_tasks(
            status=LedgerStatus.PENDING_ASSIGNMENT.value,
            deferred=False, limit=200, offset=0,
            sort_by="priority", now=now)
        for item in page["items"]:
            task_space = str(item.get("space_id") or "").strip()
            if task_space and task_space != claimant_space:
                continue
            if item.get("human_hold"):
                continue
            try:
                return self.claim_task(
                    str(item["task_id"]), assignee_id=assignee_id,
                    assignee_name=assignee_name,
                    claimant_space_id=claimant_space, actor=actor,
                    via=via,
                    detail={"priority": item.get("priority"),
                            "effective_priority":
                                item.get("effective_priority")})
            except LedgerError as exc:
                if exc.status_code == 409:
                    continue
                raise
        return None

    def record_review_assignment(
        self, task_id: str, *, space_id: str, assigned: bool,
        detail: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """审查派活留痕（V3-V10 收口分片 B）：自动选审查 Bot 的结果
        只落本账本一条 run 事件，不改任务状态——派到人仍 ``reviewing``
        等审查结论；无可用审查者/登记拒绝同样如实留痕停 ``reviewing``，
        绝不造假通过。跨 Space/非 reviewing fail-closed（中性 404/409）。
        """
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None or str(row["space_id"] or "") != str(space_id or ""):
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            if str(row["status"]) != LedgerStatus.REVIEWING.value:
                raise LedgerError(
                    409, "task_not_reviewing",
                    f"任务不在待审核状态：{row['status']}",
                )
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=None,
                event="review_assigned" if assigned
                else "review_assignment_unavailable",
                status_from=LedgerStatus.REVIEWING.value,
                status_to=LedgerStatus.REVIEWING.value,
                actor_type="review", actor_id="peer_review",
                attempt=int(row["attempt_count"] or 0),
                detail=dict(detail or {}),
            )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101
        return task

    def apply_review_escalation_decision(
        self, task_id: str, *, space_id: str, decision: str,
        decided_by: str = "", approval_id: str = "", comment: str = "",
    ) -> Dict[str, Any]:
        """Hughes 对 review escalate 的裁决落账本（单一审批权威=
        workflow_approvals，本方法只推进任务状态机）：``approved``
        接受交付 -> completed；``rejected`` 打回重做 -> running
        且 attempt_count + 1；两者都清 human_hold。只认仍在
        ``reviewing`` + human_hold 的任务（escalate 的形态），
        跨 Space 中性 404，其余形态 409 fail-closed 不改状态。
        """
        decision_value = str(decision or "").strip().lower()
        if decision_value not in ("approved", "rejected"):
            raise LedgerError(
                400, "invalid_decision",
                f"未知裁决：{decision_value}；可选 approved, rejected",
            )
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None or str(row["space_id"] or "") != str(space_id or ""):
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            if str(row["status"]) != LedgerStatus.REVIEWING.value or not int(
                    row["human_hold"] or 0):
                raise LedgerError(
                    409, "task_not_escalated",
                    "任务不在 escalate 待裁决状态（reviewing+human_hold）",
                )
            status_to = (
                LedgerStatus.COMPLETED.value
                if decision_value == "approved"
                else LedgerStatus.RUNNING.value
            )
            conn.execute(
                "UPDATE tasks SET status=?, human_hold=0, updated_at=?, "
                "completed_at=?, attempt_count=attempt_count+?, "
                "last_seen_at=? WHERE task_id=?",
                (
                    status_to, now,
                    now if status_to == LedgerStatus.COMPLETED.value else None,
                    1 if decision_value == "rejected" else 0,
                    now, task_id,
                ),
            )
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=None,
                event="review_escalation_decided",
                status_from=LedgerStatus.REVIEWING.value,
                status_to=status_to, actor_type="human",
                actor_id=str(decided_by or ""),
                attempt=int(row["attempt_count"] or 0),
                detail={
                    "decision": decision_value,
                    "approval_id": str(approval_id or ""),
                    "comment": str(comment or ""),
                },
            )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101
        return task

    def clear_human_hold(self, task_id: str) -> None:
        with self._tx() as conn:
            conn.execute(
                "UPDATE tasks SET human_hold=0, updated_at=? WHERE task_id=?",
                (time.time(), task_id),
            )
            conn.execute(
                "UPDATE task_steps SET human_hold=0 WHERE task_id=?", (task_id,)
            )

    # ── 迁移 ────────────────────────────────────────────────

    @staticmethod
    def _read_json_file(path: str) -> Any:
        return load_json_file(path)

    @staticmethod
    def _iter_jsonl(path: str) -> Iterator[Dict[str, Any]]:
        opener = gzip.open if path.endswith(".gz") else open
        try:
            with opener(path, "rt", encoding="utf-8") as handle:
                while True:
                    # Segmented read (audit-line cap precedent):
                    # iteration materialises a giant/gzip-bomb line
                    # whole; oversize lines are skipped, not parsed.
                    chunk = handle.readline(_ARCHIVE_LINE_CAP + 1)
                    if not chunk:
                        break
                    if len(chunk) > _ARCHIVE_LINE_CAP \
                            and not chunk.endswith("\n"):
                        while chunk and not chunk.endswith("\n"):
                            chunk = handle.readline(
                                _ARCHIVE_LINE_CAP + 1)
                        continue
                    text = chunk.strip()
                    if not text:
                        continue
                    try:
                        payload = json.loads(text)
                    except (ValueError, RecursionError):
                        logger.warning("task_ledger: unreadable archive line in %s", path)
                        continue
                    if isinstance(payload, dict):
                        yield payload
        except OSError as exc:
            logger.warning("task_ledger: cannot read archive shard %s: %s", path, exc)

    @staticmethod
    def _source_paths(
        goals_path: str,
    ) -> Tuple[str, List[str], List[str]]:
        """把源拆成（热文件, 归档全量分片, 归档索引分片），顺序固定。"""
        directory = os.path.dirname(os.path.abspath(goals_path))
        stem = os.path.basename(goals_path)
        full: List[str] = []
        index: List[str] = []
        if os.path.isdir(directory):
            for name in sorted(os.listdir(directory)):
                if not name.startswith(stem + ".archive-"):
                    continue
                if not (name.endswith(".jsonl") or name.endswith(".jsonl.gz")):
                    continue
                path = os.path.join(directory, name)
                if ".archive-index-" in name:
                    index.append(path)
                else:
                    full.append(path)
        return os.path.abspath(goals_path), full, index

    def _source_fingerprint(self, goals_path: str) -> Tuple[str, Tuple[str, List[str], List[str]]]:
        """源指纹：热文件做内容哈希，归档分片只做 stat 清单哈希。

        归档是只追加的分片，逐字节哈希几十 MB 会让每次启动都读满磁盘；
        用 ``名字:大小:mtime`` 判定"归档有没有变过"足够可靠，且热文件
        （真正会被改写的部分）仍然逐字节哈希。
        """
        paths = self._source_paths(goals_path)
        hot_path, full_files, index_files = paths
        hasher = hashlib.sha256()
        if os.path.exists(hot_path):
            with open(hot_path, "rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 256), b""):
                    hasher.update(chunk)
        for path in [*full_files, *index_files]:
            try:
                stat = os.stat(path)
            except OSError:
                continue
            hasher.update(
                f"{os.path.basename(path)}:{stat.st_size}:{stat.st_mtime_ns}".encode()
            )
        return hasher.hexdigest(), paths

    def _read_entries(
        self, goals_path: str, paths: Optional[Tuple[str, List[str], List[str]]] = None
    ) -> List[Dict[str, Any]]:
        """读热文件 + 归档分片，按"热 > 全量 > 索引"去重。

        索引摘要没有 ``tasks``，只用来补全量分片与热文件里都不存在的旧目标；
        这类目标导入后台账里是一张"没有子步骤"的任务卡（如实，不编造步骤）。
        """
        hot_path, full_files, index_files = paths or self._source_paths(goals_path)
        entries: List[Dict[str, Any]] = []
        seen: set = set()
        if os.path.exists(hot_path):
            try:
                data = self._read_json_file(hot_path)
            except (OSError, ValueError) as exc:
                raise LedgerError(
                    500, "migration_source_unreadable",
                    f"目标记录文件无法读取：{hot_path}（{exc}）",
                ) from exc
            if isinstance(data, dict):
                for goal_id, entry in data.items():
                    if isinstance(entry, dict):
                        item = dict(entry)
                        item.setdefault("goal_id", str(goal_id))
                        if item.get("goal_id"):
                            entries.append(item)
                            seen.add(str(item["goal_id"]))
        for path in [*full_files, *index_files]:
            for entry in self._iter_jsonl(path):
                goal_id = str(entry.get("goal_id") or "").strip()
                if goal_id and goal_id in seen:
                    continue
                # 没有 goal_id 的坏行也保留，交给导入阶段计入 skipped 原因，
                # 否则"跳过了多少条"会变成静默丢失。
                entries.append(entry)
                if goal_id:
                    seen.add(goal_id)
        return entries

    def _source_entries(
        self, goals_path: str
    ) -> Tuple[List[Dict[str, Any]], str]:
        """读全部源条目 + 源指纹（一致性核对与演练用）。"""
        fingerprint, paths = self._source_fingerprint(goals_path)
        return self._read_entries(goals_path, paths), fingerprint

    def _import_entries(
        self,
        conn: sqlite3.Connection,
        entries: Iterable[Dict[str, Any]],
        migration_id: str,
        *,
        default_owner: str = "",
    ) -> Dict[str, Any]:
        counts: Dict[str, Any] = {
            "tasks_imported": 0, "steps_imported": 0,
            "runs_imported": 0, "skipped": 0,
            "skipped_reasons": {},
        }

        def _skip(reason: str) -> None:
            counts["skipped"] += 1
            bucket = counts["skipped_reasons"]
            bucket[reason] = int(bucket.get(reason) or 0) + 1

        now = time.time()
        for entry in entries:
            goal_id = str(entry.get("goal_id") or "").strip()
            if not goal_id:
                _skip("missing_goal_id")
                continue
            existing = conn.execute(
                "SELECT task_id FROM tasks WHERE task_id = ?", (goal_id,)
            ).fetchone()
            if existing is not None:
                _skip("already_in_ledger")
                continue
            raw_state = str(entry.get("state") or "").strip().lower()
            mapped = map_goal_state(raw_state)
            steps = [t for t in (entry.get("tasks") or []) if isinstance(t, dict)]
            assignee_type, assignee_id, assignee_name = _resolve_task_assignee(
                entry, steps
            )
            if mapped is LedgerStatus.PENDING_ASSIGNMENT and assignee_type != "none":
                mapped = LedgerStatus.PENDING
            started = _epoch(entry.get("started_at"))
            if started is None:
                started = min(
                    (v for v in (_epoch(s.get("started_at")) for s in steps)
                     if v is not None),
                    default=None,
                )
            completed = _epoch(entry.get("completed_at"))
            if completed is None and mapped.value in TERMINAL_STATUSES:
                completed = max(
                    (v for v in (_epoch(s.get("completed_at")) for s in steps)
                     if v is not None),
                    default=None,
                )
            conn.execute(
                "INSERT INTO tasks(task_id, goal_id, title, description, status, "
                "status_source, assignee_type, assignee_id, assignee_name, "
                "owner_account_id, space_id, project_id, artifacts_json, error, technical_detail, "
                "created_at, started_at, completed_at, updated_at, attempt_count, "
                "archived, human_hold, priority, source, migration_id, last_seen_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    goal_id, goal_id,
                    str(entry.get("natural_language") or "") or goal_id,
                    str(entry.get("description") or ""),
                    mapped.value, raw_state or "unknown", assignee_type,
                    assignee_id, assignee_name,
                    str(entry.get("owner_account_id") or "")
                    or str(default_owner or ""),
                    self._resolve_space(assignee_type, assignee_id,
                                        entry.get("space_id")),
                    entry.get("project_id"),
                    _json_dumps(_json_list(entry.get("artifacts"))),
                    entry.get("error"), entry.get("technical_detail"),
                    _epoch(entry.get("created_at")), started, completed, now,
                    0, 1 if entry.get("archived") else 0, 0,
                    normalize_priority(entry.get("priority")) or DEFAULT_PRIORITY,
                    "migration", migration_id, now,
                ),
            )
            counts["tasks_imported"] += 1
            counts["runs_imported"] += self._append_run(
                conn, task_id=goal_id, step_id=None, step_key=None,
                event="migrated", status_from=None, status_to=mapped.value,
                actor_type="system", actor_id="",
                detail={"migration_id": migration_id, "raw_state": raw_state},
            )
            for index, step in enumerate(steps):
                step_key = str(step.get("id") or "").strip()
                if not step_key:
                    _skip("step_missing_id")
                    continue
                status_raw = str(step.get("status") or "").strip().lower()
                s_type, s_id, s_name = _resolve_assignee(step)
                s_status = map_step_status(
                    status_raw, has_assignee=s_type != "none"
                )
                step_id = uuid.uuid4().hex
                conn.execute(
                    "INSERT INTO task_steps(step_id, task_id, step_key, seq, name, "
                    "description, status, status_source, capability_id, assignee_type, "
                    "assignee_id, assignee_name, dependencies_json, inputs_json, "
                    "artifacts_json, error, technical_detail, started_at, completed_at, "
                    "attempt_count, human_hold, last_seen_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        step_id, goal_id, step_key, index,
                        str(step.get("name") or "") or step_key,
                        str(step.get("description") or ""),
                        s_status.value, status_raw or "unknown",
                        step.get("capability_id"), s_type, s_id, s_name,
                        _json_dumps(list(step.get("dependencies") or [])),
                        _json_dumps(step.get("inputs") or {}),
                        _json_dumps(_json_list(step.get("artifacts"))),
                        step.get("error"), step.get("technical_detail"),
                        _epoch(step.get("started_at")),
                        _epoch(step.get("completed_at")),
                        1 if s_status is LedgerStatus.RUNNING else 0, 0, now,
                    ),
                )
                counts["steps_imported"] += 1
                counts["runs_imported"] += self._append_run(
                    conn, task_id=goal_id, step_id=step_id, step_key=step_key,
                    event="migrated", status_from=None, status_to=s_status.value,
                    actor_type="system", actor_id="",
                    detail={"migration_id": migration_id},
                )
        return counts

    def migrate_from_goals(
        self, goals_path: str, *, force: bool = False, default_owner: str = "",
    ) -> Dict[str, Any]:
        """把 ``jarvis_goals.json``（含归档分片）导入台账。可重复执行。

        * 同一份源指纹 + 已有成功迁移 → 直接返回 ``skipped``（不重复导入，
          也不重新解析归档分片）；
        * ``force=True`` 时重跑：已有任务卡跳过（不覆盖活数据），只补新目标；
        * 整个导入在单个 ``BEGIN IMMEDIATE`` 事务内完成，失败即回滚；
        * 源文件只读，绝不改写；``skipped`` 会附带原因分布，不只报成功数。
        """
        source_hash, paths = self._source_fingerprint(goals_path)
        source_path = os.path.abspath(goals_path)
        with self._lock:
            previous = self._connection().execute(
                "SELECT * FROM migration_runs m WHERE m.source_path = ? AND "
                "m.source_sha256 = ? AND m.status = 'completed' AND EXISTS ("
                "  SELECT 1 FROM tasks t WHERE t.migration_id = m.migration_id"
                ") ORDER BY m.finished_at DESC LIMIT 1",
                (source_path, source_hash),
            ).fetchone()
        if previous is not None and not force:
            return {
                "status": "skipped",
                "reason": "source unchanged since last completed migration",
                "migration_id": previous["migration_id"],
                "source_path": source_path,
                "source_sha256": source_hash,
                "entries": int(previous["entries_scanned"]),
                "tasks_imported": int(previous["tasks_imported"]),
                "steps_imported": int(previous["steps_imported"]),
                "runs_imported": int(previous["runs_imported"]),
                "skipped": int(previous["skipped"]),
                "skipped_reasons": {},
            }
        entries = self._read_entries(goals_path, paths)
        migration_id = uuid.uuid4().hex
        started_at = time.time()
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO migration_runs(migration_id, source_path, source_sha256, "
                "started_at, entries_scanned, status) VALUES (?,?,?,?,?,'running')",
                (migration_id, source_path, source_hash, started_at, len(entries)),
            )
        try:
            with self._tx() as conn:
                counts = self._import_entries(
                    conn, entries, migration_id, default_owner=default_owner
                )
                conn.execute(
                    "UPDATE migration_runs SET status='completed', finished_at=?, "
                    "entries_scanned=?, tasks_imported=?, steps_imported=?, "
                    "runs_imported=?, skipped=? WHERE migration_id=?",
                    (
                        time.time(), len(entries), counts["tasks_imported"],
                        counts["steps_imported"], counts["runs_imported"],
                        counts["skipped"], migration_id,
                    ),
                )
        except Exception as exc:
            logger.error("task_ledger: migration %s failed: %s", migration_id, exc)
            with self._tx() as conn:
                conn.execute(
                    "UPDATE migration_runs SET status='failed', finished_at=?, "
                    "error=? WHERE migration_id=?",
                    (time.time(), f"{type(exc).__name__}: {exc}", migration_id),
                )
            if isinstance(exc, LedgerError):
                raise
            raise LedgerError(
                500, "migration_failed", f"任务台账迁移失败，已回滚：{exc}"
            ) from exc
        return {
            "status": "completed",
            "migration_id": migration_id,
            "source_path": source_path,
            "source_sha256": source_hash,
            "entries": len(entries),
            **counts,
        }

    def rollback_migration(self, migration_id: str) -> Dict[str, Any]:
        """回滚一次迁移：删掉该次导入的任务/步骤/记录（源文件不受影响）。"""
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM migration_runs WHERE migration_id = ?",
                (migration_id,),
            ).fetchone()
            if row is None:
                raise LedgerError(
                    404, "migration_not_found", f"迁移记录不存在：{migration_id}"
                )
            task_ids = [
                str(item["task_id"])
                for item in conn.execute(
                    "SELECT task_id FROM tasks WHERE migration_id = ?",
                    (migration_id,),
                ).fetchall()
            ]
            for task_id in task_ids:
                conn.execute("DELETE FROM task_runs WHERE task_id = ?", (task_id,))
                conn.execute("DELETE FROM task_steps WHERE task_id = ?", (task_id,))
                conn.execute("DELETE FROM tasks WHERE task_id = ?", (task_id,))
            conn.execute(
                "UPDATE migration_runs SET status='rolled_back', finished_at=? "
                "WHERE migration_id=?",
                (time.time(), migration_id),
            )
        return {"migration_id": migration_id, "tasks_deleted": len(task_ids)}

    # ── 手动子任务与批量操作（A1）────────────────────────────
    #
    # 台账此前只有 goal 投影的子步骤（``sync_goal`` 写穿透）：任务中心
    # 想"手动拆一个子任务、批量改一批任务"没有入口。这里补手动子任务
    # （``step_key = manual-…``，与投影步骤同一张表、同一七态）与任务级
    # 手动改状态/删任务。手动改状态会打 ``human_hold`` —— 与人工接管
    # 同一语义：之后 goal 投影不再把它改回去，否则批量改完下次同步
    # 又悄悄变回去。

    def _sync_parent_from_subtasks(
        self, conn: sqlite3.Connection, task_id: str, *, actor: str = ""
    ) -> Optional[str]:
        """子任务变了之后，把父任务状态对齐（同一事务内调用）。

        * 子任务全完成、父任务还在干活态（待分配 / 待执行 / 执行中）→
          父任务完成，并记一条 ``subtasks_all_completed`` 执行记录，标明
          这是子任务推导的；
        * 父任务是“等你确认”（reviewing）时不自动完成 —— 还要人看一眼，
          不能悄悄替人拍板；失败 / 已取消的父任务也不动；
        * 父任务曾因“子任务全完成”自动完成过，后来又有子任务被改回未完成
          或新加了子任务 → 父任务回到待执行（只认 ``subtasks_all_completed``
          这条推导记录；人亲手点的完成、目标投影的完成都不回退）。

        返回父任务的新状态，未变返回 None。
        """
        row = conn.execute(
            "SELECT status FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if row is None:
            return None
        parent_status = str(row["status"])
        steps = conn.execute(
            "SELECT status FROM task_steps WHERE task_id = ?", (task_id,)
        ).fetchall()
        if not steps:
            return None
        total = len(steps)
        done = sum(
            1
            for item in steps
            if str(item["status"]) == LedgerStatus.COMPLETED.value
        )
        now = time.time()
        if done == total and parent_status in (
            LedgerStatus.PENDING_ASSIGNMENT.value,
            LedgerStatus.PENDING.value,
            LedgerStatus.RUNNING.value,
        ):
            conn.execute(
                "UPDATE tasks SET status=?, human_hold=1, updated_at=?, "
                "completed_at=?, last_seen_at=? WHERE task_id=?",
                (LedgerStatus.COMPLETED.value, now, now, now, task_id),
            )
            self._transition_runs(
                conn, task_id=task_id, step_id=None, step_key=None,
                status_from=parent_status,
                status_to=LedgerStatus.COMPLETED.value,
                error=None, attempt=0,
            )
            self._append_run(
                conn, task_id=task_id, step_id=None, step_key=None,
                event="subtasks_all_completed", status_from=parent_status,
                status_to=LedgerStatus.COMPLETED.value, actor_type="human",
                actor_id=actor,
                detail={"done": done, "total": total, "derived_from": "subtasks"},
            )
            return LedgerStatus.COMPLETED.value
        if done < total and parent_status == LedgerStatus.COMPLETED.value:
            latest = conn.execute(
                "SELECT event FROM task_runs WHERE task_id=? "
                "AND status_to='completed' ORDER BY at DESC, rowid DESC LIMIT 1",
                (task_id,),
            ).fetchone()
            if latest is not None and str(latest["event"]) == "subtasks_all_completed":
                conn.execute(
                    "UPDATE tasks SET status=?, updated_at=?, completed_at=NULL, "
                    "last_seen_at=? WHERE task_id=?",
                    (LedgerStatus.PENDING.value, now, now, task_id),
                )
                self._append_run(
                    conn, task_id=task_id, step_id=None, step_key=None,
                    event="subtask_reopened",
                    status_from=LedgerStatus.COMPLETED.value,
                    status_to=LedgerStatus.PENDING.value, actor_type="human",
                    actor_id=actor,
                    detail={"done": done, "total": total, "derived_from": "subtasks"},
                )
                return LedgerStatus.PENDING.value
        return None

    def create_subtask(
        self,
        task_id: str,
        *,
        name: str,
        description: str = "",
        status: str = "pending",
        assignee_type: str = "none",
        assignee_id: str = "",
        assignee_name: str = "",
        actor: str = "",
        kind: str = "",
    ) -> Dict[str, Any]:
        name = str(name or "").strip()
        if not name:
            raise LedgerError(400, "subtask_name_required", "子任务名字不能为空")
        kind_value = str(kind or "").strip()
        if kind_value not in ("", PEER_REVIEW_KIND):
            raise LedgerError(
                400, "invalid_subtask_kind",
                f"未知子任务标记：{kind_value}；可选 {PEER_REVIEW_KIND}")
        is_review = kind_value == PEER_REVIEW_KIND
        status_value = str(status or "pending").strip().lower()
        if status_value not in ALL_STATUSES:
            raise LedgerError(
                400, "invalid_status", f"未知状态：{status_value}；可选 {', '.join(ALL_STATUSES)}"
            )
        now = time.time()
        with self._tx() as conn:
            task = conn.execute(
                "SELECT task_id FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if task is None:
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            max_seq = conn.execute(
                "SELECT MAX(seq) FROM task_steps WHERE task_id = ?", (task_id,)
            ).fetchone()[0]
            seq = int(max_seq or 0) + 1
            step_id = uuid.uuid4().hex
            # 审查子任务三重标记（step_key 前缀 + status_source +
            # capability_id + inputs.kind）：作者集/步骤计数排除
            # 认标记不认名字，改状态也不丢标记（见 update_subtask）。
            step_key = (f"review-{uuid.uuid4().hex[:12]}" if is_review
                        else f"manual-{uuid.uuid4().hex[:12]}")
            conn.execute(
                "INSERT INTO task_steps(step_id, task_id, step_key, seq, name, "
                "description, status, status_source, capability_id, assignee_type, "
                "assignee_id, assignee_name, dependencies_json, inputs_json, "
                "artifacts_json, error, technical_detail, started_at, completed_at, "
                "attempt_count, human_hold, last_seen_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    step_id, task_id, step_key, seq, name, description,
                    status_value,
                    PEER_REVIEW_KIND if is_review else "manual",
                    PEER_REVIEW_KIND if is_review else None,
                    assignee_type, assignee_id,
                    assignee_name, "[]",
                    _json_dumps({"kind": PEER_REVIEW_KIND})
                    if is_review else "{}",
                    "[]", None, None, None,
                    now if status_value in TERMINAL_STATUSES else None,
                    0, 0, now,
                ),
            )
            self._append_run(
                conn, task_id=task_id, step_id=step_id, step_key=step_key,
                event="created", status_from=None, status_to=status_value,
                actor_type="human", actor_id=actor,
                detail={"source": PEER_REVIEW_KIND if is_review
                        else "manual",
                        **({"kind": PEER_REVIEW_KIND} if is_review
                           else {})},
            )
            # 新子任务默认未完成：父任务若曾因“子任务全完成”自动完成过，
            # 现在要回到待执行，对得上。
            self._sync_parent_from_subtasks(conn, task_id, actor=actor)
        steps = self.list_steps(task_id)
        return next(item for item in steps if item["step_key"] == step_key)

    def update_subtask(
        self,
        task_id: str,
        step_key: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
        assignee_type: Optional[str] = None,
        assignee_id: Optional[str] = None,
        assignee_name: Optional[str] = None,
        actor: str = "",
    ) -> Dict[str, Any]:
        updates: Dict[str, Any] = {}
        if name is not None:
            name = str(name).strip()
            if not name:
                raise LedgerError(400, "subtask_name_required", "子任务名字不能为空")
            updates["name"] = name
        if description is not None:
            updates["description"] = str(description)
        status_value: Optional[str] = None
        if status is not None:
            status_value = str(status).strip().lower()
            if status_value not in ALL_STATUSES:
                raise LedgerError(
                    400, "invalid_status", f"未知状态：{status_value}；可选 {', '.join(ALL_STATUSES)}"
                )
            updates["status"] = status_value
            updates["status_source"] = "manual"
        if assignee_type is not None:
            updates["assignee_type"] = str(assignee_type)
        if assignee_id is not None:
            updates["assignee_id"] = str(assignee_id)
        if assignee_name is not None:
            updates["assignee_name"] = str(assignee_name)
        if not updates:
            step = next(
                (item for item in self.list_steps(task_id) if item["step_key"] == step_key),
                None,
            )
            if step is None:
                raise LedgerError(404, "step_not_found", f"任务 {task_id} 下不存在子任务 {step_key}")
            return step
        now = time.time()
        with self._tx() as conn:
            previous = conn.execute(
                "SELECT * FROM task_steps WHERE task_id = ? AND step_key = ?",
                (task_id, step_key),
            ).fetchone()
            if previous is None:
                raise LedgerError(404, "step_not_found", f"任务 {task_id} 下不存在子任务 {step_key}")
            if "status_source" in updates and _is_review_step(
                    self._step_row_to_dict(previous)):
                # 审查子任务改状态不丢标记（作者集/计数排除靠它）。
                updates["status_source"] = PEER_REVIEW_KIND
            if status_value is not None and status_value in TERMINAL_STATUSES:
                updates["completed_at"] = now
            elif status_value is not None:
                updates["completed_at"] = None
            updates["last_seen_at"] = now
            assignments = ", ".join(f"{key}=?" for key in updates)
            conn.execute(
                f"UPDATE task_steps SET {assignments} WHERE step_id=?",
                (*updates.values(), str(previous["step_id"])),
            )
            if status_value is not None and str(previous["status"]) != status_value:
                self._transition_runs(
                    conn, task_id=task_id, step_id=str(previous["step_id"]),
                    step_key=step_key, status_from=str(previous["status"]),
                    status_to=status_value, error=previous["error"], attempt=int(previous["attempt_count"] or 0),
                )
            if status_value is not None:
                self._sync_parent_from_subtasks(conn, task_id, actor=actor)
        step = next(
            (item for item in self.list_steps(task_id) if item["step_key"] == step_key),
            None,
        )
        assert step is not None  # noqa: S101 - 刚更新的行不可能消失
        return step

    def delete_subtask(self, task_id: str, step_key: str, *, actor: str = "") -> bool:
        with self._tx() as conn:
            previous = conn.execute(
                "SELECT * FROM task_steps WHERE task_id = ? AND step_key = ?",
                (task_id, step_key),
            ).fetchone()
            if previous is None:
                return False
            self._append_run(
                conn, task_id=task_id, step_id=str(previous["step_id"]),
                step_key=step_key, event="subtask_deleted",
                status_from=str(previous["status"]), status_to=None,
                actor_type="human", actor_id=actor,
                detail={"name": str(previous["name"])},
            )
            conn.execute(
                "DELETE FROM task_steps WHERE step_id=?", (str(previous["step_id"]),)
            )
            # 删掉最后一个没完成的子任务、或删掉已完成的子任务后，
            # 父任务状态都要重新对齐（全完成→完成 / 曾自动完成过→回待执行）。
            self._sync_parent_from_subtasks(conn, task_id, actor=actor)
            return True

    def set_task_status(
        self, task_id: str, *, status: str, actor: str = ""
    ) -> Dict[str, Any]:
        """手动改任务状态（批量改状态的单条实现）。

        状态非法 400；不存在 404。改完打 ``human_hold``：人工定的状态
        不再被 goal 投影覆盖（与人工接管同理），否则批量改完下次同步
        又悄悄变回去。
        """
        status_value = str(status or "").strip().lower()
        if status_value not in ALL_STATUSES:
            raise LedgerError(
                400, "invalid_status", f"未知状态：{status_value}；可选 {', '.join(ALL_STATUSES)}"
            )
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            previous_status = str(row["status"])
            conn.execute(
                "UPDATE tasks SET status=?, human_hold=1, updated_at=?, "
                "completed_at=?, last_seen_at=? WHERE task_id=?",
                (
                    status_value,
                    now,
                    now if status_value in TERMINAL_STATUSES else None,
                    now,
                    task_id,
                ),
            )
            if previous_status != status_value:
                self._transition_runs(
                    conn, task_id=task_id, step_id=None, step_key=None,
                    status_from=previous_status, status_to=status_value,
                    error=row["error"], attempt=int(row["attempt_count"] or 0),
                )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101 - 刚更新的行不可能消失
        return task

    def set_deferred(
        self, task_id: str, *, deferred: bool, actor: str = ""
    ) -> Dict[str, Any]:
        """把任务移进 / 移出“以后再说”桶（批量移桶的单条实现）。

        只改分桶标志，不改七态；同样打 ``human_hold``，人工定的分桶
        不再被 goal 投影覆盖（与人工改状态同理）。
        """
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            previous = bool(row["deferred"]) if "deferred" in row.keys() else False
            conn.execute(
                "UPDATE tasks SET deferred=?, human_hold=1, updated_at=?, "
                "last_seen_at=? WHERE task_id=?",
                (1 if deferred else 0, now, now, task_id),
            )
            if previous != bool(deferred):
                self._append_run(
                    conn, task_id=task_id, step_id=None, step_key=None,
                    event="deferred_changed", status_from=str(row["status"]),
                    status_to=str(row["status"]), actor_type="human",
                    actor_id=actor,
                    detail={"from": previous, "to": bool(deferred)},
                )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101 - 刚更新的行不可能消失
        return task

    def set_priority(
        self, task_id: str, *, priority: Any, actor: str = ""
    ) -> Dict[str, Any]:
        """人工改优先级（PATCH / 批量 set_priority 单条实现）。

        非法档位 400；不存在 404。不打 human_hold：改优先级
        是调度输入不是人工接管，打了会让 claim 拒绝认领、
        重要任务反而永远排不上。人工定的优先级不被 goal
        投影冲掉（投影没带 priority 时保留现值）。
        留 priority_changed 记录。
        """
        try:
            value = normalize_priority(priority, strict=True)
        except ValueError as exc:
            raise LedgerError(400, "invalid_priority", str(exc)) from exc
        now = time.time()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row is None:
                raise LedgerError(404, "task_not_found", f"任务不存在：{task_id}")
            previous = normalize_priority(row["priority"]) or DEFAULT_PRIORITY
            conn.execute(
                "UPDATE tasks SET priority=?, updated_at=?, "
                "last_seen_at=? WHERE task_id=?",
                (value, now, now, task_id),
            )
            if previous != value:
                self._append_run(
                    conn, task_id=task_id, step_id=None, step_key=None,
                    event="priority_changed",
                    status_from=str(row["status"]),
                    status_to=str(row["status"]), actor_type="human",
                    actor_id=actor,
                    detail={"from": previous, "to": value},
                )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101
        return task

    def delete_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """删一条台账任务（连同子步骤与执行记录）。

        返回被删任务的摘要（含 ``source``），不存在返回 None。注意：
        ``source='goal'`` 的任务来自目标同步，删掉后下次目标同步/
        迁移可能重新出现 —— 调用方（批量删除）必须把这一点如实告诉用户。
        """
        with self._tx() as conn:
            row = conn.execute(
                "SELECT task_id, goal_id, title, source FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            if row is None:
                return None
            summary = {
                "task_id": str(row["task_id"]),
                "goal_id": str(row["goal_id"]),
                "title": str(row["title"]),
                "source": str(row["source"]),
            }
            conn.execute("DELETE FROM task_runs WHERE task_id = ?", (task_id,))
            conn.execute("DELETE FROM task_steps WHERE task_id = ?", (task_id,))
            conn.execute("DELETE FROM tasks WHERE task_id = ?", (task_id,))
            return summary

    # ── 任务合一（2026-12-21 Hughes 批准组8）────────────────
    # 一套台账唯一权威：空间任务墙 / 团队小队 / 定时触发都是同一
    # 任务的不同视图，写入一律落本台账（source 标视图来源，旧
    # 编号原样作 task_id 保留可查），/v1/tasks 列表即全量视图。

    _VIEW_STATUS_MAP = {
        "todo": None, "queued": None, "created": None,  # 按有无负责人定
        "doing": LedgerStatus.RUNNING.value,
        "running": LedgerStatus.RUNNING.value,
        "done": LedgerStatus.COMPLETED.value,
        "completed": LedgerStatus.COMPLETED.value,
        "needs_decision": LedgerStatus.REVIEWING.value,
        "waiting_decision": LedgerStatus.REVIEWING.value,
        "partial": LedgerStatus.FAILED.value,
        "approved_waiting": LedgerStatus.PENDING.value,
        "success": LedgerStatus.COMPLETED.value,
        "skipped": LedgerStatus.CANCELLED.value,
        "reviewing": LedgerStatus.REVIEWING.value,
        "failed": LedgerStatus.FAILED.value,
        "cancelled": LedgerStatus.CANCELLED.value,
        "canceled": LedgerStatus.CANCELLED.value,
        "pending": LedgerStatus.PENDING.value,
        "pending_assignment": LedgerStatus.PENDING_ASSIGNMENT.value,
        # A 队员派活执行域（任务合一第二期①）：待批≈待审核，
        # 没模型卡住≈待执行（blocked 先例），被拒≈已取消。
        "awaiting_approval": LedgerStatus.REVIEWING.value,
        "needs_model": LedgerStatus.PENDING.value,
        "rejected": LedgerStatus.CANCELLED.value,
    }

    @classmethod
    def map_view_status(cls, raw: Any, *, has_assignee: bool) -> str:
        key = str(raw or "").strip().lower()
        if key in ALL_STATUSES:
            return key
        mapped = cls._VIEW_STATUS_MAP.get(key, "missing")
        if mapped == "missing" or mapped is None:
            return (LedgerStatus.PENDING.value if has_assignee
                    else LedgerStatus.PENDING_ASSIGNMENT.value)
        return str(mapped)

    def create_task(
        self, *, title: str, description: str = "",
        owner_account_id: str = "", space_id: Optional[str] = None,
        assignee_type: str = "none", assignee_id: str = "",
        assignee_name: str = "", status: str = "",
        source: str = "manual", task_id: str = "",
        priority: Any = None, created_at: Optional[float] = None,
    ) -> Dict[str, Any]:
        """统一创建入口（POST /v1/tasks 与各视图共用同一台账）。"""
        title = str(title or "").strip()
        if not title:
            raise LedgerError(400, "invalid_title", "任务标题不能为空")
        tid = str(task_id or "").strip() or f"task-{uuid.uuid4().hex[:16]}"
        return self.sync_view_task(
            task_id=tid, title=title, description=description,
            owner_account_id=owner_account_id, space_id=space_id,
            assignee_type=assignee_type, assignee_id=assignee_id,
            assignee_name=assignee_name, status=status, source=source,
            priority=priority, created_at=created_at)

    def sync_view_task(
        self, *, task_id: str, title: str, description: str = "",
        owner_account_id: str = "", space_id: Optional[str] = None,
        assignee_type: str = "none", assignee_id: str = "",
        assignee_name: str = "", status: str = "",
        source: str = "manual", priority: Any = None,
        created_at: Optional[float] = None,
        updated_at: Optional[float] = None,
        artifacts: Optional[List[Any]] = None,
    ) -> Dict[str, Any]:
        """视图任务幂等写入台账：旧编号作 task_id，存量迁入与
        日常同步同一条路；状态映射七态；归属字段服务端真值。

        墙 sync human_hold 守卫（2026-12-25）：source=space_wall
        且台账行 human_hold 时，状态/负责人/owner/space/source/
        completed_at 以台账为准不覆回——打开空间的全量补同步
        不得静默撤销人工接管（与 sync_goal 的 hold 口径同向，
        墙面无真实执行终态概念故不设终态例外）；标题/描述/
        产物仍同步。其他来源行为不变。"""
        tid = str(task_id or "").strip()
        title = str(title or "").strip()
        if not tid or not title:
            raise LedgerError(400, "invalid_task", "任务编号与标题不能为空")
        has_assignee = bool(str(assignee_id or assignee_name or "").strip())
        status_value = self.map_view_status(status, has_assignee=has_assignee)
        now = float(updated_at or time.time())
        created = float(created_at or now)
        prio = normalize_priority(priority) or DEFAULT_PRIORITY
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (tid,)).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO tasks(task_id, goal_id, title, description,"
                    " status, status_source, assignee_type, assignee_id,"
                    " assignee_name, owner_account_id, space_id,"
                    " artifacts_json, created_at, started_at, completed_at,"
                    " updated_at, priority, source, last_seen_at)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (tid, "", title, str(description or ""), status_value,
                     source, str(assignee_type or "none"),
                     str(assignee_id or ""), str(assignee_name or ""),
                     str(owner_account_id or ""),
                     (str(space_id) if space_id else None),
                     _json_dumps(artifacts or []), created,
                     now if status_value == LedgerStatus.RUNNING.value else None,
                     now if status_value in TERMINAL_STATUSES else None,
                     now, prio, source, now))
                self._append_run(
                    conn, task_id=tid, step_id=None, step_key=None,
                    event="created", status_from=None,
                    status_to=status_value, actor_type="system",
                    actor_id=str(owner_account_id or ""),
                    detail={"source": source, "legacy_id": tid})
            else:
                previous = str(row["status"])
                hold_wall = (
                    source == "space_wall"
                    and "human_hold" in row.keys()
                    and bool(row["human_hold"]))
                if hold_wall:
                    # 以台账为准：只让标题/描述/产物/时间戳走墙面，
                    # 状态与归属整组保留接管后的台账值。
                    status_value = previous
                    eff_source = str(row["source"] or source)
                    eff_status_source = str(
                        row["status_source"] or eff_source)
                    eff_assignee = (
                        str(row["assignee_type"] or "none"),
                        str(row["assignee_id"] or ""),
                        str(row["assignee_name"] or ""))
                    eff_owner = str(row["owner_account_id"] or "")
                    eff_space = row["space_id"]
                    eff_completed = row["completed_at"]
                else:
                    eff_source = source
                    eff_status_source = source
                    eff_assignee = (
                        str(assignee_type or row["assignee_type"] or "none"),
                        str(assignee_id or ""), str(assignee_name or ""))
                    eff_owner = str(
                        owner_account_id or row["owner_account_id"] or "")
                    eff_space = (
                        str(space_id) if space_id else row["space_id"])
                    eff_completed = (
                        now if status_value in TERMINAL_STATUSES else None)
                conn.execute(
                    "UPDATE tasks SET title=?, description=?, status=?,"
                    " status_source=?, assignee_type=?, assignee_id=?,"
                    " assignee_name=?, owner_account_id=?, space_id=?,"
                    " artifacts_json=?, completed_at=?, updated_at=?,"
                    " source=?, last_seen_at=? WHERE task_id=?",
                    (title, str(description or row["description"] or ""),
                     status_value, eff_status_source,
                     eff_assignee[0], eff_assignee[1], eff_assignee[2],
                     eff_owner, eff_space,
                     _json_dumps(artifacts) if artifacts is not None
                     else row["artifacts_json"],
                     eff_completed, now, eff_source, now, tid))
                if previous != status_value:
                    self._transition_runs(
                        conn, task_id=tid, step_id=None, step_key=None,
                        status_from=previous, status_to=status_value,
                        error=row["error"],
                        attempt=int(row["attempt_count"] or 0))
        task = self.get_task(tid)
        assert task is not None  # noqa: S101
        return task

    # ── 队员执行记录（任务合一⑤：A team_tasks 已删）──
    TEAM_EXECUTION_STEP_KEY = "team-execution"

    def sync_team_execution(
        self, record: Dict[str, Any], *, space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """队员派活执行记录等价迁台账：实体走 sync_view_task 同路，
        精确状态/进度/成果/来源/用量/审批 meta 全量落一条
        task_steps（step_key=team-execution，inputs.team_execution），
        每次变化追加一条 task_runs(team_execution) 事件。幂等：
        记录未变不重复写 run。A team_tasks 已删/存量迁移后 DROP。"""
        tid = str(record.get("task_id") or "").strip()
        if not tid:
            raise LedgerError(400, "invalid_task", "任务编号不能为空")
        meta = record.get("meta") or {}
        # 实体直写同事务（不经 sync_view_task 的优先级判定 sidecar：
        # 执行落账是派活主路，sidecar 不可用不能拖垮派活；优先级
        # 保留既有行、缺省 medium 常量，不造第二判定）。
        status_value = self.map_view_status(
            record.get("status"),
            has_assignee=bool(record.get("agent_id")))
        inputs = {"team_execution": dict(record)}
        inputs_json = _json_dumps(inputs)
        now = time.time()
        created = float(record.get("created_at") or now)
        with self._tx() as conn:
            existing = conn.execute(
                "SELECT * FROM tasks WHERE task_id=?", (tid,)).fetchone()
            if existing is not None and existing["source"] != "team":
                raise LedgerError(
                    409, "task_source_conflict",
                    "任务编号已被其他来源占用，不抢占")
            conn.execute(
                "INSERT INTO tasks(task_id, goal_id, title, description,"
                " status, status_source, assignee_type, assignee_id,"
                " assignee_name, owner_account_id, space_id,"
                " artifacts_json, error, created_at, started_at,"
                " completed_at, updated_at, priority, source, last_seen_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
                " ON CONFLICT(task_id) DO UPDATE SET"
                " title=excluded.title, status=excluded.status,"
                " status_source=excluded.status_source,"
                " assignee_type=excluded.assignee_type,"
                " assignee_id=excluded.assignee_id,"
                " assignee_name=excluded.assignee_name,"
                " space_id=COALESCE(excluded.space_id, tasks.space_id),"
                " artifacts_json=excluded.artifacts_json,"
                " error=excluded.error,"
                " started_at=COALESCE(excluded.started_at, tasks.started_at),"
                " completed_at=excluded.completed_at,"
                " updated_at=excluded.updated_at,"
                " last_seen_at=excluded.last_seen_at",
                (tid, "", str(record.get("title") or ""), "",
                 status_value, "team",
                 "bot" if record.get("agent_id") else "none",
                 str(record.get("agent_id") or ""),
                 str(record.get("role") or ""), "",
                 space_id or str(meta.get("space_id") or "") or None,
                 _json_dumps(list(record.get("artifacts") or [])),
                 str(record.get("error") or "") or None,
                 created, record.get("started_at"),
                 record.get("ended_at"), now, DEFAULT_PRIORITY,
                 "team", now))
            row = conn.execute(
                "SELECT * FROM task_steps WHERE task_id=? AND step_key=?",
                (tid, self.TEAM_EXECUTION_STEP_KEY)).fetchone()
            if row is not None and row["inputs_json"] == inputs_json:
                return dict(record)
            step_id = f"{tid}:{self.TEAM_EXECUTION_STEP_KEY}"
            conn.execute(
                "INSERT INTO task_steps(step_id, task_id, step_key, seq,"
                " name, description, status, status_source, assignee_type,"
                " assignee_id, assignee_name, inputs_json, artifacts_json,"
                " error, started_at, completed_at, last_seen_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
                " ON CONFLICT(task_id, step_key) DO UPDATE SET"
                " name=excluded.name, status=excluded.status,"
                " status_source=excluded.status_source,"
                " assignee_type=excluded.assignee_type,"
                " assignee_id=excluded.assignee_id,"
                " assignee_name=excluded.assignee_name,"
                " inputs_json=excluded.inputs_json,"
                " artifacts_json=excluded.artifacts_json,"
                " error=excluded.error, started_at=excluded.started_at,"
                " completed_at=excluded.completed_at,"
                " last_seen_at=excluded.last_seen_at",
                (step_id, tid, self.TEAM_EXECUTION_STEP_KEY, 0,
                 str(record.get("role") or ""), str(record.get("title") or ""),
                 status_value, "team",
                 "bot" if record.get("agent_id") else "none",
                 str(record.get("agent_id") or ""),
                 str(record.get("role") or ""), inputs_json,
                 _json_dumps(list(record.get("artifacts") or [])),
                 str(record.get("error") or "") or None,
                 record.get("started_at"), record.get("ended_at"), now))
            self._append_run(
                conn, task_id=tid, step_id=step_id,
                step_key=self.TEAM_EXECUTION_STEP_KEY,
                event="team_execution",
                status_from=(str(row["status"]) if row is not None else None),
                status_to=status_value, actor_type="system",
                actor_id=str(record.get("agent_id") or ""),
                error=str(record.get("error") or "") or None,
                detail={
                    "team_status": str(record.get("status") or ""),
                    "step_index": record.get("step_index"),
                    "step_total": record.get("step_total"),
                    "correlation_id": str(record.get("correlation_id") or ""),
                })
        return dict(record)

    def get_team_execution(self, task_id: str) -> Optional[Dict[str, Any]]:
        """读一条队员执行记录（台账 step inputs）；无则 None。"""
        with self._lock:
            row = self._connection().execute(
                "SELECT s.inputs_json FROM task_steps s"
                " JOIN tasks t ON t.task_id = s.task_id"
                " WHERE s.task_id=? AND s.step_key=? AND t.source='team'",
                (str(task_id), self.TEAM_EXECUTION_STEP_KEY)).fetchone()
        if row is None:
            return None
        record = (_json_loads(row["inputs_json"], {}) or {}).get(
            "team_execution")
        return dict(record) if isinstance(record, dict) else None

    def list_team_executions(self) -> List[Dict[str, Any]]:
        """全部队员执行记录（台账为准，创建时间升序）。"""
        with self._lock:
            rows = self._connection().execute(
                "SELECT s.inputs_json FROM task_steps s"
                " JOIN tasks t ON t.task_id = s.task_id"
                " WHERE s.step_key=? AND t.source='team'",
                (self.TEAM_EXECUTION_STEP_KEY,)).fetchall()
        records = []
        for row in rows:
            record = (_json_loads(row["inputs_json"], {}) or {}).get(
                "team_execution")
            if isinstance(record, dict) and record.get("task_id"):
                records.append(dict(record))
        records.sort(key=lambda r: (float(r.get("created_at") or 0),
                                    str(r.get("task_id") or "")))
        return records

    def delete_view_task(self, task_id: str, *, source: str) -> bool:
        """视图删任务同步删台账行（只删本视图来源的行）。"""
        with self._tx() as conn:
            cur = conn.execute(
                "DELETE FROM tasks WHERE task_id=? AND source=?",
                (str(task_id), str(source)))
            if cur.rowcount:
                conn.execute(
                    "DELETE FROM task_runs WHERE task_id=?", (str(task_id),))
                conn.execute(
                    "DELETE FROM task_steps WHERE task_id=?", (str(task_id),))
            return bool(cur.rowcount)

    # ── 一致性核对 / 概览 ───────────────────────────────────

    def consistency(self, goals_path: str) -> Dict[str, Any]:
        """迁移前后一致性：源里的目标 ↔ 台账里的任务。

        只比对"状态投影"与"目标是否存在"。人工接管（``human_hold``）造成
        的状态差异属于有意的本地覆盖，单独计数，不算丢失/不一致。
        """
        entries, _hash = self._source_entries(goals_path)
        with self._lock:
            rows = self._connection().execute(
                "SELECT task_id, status, human_hold, source FROM tasks"
            ).fetchall()
        by_id = {str(row["task_id"]): row for row in rows}
        missing: List[str] = []
        mismatched: List[Dict[str, Any]] = []
        manual_override = 0
        source_ids = set()
        for entry in entries:
            goal_id = str(entry.get("goal_id") or "").strip()
            if not goal_id:
                continue
            source_ids.add(goal_id)
            row = by_id.get(goal_id)
            if row is None:
                missing.append(goal_id)
                continue
            expected = map_goal_state(entry.get("state"))
            if row["human_hold"]:
                manual_override += 1
                continue
            if str(row["status"]) != expected.value:
                mismatched.append({
                    "goal_id": goal_id,
                    "source_state": str(entry.get("state") or ""),
                    "expected": expected.value,
                    "ledger": str(row["status"]),
                })
        extra = sorted(set(by_id) - source_ids)
        return {
            "source_goals": len(source_ids),
            "ledger_tasks": len(by_id),
            "missing_in_ledger": missing,
            "state_mismatched": mismatched,
            "manual_override": manual_override,
            "ledger_only": extra,
            "consistent": not missing and not mismatched,
        }

    # ── 多机离线队列（同步面） ────────────────────────────────
    # 台账即唯一队列真相：pending / pending_assignment 就是离线
    # 队列，SQLite 落盘断网关机不丢；跨机同步只把台账行经既有
    # pycrdt CRDT 实体面搬运，不另建队列表/第二真相。

    def offline_queue_counts(
            self, owner: str,
            visible_space_ids: Optional[Sequence[str]] = None,
    ) -> Dict[str, int]:
        """本 owner 离线队列计数（前端同步面真显示用）。

        visible_space_ids 给定时与 list_tasks 同口径：只数本人
        membership 的 Space 任务 + 无 Space 行，被移出成员的甲
        Space 计数不泄漏（backend-five22）；None 不限域。"""
        clause = ""
        params: List[Any] = [str(owner or "")]
        if visible_space_ids is not None:
            allowed = list(dict.fromkeys(
                str(i) for i in visible_space_ids if str(i)))
            if allowed:
                clause = (" AND (space_id IS NULL OR space_id = '' "
                          f"OR space_id IN ({','.join('?' for _ in allowed)}))")
                params.extend(allowed)
            else:
                clause = " AND (space_id IS NULL OR space_id = '')"
        with self._lock:
            rows = self._connection().execute(
                "SELECT status, COUNT(*) AS c FROM tasks "
                f"WHERE owner_account_id = ?{clause} GROUP BY status",
                params,
            ).fetchall()
        by_status = {str(row["status"]): int(row["c"]) for row in rows}
        queued = (
            by_status.get(LedgerStatus.PENDING.value, 0)
            + by_status.get(LedgerStatus.PENDING_ASSIGNMENT.value, 0)
        )
        return {
            "pending": by_status.get(LedgerStatus.PENDING.value, 0),
            "pending_assignment": by_status.get(
                LedgerStatus.PENDING_ASSIGNMENT.value, 0),
            "running": by_status.get(LedgerStatus.RUNNING.value, 0),
            "queued_total": queued,
        }

    def import_sync_task(
        self,
        payload: Dict[str, Any],
        *,
        owner: str,
        origin_node: str = "",
        local_node: str = "",
    ) -> Dict[str, Any]:
        """把对端同步来的任务行落进台账（幂等 upsert）。

        - owner 精确匹配才收（跨账号整条拒绝，fail-closed）；
        - 异机 ``running`` 落地转 ``pending``：原机可能已关机，
          本机续跑而不是永远卡在执行中；留 takeover 记录；
        - 本机自己同步回来的 running 不动（同节点回环）；
        - 终态/待执行原样保留，attempt/human_hold/deferred 不丢。
        """
        task_id = str(payload.get("task_id") or "").strip()
        if not task_id:
            raise ValueError("同步任务缺 task_id，已拒绝")
        payload_owner = str(payload.get("owner_account_id") or "")
        if payload_owner != str(owner or ""):
            raise ValueError("同步任务归属与本机账号不一致，已拒绝")
        status = str(payload.get("status") or "").strip().lower()
        if status not in ALL_STATUSES:
            status = LedgerStatus.PENDING.value
        resumed = (
            status == LedgerStatus.RUNNING.value
            and bool(origin_node)
            and str(origin_node) != str(local_node or "")
        )
        if resumed:
            status = LedgerStatus.PENDING.value
        assignee = payload.get("assignee") or {}
        now = time.time()
        updated_at = _epoch(payload.get("updated_at")) or now
        with self._tx() as conn:
            previous = conn.execute(
                "SELECT status, owner_account_id, priority FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            if previous is not None and str(
                previous["owner_account_id"] or ""
            ) != str(owner or ""):
                raise ValueError("本地同 id 任务归属不同，已拒绝覆盖")
            values = (
                str(payload.get("goal_id") or task_id),
                str(payload.get("title") or ""),
                str(payload.get("description") or ""),
                status,
                "sync_resume" if resumed else str(
                    payload.get("status_source") or "sync"),
                str(assignee.get("type") or "none"),
                str(assignee.get("id") or ""),
                str(assignee.get("name") or ""),
                str(owner or ""),
                payload.get("space_id") or None,
                payload.get("project_id") or None,
                _json_dumps(payload.get("artifacts") or []),
                payload.get("error"),
                payload.get("technical_detail"),
                _epoch(payload.get("created_at")),
                _epoch(payload.get("started_at")),
                _epoch(payload.get("completed_at"))
                if status in TERMINAL_STATUSES else None,
                updated_at,
                int(payload.get("attempt_count") or 0),
                1 if payload.get("archived") else 0,
                1 if payload.get("human_hold") else 0,
                1 if payload.get("deferred") else 0,
                normalize_priority(payload.get("priority"))
                or (normalize_priority(previous["priority"])
                    if previous is not None else None)
                or DEFAULT_PRIORITY,
                str(payload.get("source") or "sync"),
                now,
            )
            if previous is None:
                conn.execute(
                    "INSERT INTO tasks(task_id, goal_id, title, description, "
                    "status, status_source, assignee_type, assignee_id, "
                    "assignee_name, owner_account_id, space_id, project_id, "
                    "artifacts_json, error, technical_detail, created_at, "
                    "started_at, completed_at, updated_at, attempt_count, "
                    "archived, human_hold, deferred, priority, source, last_seen_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (task_id, *values),
                )
            else:
                conn.execute(
                    "UPDATE tasks SET goal_id=?, title=?, description=?, "
                    "status=?, status_source=?, assignee_type=?, "
                    "assignee_id=?, assignee_name=?, owner_account_id=?, "
                    "space_id=?, project_id=?, artifacts_json=?, error=?, "
                    "technical_detail=?, created_at=?, started_at=?, "
                    "completed_at=?, updated_at=?, attempt_count=?, "
                    "archived=?, human_hold=?, deferred=?, priority=?, source=?, "
                    "last_seen_at=? WHERE task_id=?",
                    (*values, task_id),
                )
            if resumed:
                self._append_run(
                    conn, task_id=task_id, step_id=None, step_key=None,
                    event="takeover",
                    status_from=LedgerStatus.RUNNING.value,
                    status_to=LedgerStatus.PENDING.value,
                    actor_type="system", actor_id="sync",
                    reason="异机执行中任务同步落地，转待执行续跑",
                    attempt=int(payload.get("attempt_count") or 0),
                    detail={"origin_node": str(origin_node)},
                )
        task = self.get_task(task_id)
        assert task is not None  # noqa: S101 - 刚写入的行不可能消失
        return task

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            conn = self._connection()
            status_rows = conn.execute(
                "SELECT status, COUNT(*) AS c FROM tasks GROUP BY status"
            ).fetchall()
            priority_rows = conn.execute(
                "SELECT priority, COUNT(*) AS c FROM tasks GROUP BY priority"
            ).fetchall()
            totals = conn.execute(
                "SELECT (SELECT COUNT(*) FROM tasks) AS tasks, "
                "(SELECT COUNT(*) FROM task_steps) AS steps, "
                "(SELECT COUNT(*) FROM task_runs) AS runs"
            ).fetchone()
            migrations = conn.execute(
                "SELECT migration_id, source_path, source_sha256, started_at, "
                "finished_at, status, entries_scanned, tasks_imported, "
                "steps_imported, runs_imported, skipped, error FROM migration_runs "
                "ORDER BY started_at DESC LIMIT 5"
            ).fetchall()
        return {
            "db_path": self._db_path,
            "schema_version": SCHEMA_VERSION,
            "counts": {
                "tasks": int(totals["tasks"]),
                "steps": int(totals["steps"]),
                "runs": int(totals["runs"]),
            },
            "by_status": {str(row["status"]): int(row["c"]) for row in status_rows},
            "by_priority": {str(row["priority"]): int(row["c"])
                            for row in priority_rows},
            "recent_migrations": [
                {
                    "migration_id": row["migration_id"],
                    "source_path": row["source_path"],
                    "source_sha256": row["source_sha256"],
                    "started_at": _iso(row["started_at"]),
                    "finished_at": _iso(row["finished_at"]),
                    "status": row["status"],
                    "entries_scanned": int(row["entries_scanned"]),
                    "tasks_imported": int(row["tasks_imported"]),
                    "steps_imported": int(row["steps_imported"]),
                    "runs_imported": int(row["runs_imported"]),
                    "skipped": int(row["skipped"]),
                    "error": row["error"],
                }
                for row in migrations
            ],
        }


_INSTANCES: Dict[str, TaskLedger] = {}
_INSTANCES_LOCK = threading.Lock()


def get_task_ledger(path: Optional[str] = None) -> TaskLedger:
    """按路径复用台账实例（默认路径由环境/数据根决定）。"""
    resolved = os.path.abspath(str(path or default_ledger_path()))
    with _INSTANCES_LOCK:
        ledger = _INSTANCES.get(resolved)
        if ledger is None:
            ledger = TaskLedger(resolved)
            _INSTANCES[resolved] = ledger
        return ledger


def reset_task_ledger_instances() -> None:
    """测试用：关闭并清空所有实例（不删库文件）。"""
    with _INSTANCES_LOCK:
        for ledger in _INSTANCES.values():
            ledger.close()
        _INSTANCES.clear()
