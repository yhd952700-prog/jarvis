"""单进程本地排程器：定时执行 / 失败重试（指数退避）/ 死信。

## 边界（唯一调度权威，B-09：taskiq 已删）

单机时间点 / 延迟 / 周期自续排 / 失败指数退避重试 / 死信全归本
模块；事件广播归 msg_bus，不用本模块做 pub/sub，也不用事件总线
排队跑任务。状态 `local_jobs`（pending/running/retry_wait/
completed/dead，永久可查）——单一账本。纯定时唤醒（tick 节奏）
归 APScheduler（src/tasks/timing_trigger.py 单出口，内存 jobstore
只登记一个 tick job、不存任务真相，2026-12-19 触发候选分片 B
删手写定时循环）；cron 表达式校验/匹配/到点仍归 croniter，
APScheduler 的 cron 型 trigger 不进产品，不双跑。

## 可靠性

* 所有状态落 SQLite（WAL + `BEGIN IMMEDIATE` 原子领取），不用内存字典。
* 进程重启：启动时 `recover_expired_leases(force=True)` 立刻把上一个进程留下的
  `running` 行放回 `retry_wait`，到期后继续执行 —— 不会因为重启丢任务；
  运行期间另按租约过期周期性回收。
* 宿主租约（治理 B-10）：`run()` 先在库内单行表
  `local_scheduler_host_lease` 抢租约（token fencing，tick 续期，
  退出释放）才允许 force 回收与领任务；另一宿主持有未过期租约、
  续期发现租约已失、或租约库操作失败，一律 fail-closed 不跑——
  文件锁（scheduler_host）按实例根互斥，DB 租约按库互斥，
  不同实例根指向同一库也防双跑。
* **默认不可重入**（TOOL-04）：handler 真正开始前写 `exec_started_at`；崩溃恢复
  时如果该标记已存在且任务没显式声明 `reentrant=True`，直接进死信而**不再重跑**，
  避免同一副作用执行两次。只有明确幂等的 handler 才允许恢复重试。
* 同一 `concurrency_key`（默认 `job_name`）不并发执行：领取时在事务内检查是否
  已有同 key 的 running 行。不同 `concurrency_key` 的同名任务互不阻塞（提醒按
  `reminder:<id>` 分组，一条提醒慢不会拖住其他提醒）。
* 进程内并发上限：`max_concurrency` 在领任务前按空槽计数（默认 4，env
  `JARVIS_LOCAL_SCHEDULER_CONCURRENCY`）。
* 每条任务硬超时：`asyncio.wait_for`（默认 300s，env
  `JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT`，也可按任务 `timeout_seconds` 覆盖），
  超时按失败走重试/死信，不会永远停在 running。
* 队列上限：活动行（pending/running/retry_wait）达到 `max_queue`（默认 5000，
  env `JARVIS_LOCAL_SCHEDULER_MAX_QUEUE`）时 `enqueue` 抛 `QueueFull`。
* 优先级（CAP-18）：每条 job 带 canonical 四档 `priority`
  （`src/common/task_priority.py` 唯一语义，与任务台账同档同 aging：
  每等 4 小时升一档封顶 critical）。claim 序 = 有效档降序 →
  同 Space 在跑数升序（公平）→ run_at → id；低档靠 aging 不饿死。
  背压让路：队列满时低/中/高档拒绝入队，critical 另有保留容量
  （`critical_reserve` = max(1, 10% max_queue)）仍可入队，保留容量
  用尽同样抛 `QueueFull`——不静默丢弃、不无限堆积。
* 租约（lease）心跳：**只在 handler 显式调用 `heartbeat()` 时续期**，不再每 tick
  全量刷新；本进程正在执行的 job 不会被自己的周期回收误判为崩溃。
* 幂等入队：同一 `job_key` 在 active 状态（pending/running/retry_wait）内唯一；
  重复 `enqueue` 返回已存在的 job id，不产生第二条（队列满时也保持幂等）。
* 事件循环隔离（Wave 4 P1(a)）：本模块的 SQLite 写操作**绝不在调用方的
  事件循环线程上执行**。网关把 `run()` 托管在 uvicorn 循环上，同步
  `COMMIT` 曾在积压库（3480 jobs / 494 pending，自调度作业每 1-2 秒
  churn）下楔住整个网关。`_tick` / `_execute` 内的全部库操作走
  `asyncio.to_thread`；async handler 的自调度用 `enqueue_async`；
  同步 `enqueue` 在循环线程上被调用时只记一条节流警告（调用方应改
  `enqueue_async`），不改变行为。

## 死信可见性

耗尽重试的 job 变成 `status='dead'`，保留 `last_error` / `attempts` /
`dead_lettered_at`，可 `list_dead_letters()` 查询；同时写审计事件
`local_scheduler.dead_letter`（审计控制台可直接看到）。审计写失败只记 ERROR
日志、**不会**丢死信行 —— 死信先落盘，再通知。死信可
`redrive_dead_letter()` 重投：建一条新 job（原死信行保留可查），
不复活原行、不删历史。

## Space 归属与 cancel 语义（正式包门 1）

* 每条 job 带 `space_id` 列：字符串 = 归属该 Space；`NULL` = 系统/全局
  job（旧行与系统例行作业）。`enqueue(space_id=...)` 由服务端调用方传入
  已校验的 Space；payload 自带 `space_id` 与参数不一致直接拒绝，不信任
  payload 自报归属。handler 收到的 payload 不变（不注入新键）。
* 查询/取消/重投的 `space_id` 参数三态：缺省（哨兵）= 内部无范围
  （系统代码/root 管理面）；`None` = 只看全局 job；字符串 = 只看该
  Space，跨 Space 的 job 与不存在同形（返回 None/空，不泄漏存在性）。
  网关层负责把已认证身份换成服务端校验过的 Space 范围，非 root
  不带 Space 上下文不得读队列。
* `cancel_job()` 幂等：活动 job → `cancelled`；已 `cancelled` 重复调用
  仍成功；`completed`/`dead` 终态绝不被 cancel（或迟到的完成/失败/
  死信写）覆盖。cancel 是**真停**（P1 Q2）：正在执行的 job 除落库
  `cancelled` 并清 lease token 外，还向运行中 handler 发取消信号
  （``asyncio.Task.cancel`` 跨线程投递 + 协作式检查点
  ``raise_if_cancel_requested()``）；handler 吞掉取消继续跑也写不回
  `completed`（终态写带 lease token fencing，见下）。边界如实：
  handler 里 ``asyncio.to_thread`` 的线程本身杀不掉——已在线程里跑的
  同步副作用可能跑完；但取消在 await 点抛出，await 之后的后续步骤
  不再执行，终态保持 `cancelled`。handler 若 shield 住取消又不查
  检查点，属不合作 handler，只能靠其自身返回后终态写被拒兜底。
* lease fencing（P1 Q1）：每次 claim 生成唯一 ``lease_token``
  （attempt 代次令牌）落库；终态/进度写（complete/fail/dead/release/
  heartbeat/mark_executing）一律带 ``lease_token IS ?`` 条件更新。
  租约过期被回收、被新 attempt 重新 claim 后，旧 attempt 的迟到写
  token 不匹配被拒，绝不覆盖新 attempt 的状态；cancel 清 token，
  被取消 handler 的完成写同理被拒。
* 同 `job_key` 幂等入队只在同归属内成立：活动行归属不同（跨 Space
  或全局↔Space）抛 `JobKeyConflictError`，不返回既有 id、不建第二条。
"""

from __future__ import annotations
from src.common.sqlite_connection import connect_sqlite
from src.common.policy_value import OFF_WORDS

import asyncio
import contextlib
import contextvars
import json
import logging
import math
import os
import socket
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Dict, List, Optional, Union

from src._time import utc_now
from src.common.sqlite_no_mmap import apply_no_mmap
from src.common import backoff_value as _bv
from src.common.transaction_value import rollback_quietly
from src.common.cancel_value import (
    MAX_CANCEL_REQUESTED as _MAX_CANCEL_REQUESTED,
    cancel_prefix_or_none as _cancel_prefix_or_none,
    job_id_or_none as _cancel_job_id_or_none,
    job_ids as _cancel_job_ids,
)
from src.common.dead_letter import (
    DeadLetterHook,
    DeadLetterHooksMixin,
    fire_dead_letter_hooks,
)
from src.common.duration_value import bounded_duration
from src.common.timeout_value import timeout_seconds_or_none
from src.common.lease_value import id_or_none as _lease_id_or_none
from src.common.lease_value import true_flag as _lease_true_flag
from src.common.env_parse import env_failfast_int
from src.common import semaphore_value as _sv
from src.common.query_text import like_escape
from src.common.input_guard import (
    normalize_optional_space_id as _validate_space_id,
)
from src.common.sqlite_store import SqliteCloseMixin
from src.common.scheduler_value import (
    JOB_STATUSES,
    count_or_zero as _sched_count,
    enabled_flag as _sched_enabled,
    job_fields_or_none as _job_fields,
    job_limit as _job_limit,
    job_status_or_none as _job_status,
    label_or_empty as _sched_label,
    name_list as _sched_names,
    claimed_job_rows as _claimed_rows,
    payload_text_or_empty as _sched_payload_text,
    stats_dict as _sched_stats,
    tick_counter as _tick_counter,
    tick_flag as _tick_flag,
    tick_slots as _tick_slots,
    judged_claimed_payload as _claimed_payload,
    judged_enqueue_payload as _enqueue_payload,
    judged_job_identity as _job_identity,
    judged_tick_seconds as _tick_seconds,
    canonical_job_status as _canonical_status,
    judged_error_text as _judged_error,
    judged_job_dict as _judged_job,
    judged_result_text as _judged_result,
    payload_space_ok as _payload_space_ok,
    reentrant_flag as _reentrant_flag,
    run_at_iso_or_none as _run_at_iso,
)
from src.common.task_priority import (
    AGING_PROMOTION_SECONDS,
    DEFAULT_PRIORITY,
    PRIORITIES,
    effective_priority,
    normalize_priority,
)

logger = logging.getLogger(__name__)

# 当前正在执行的 job id（handler 调 ``scheduler.heartbeat()`` 时用来续租）。
_CURRENT_JOB_ID: contextvars.ContextVar[Optional[int]] = contextvars.ContextVar(
    "jarvis_local_job_id", default=None
)

# 当前 attempt 的 lease token（fencing 代次令牌）：handler 内的
# heartbeat / 检查点据此证明「我还是当前 attempt」，旧 attempt 的
# 进度写带旧 token 会被条件更新拒绝。
_CURRENT_LEASE_TOKEN: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "jarvis_local_job_lease_token", default=None
)

#: 「未传 lease_token」哨兵：与显式传 None（旧行 claim 无 token）
#: 严格区分。生产路径（_execute）永远显式传 claim 时的 token；
#: 缺省只给旧的内部直调留兼容（仍有 status 条件兜底）。
_UNSET = object()


class JobCancelledError(asyncio.CancelledError):
    """协作式检查点抛出的取消：handler 查到 cancel 请求时主动停。

    继承 ``asyncio.CancelledError``，与 Task.cancel 的投递同形，
    ``_execute`` 据 cancel 登记区分「用户取消」与「停机取消」：
    前者绝不 _release 回 pending、绝不写终态（DB 已是 cancelled）。
    """


PENDING = "pending"
RUNNING = "running"
RETRY_WAIT = "retry_wait"
COMPLETED = "completed"
DEAD = "dead"
CANCELLED = "cancelled"
ACTIVE_STATUSES = (PENDING, RUNNING, RETRY_WAIT)
# JOB_STATUSES sole authority: scheduler_value (schedule-check-i).

DEFAULT_MAX_CONCURRENCY = 4
DEFAULT_MAX_QUEUE = 5000
DEFAULT_JOB_TIMEOUT_SECONDS = 300.0
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_BACKOFF_SECONDS = 2.0
DEFAULT_BACKOFF_MULTIPLIER = 2.0
DEFAULT_MAX_BACKOFF_SECONDS = 300.0
DEFAULT_LEASE_SECONDS = 60.0
#: 宿主租约时长：tick 续期（节流至约 1/3 时长一写），进程被杀后
#: 最多等这么久另一宿主可接管（文件锁先释放时通常更快）。
DEFAULT_HOST_LEASE_SECONDS = 30.0
DEFAULT_TICK_SECONDS = 0.5

Handler = Callable[..., Awaitable[Any]]
AuditSink = Callable[[str, str, Dict[str, Any]], None]

#: 负载 shedding 时仍须执行的作业名（提醒类：到点必须响，延期等于丢提醒）。
#: 与 ``src/tasks/reminders.py`` 的 ``REMINDER_FIRE_JOB`` /
#: ``REMINDER_DIGEST_JOB`` 同值；此处用字符串字面量，避免 tasks 层反向
#: 依赖 reminders 模块。其他例行作业（备份/清理/邮件轮询/例程触发/
#: Bot 巡检/日报/晨报/内容巡检/心跳）shedding 时延期执行——作业保留
#: 在队列里，下个 tick 重试，绝不删除、绝不进死信。
CRITICAL_SCHEDULER_JOBS = frozenset(
    {"jarvis.reminder.fire", "jarvis.reminder.digest"}
)


class SchedulerHostLeaseBusy(RuntimeError):
    """另一宿主持有未过期的 DB 宿主租约：本进程 fail-closed 不跑。"""


class SchedulerHostLeaseLost(RuntimeError):
    """运行中续期发现宿主租约已失（被接管/被清）：立即停领新任务。"""


class JobKeyConflictError(PermissionError):
    """同 job_key 已有活动 job 但归属不同：不泄漏既有 id、不重复建。"""


#: 查询/取消/重投的「内部无范围」哨兵：与 ``space_id=None``（只看
#: 全局 job）严格区分。缺省哨兵只给系统代码与 root 管理面用；
#: 面向成员的入口必须显式传服务端校验过的 Space 字符串。
UNSCOPED = object()


def _scope_clause(space_id: Any, column: str = "space_id") -> tuple[str, tuple]:
    """把三态 space_id 参数翻成 SQL 片段。哨兵=无过滤。"""
    if space_id is UNSCOPED:
        return "", ()
    validated = _validate_space_id(space_id)
    if validated is None:
        return f" AND {column} IS NULL", ()
    return f" AND {column} = ?", (validated,)


class QueueFull(RuntimeError):
    """活动队列已达上限。调用方必须显式降级，不能静默无限堆积。"""

    def __init__(self, active: int, limit: int) -> None:
        super().__init__(
            f"local scheduler queue is full ({active}/{limit}); "
            "increase JARVIS_LOCAL_SCHEDULER_MAX_QUEUE or drain the queue"
        )
        self.active = active
        self.limit = limit


_SCHEMA = """
CREATE TABLE IF NOT EXISTS local_jobs (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    job_key              TEXT NOT NULL,
    job_name             TEXT NOT NULL,
    payload              TEXT NOT NULL,
    status               TEXT NOT NULL,
    run_at               TEXT NOT NULL,
    attempts             INTEGER NOT NULL DEFAULT 0,
    max_attempts         INTEGER NOT NULL DEFAULT 3,
    backoff_seconds      REAL NOT NULL DEFAULT 2.0,
    backoff_multiplier   REAL NOT NULL DEFAULT 2.0,
    max_backoff_seconds  REAL NOT NULL DEFAULT 300.0,
    last_error           TEXT,
    result               TEXT,
    concurrency_key      TEXT NOT NULL DEFAULT '',
    timeout_seconds      REAL,
    reentrant            INTEGER NOT NULL DEFAULT 0,
    exec_started_at      TEXT,
    lease_owner          TEXT,
    lease_expires_at     TEXT,
    lease_token          TEXT,
    created_at           TEXT NOT NULL,
    updated_at           TEXT NOT NULL,
    completed_at         TEXT,
    dead_lettered_at     TEXT,
    space_id             TEXT,
    priority             TEXT NOT NULL DEFAULT 'medium'
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_local_jobs_active_key
    ON local_jobs(job_key) WHERE status IN ('pending', 'running', 'retry_wait');
CREATE INDEX IF NOT EXISTS idx_local_jobs_due
    ON local_jobs(status, run_at);
CREATE INDEX IF NOT EXISTS idx_local_jobs_name
    ON local_jobs(job_name, status);
CREATE TABLE IF NOT EXISTS local_scheduler_host_lease (
    id           INTEGER PRIMARY KEY CHECK (id = 1),
    owner        TEXT NOT NULL,
    token        TEXT NOT NULL,
    heartbeat_at TEXT NOT NULL,
    expires_at   TEXT NOT NULL
);
"""

#: 建表之后才能建（引用新增列）。**不能**并进 ``_SCHEMA``：旧库上
#: ``executescript`` 会在补列之前撞上 ``no such column``，导致升级用户
#: 的排程器整个起不来。
_SCHEMA_NEW_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_local_jobs_concurrency
    ON local_jobs(concurrency_key, status);
CREATE INDEX IF NOT EXISTS idx_local_jobs_space
    ON local_jobs(space_id, status);
CREATE INDEX IF NOT EXISTS idx_local_jobs_priority
    ON local_jobs(status, priority, run_at);
"""

#: 旧库缺失、需要 ``ALTER TABLE`` 补上的列（新库建表时已包含）。
_NEW_COLUMNS: Dict[str, str] = {
    "concurrency_key": "TEXT NOT NULL DEFAULT ''",
    "timeout_seconds": "REAL",
    "reentrant": "INTEGER NOT NULL DEFAULT 0",
    "exec_started_at": "TEXT",
    "space_id": "TEXT",
    # P1 Q1 fencing 代次令牌：旧库补列后旧行 token 为 NULL，
    # 下一次 claim 即写入新 token；迟到旧 attempt 写带旧 token 被拒。
    "lease_token": "TEXT",
    # CAP-18 优先级：旧行默认 medium（与台账 v3 同口径），
    # 不伪造高优先级；新入队由调用方显式声明。
    "priority": "TEXT NOT NULL DEFAULT 'medium'",
}


def default_scheduler_db() -> str:
    """调度库落点：与 tasks.db / reminders.db / outbox 共用同一套解析。

    优先级 ``JARVIS_LOCAL_SCHEDULER_DB`` → ``JARVIS_DATA_DIR`` →
    ``JARVIS_WORKSPACE_ROOT`` → ``~/.jarvis/queue``；旧位置有数据时由
    ``resolve_queue_file`` 用 SQLite backup API 迁移到数据根并校验行数，
    迁移失败继续用旧库，绝不以空库启动。
    """
    from src.tasks._queue_paths import resolve_queue_file

    return resolve_queue_file(
        "local_scheduler.db", env_var="JARVIS_LOCAL_SCHEDULER_DB"
    )


def default_max_concurrency() -> int:
    return env_failfast_int(
        "JARVIS_LOCAL_SCHEDULER_CONCURRENCY", DEFAULT_MAX_CONCURRENCY, 1,
        maximum=_sv.MAX_CONCURRENCY)


def default_max_queue() -> int:
    """``JARVIS_LOCAL_SCHEDULER_MAX_QUEUE`` (default 5000, min 1)."""
    return env_failfast_int(
        "JARVIS_LOCAL_SCHEDULER_MAX_QUEUE", DEFAULT_MAX_QUEUE, 1,
        maximum=_sv.MAX_QUEUE)


def default_job_timeout_seconds() -> float:
    """``JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT`` (seconds, default 300, min 0.1).

    Fail-fast contract kept, judgement delegated (timeout-check-c):
    inf/nan/shadow digits previously passed float() and read an
    unbounded or never-firing handler timeout.
    """
    raw = os.environ.get("JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT")
    if not raw:
        return DEFAULT_JOB_TIMEOUT_SECONDS
    value = timeout_seconds_or_none(raw)
    if value is None:
        raise ValueError(
            "JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT must be a finite "
            "positive number of seconds")
    return value


def _judged_job_timeout(job: Any, default: Any) -> float:
    """Stored/job timeout judged at use (timeout-check-c).

    A tampered row (text in the REAL column, inf) crashed
    claiming for every job or hung the handler forever;
    garbage reads the judged instance default, else 300s.
    """
    raw = job.get("timeout_seconds") if type(job) is dict else None
    judged = timeout_seconds_or_none(raw)
    if judged is not None:
        return judged
    fallback = timeout_seconds_or_none(default)
    return fallback if fallback is not None \
        else DEFAULT_JOB_TIMEOUT_SECONDS


_TRUTHY = {"1", "true", "yes", "on", "enabled"}
_FALSY = OFF_WORDS


def local_scheduler_enabled() -> bool:
    """``JARVIS_LOCAL_SCHEDULER`` (default on). Unknown values fail loudly."""
    # flag-check-c: shadow spellings crashed instead of
    # reading as themselves; error no longer echoes raw env.
    from src.common.bool_value import judged_bool_word
    raw = judged_bool_word(os.environ.get("JARVIS_LOCAL_SCHEDULER") or "1")
    if raw in _TRUTHY:
        return True
    if raw in _FALSY:
        return False
    raise ValueError(
        f"JARVIS_LOCAL_SCHEDULER must be one of {sorted(_TRUTHY | set(_FALSY))}"
    )


def _as_iso(value: Union[None, str, datetime]) -> Optional[str]:
    # scheduler-check-e: judged run_at (sane years, canonical
    # naive-UTC); garbage/far years refuse, raw input (secret
    # shaped included) never echoes into the error.
    if value is None:
        return None
    judged = _run_at_iso(value)
    if judged is None:
        raise ValueError(
            "run_at must be an ISO datetime or datetime"
            " in a sane year range")
    return judged


def _epoch_of_dt(value: datetime) -> float:
    aware = value if value.tzinfo is not None else value.replace(
        tzinfo=timezone.utc)
    return aware.timestamp()


def _epoch_of_iso(value: Any) -> Optional[float]:
    try:
        return _epoch_of_dt(datetime.fromisoformat(str(value)))
    except (TypeError, ValueError):
        return None


def _default_audit(action: str, outcome: str, details: Dict[str, Any]) -> None:
    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        log_event(
            AuditEventType.STATE_CHANGE,
            "jarvis-scheduler",
            AuditScope.L1,
            outcome,
            details={"action": action, **details},
        )
    except Exception as exc:  # noqa: BLE001 - 死信已落盘，通知失败只记录，不回滚状态
        from src.common.atomic_write import is_storage_failure

        if is_storage_failure(exc):
            # 磁盘满/只读：中文可行动提示，不刷英文堆栈（后台心跳会周期性重试）。
            logger.error(
                "本地调度器审计写入失败（action=%s）：磁盘已满或数据目录只读/被占用；"
                "调度状态已保存在死信表，本次审计链缺一条。请清理磁盘空间或解除只读后重试。",
                action,
            )
        else:
            logger.exception("local scheduler audit write failed (action=%s)", action)


#: 同步 ``enqueue`` 在事件循环线程上被调用时的节流警告（Wave 4 P1(a)）：
#: 同一进程 60 秒内只记一条，避免巡检/邮件轮询每 1-2 秒刷屏。
_SYNC_ENQUEUE_WARN_INTERVAL_SECONDS = 60.0
_SYNC_ENQUEUE_WARN_LAST = 0.0
_SYNC_ENQUEUE_WARN_LOCK = threading.Lock()


def _warn_sync_enqueue_on_loop() -> None:
    """同步 ``enqueue`` 正跑在事件循环线程上时记一条节流警告。

    只做观测、不改变行为：同步写仍会执行（调用方在循环线程上时它本就
    会堵循环），警告是给调用方迁移到 ``enqueue_async`` 的信号。线程池
    线程与无循环的线程上调用时 ``get_running_loop`` 抛 RuntimeError，
    直接返回、不警告。
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return
    global _SYNC_ENQUEUE_WARN_LAST
    now = time.monotonic()
    with _SYNC_ENQUEUE_WARN_LOCK:
        if now - _SYNC_ENQUEUE_WARN_LAST < _SYNC_ENQUEUE_WARN_INTERVAL_SECONDS:
            return
        _SYNC_ENQUEUE_WARN_LAST = now
    logger.warning(
        "local scheduler enqueue() called on the event loop thread; "
        "SQLite COMMIT blocks the loop under backlog. "
        "Use await enqueue_async(...) instead."
    )


class LocalScheduler(SqliteCloseMixin, DeadLetterHooksMixin):
    """SQLite-backed, single-machine scheduler with retry and dead letters."""

    def __init__(
        self,
        db_path: Optional[str] = None,
        *,
        max_concurrency: Optional[int] = None,
        max_queue: Optional[int] = None,
        job_timeout_seconds: Optional[float] = None,
        lease_seconds: float = DEFAULT_LEASE_SECONDS,
        host_lease_seconds: float = DEFAULT_HOST_LEASE_SECONDS,
        tick_seconds: float = DEFAULT_TICK_SECONDS,
        owner: Optional[str] = None,
        now_fn: Callable[[], datetime] = utc_now,
        audit_sink: Optional[AuditSink] = None,
        load_shed_fn: Optional[Callable[[], bool]] = None,
    ) -> None:
        if db_path is not None and (
                type(db_path) is not str or not db_path
                or "\x00" in db_path):
            raise ValueError("db_path must be a non-empty string")
        if not callable(now_fn) or (
                audit_sink is not None and not callable(audit_sink)) \
                or (load_shed_fn is not None
                    and not callable(load_shed_fn)):
            raise ValueError(
                "now_fn/audit_sink/load_shed_fn must be callable")
        self.db_path = db_path or default_scheduler_db()
        # 计数上限判定（semaphore-check-b）：NaN 比较恒假会让
        # slots 永不节流、inf/巨值无界领任务、字符串裸崩。
        self.max_concurrency = _sv.cap_or_raise(
            default_max_concurrency() if max_concurrency is None
            else max_concurrency,
            "max_concurrency", maximum=_sv.MAX_CONCURRENCY)
        self.max_queue = _sv.cap_or_raise(
            default_max_queue() if max_queue is None else max_queue,
            "max_queue", maximum=_sv.MAX_QUEUE)
        self._built_max_concurrency = self.max_concurrency
        self._built_max_queue = self.max_queue
        self.job_timeout_seconds = (
            default_job_timeout_seconds()
            if job_timeout_seconds is None
            else job_timeout_seconds
        )
        if bounded_duration(
                self.job_timeout_seconds, low=0.001) is None:
            raise ValueError(
                "job_timeout_seconds must be finite and > 0")
        if bounded_duration(lease_seconds, low=0.001) is None:
            raise ValueError("lease_seconds must be finite and > 0")
        self.lease_seconds = float(lease_seconds)
        if bounded_duration(host_lease_seconds, low=0.001) is None:
            raise ValueError(
                "host_lease_seconds must be finite and > 0")
        self.host_lease_seconds = float(host_lease_seconds)
        #: 本实例当前持有的宿主租约 token（None = 未持有）。
        self._host_lease_token: Optional[str] = None
        self._host_lease_renewed_at: Optional[datetime] = None
        # 定时唤醒间隔 fail-closed：非法值旧手写循环会忙转/永不唤醒，
        # APScheduler IntervalTrigger 亦拒绝——构造期即抛，不带病启动。
        # scheduler-check-e: exact judged tick (str/bool/evil
        # crashed or forged, 1e308 slept forever).
        judged_tick = _tick_seconds(tick_seconds)
        if judged_tick is None:
            raise ValueError(
                "tick_seconds must be finite, > 0 and <= 3600")
        self.tick_seconds = judged_tick
        #: APScheduler 定时触发器（run() 期间在位；单一账本不变）。
        self._trigger = None
        #: 触发器已启动、tick 真正开始的就绪信号（见 ``ready``）。
        self._ready = False
        #: tick 抛错（宿主租约丢失等）经触发器回调登记，run() 上抛。
        self._tick_error = None
        if owner is None or owner == "":
            self.owner = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
        else:
            judged_owner = _lease_id_or_none(owner)
            if judged_owner is None:
                raise ValueError("owner must be a bounded single-line identity")
            self.owner = judged_owner
        self._now = now_fn
        self._audit_sink = audit_sink or _default_audit
        #: shedding 信号函数（FULLMARKS Phase 2）：返回 True 表示当前高负载，
        #: 本 tick 只认领关键作业。None = 不 shed（旧行为；独立 worker 进程）。
        #: 由托管者注入（网关 ``HostedLocalScheduler`` 接 shedder 单例），
        #: tasks 层本身不依赖 gateway。
        self._load_shed_fn = load_shed_fn
        #: shedding 期间被延期的非关键作业累计数（stats() 可见）。
        self._shed_deferred = 0
        #: 上个 tick 是否处于 shedding（只记进/出 transition 日志）。
        self._shedding = False
        self._handlers: Dict[str, Handler] = {}
        self._reentrant: Dict[str, bool] = {}
        self._dead_letter_hooks: List[DeadLetterHook] = []
        self._active: set[asyncio.Task] = set()
        #: 在途库写（_db_write 跟踪）：取消等待不取消写本身；run() 停机
        #: 时排空它们再返回，close() 不会撞上半截写（Wave 4 P1(a)）。
        self._inflight_writes: set[asyncio.Task] = set()
        #: 超时后等遗弃工作线程真结束再写失败的 watcher（v52）。
        self._timeout_watchers: set[asyncio.Task] = set()
        self._active_ids: set[int] = set()
        #: 运行中 handler 登记（P1 Q2 cancel 真停）：job_id -> (loop, task)。
        #: cancel 可能来自别的线程（网关同步端点在线程池），信号必须
        #: call_soon_threadsafe 投递回 handler 所在的事件循环。
        self._running_tasks: Dict[int, tuple] = {}
        #: 已请求取消且 handler 尚未退出的 job id：区分用户取消与
        #: 停机取消（前者不 _release、不写终态），也是协作式检查点
        #: ``is_cancel_requested`` 的数据源。只登记 running 行的取消，
        #: pending 取消不登记（不会被 claim，无泄漏）。
        self._cancel_requested: set[int] = set()
        #: 保护上面两个登记表的跨线程锁（与 DB 的 _lock 分开，
        #: 避免持 DB 锁时再投递取消信号的锁序纠缠）。
        self._cancel_lock = threading.Lock()
        self._stop = asyncio.Event()
        self._running = False
        self._ticks = 0

        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)) or ".", exist_ok=True)
        self._conn = connect_sqlite(str(self.db_path), timeout=15.0, check_same_thread=False, isolation_level=None)
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.execute("PRAGMA busy_timeout=15000")
        # 顺序必须是「建表 → 补列 → 建引用新列的索引」：旧库上先把
        # idx_local_jobs_concurrency 建在还不存在的列上，会让补列永远跑不到。
        try:
            self._conn.executescript(_SCHEMA)
            self._ensure_columns()
            self._conn.executescript(_SCHEMA_NEW_INDEXES)
        except sqlite3.Error as exc:
            raise RuntimeError(
                f"本地排程器未启动：无法初始化/升级调度库 {self.db_path}（{exc}）。"
                "提醒与定时任务不会触发；请先停止进程并备份该库，"
                "检查数据目录是否只读或磁盘已满后重试。"
            ) from exc
        self._lock = threading.Lock()

    def _ensure_columns(self) -> None:
        """老库升级：``CREATE TABLE IF NOT EXISTS`` 不会补列，这里显式 ALTER。

        补列失败必须**明确报错并说明排程器未启动**，不能只记一行日志后
        带病继续（提醒会静默不触发）。ALTER 不报错也要复核列真的出现了。
        """
        existing = {row[1] for row in self._conn.execute("PRAGMA table_info(local_jobs)")}
        missing = [name for name in _NEW_COLUMNS if name not in existing]
        if not missing:
            return
        failures: List[str] = []
        for name in missing:
            try:
                self._conn.execute(
                    f"ALTER TABLE local_jobs ADD COLUMN {name} {_NEW_COLUMNS[name]}"
                )
            except sqlite3.Error as exc:
                failures.append(f"{name}（{exc}）")
        current = {
            row[1] for row in self._conn.execute("PRAGMA table_info(local_jobs)")
        }
        still_missing = [name for name in missing if name not in current]
        if failures or still_missing:
            detail = "、".join(failures) if failures else "、".join(still_missing)
            raise RuntimeError(
                f"本地排程器未启动：旧数据库 {self.db_path} 无法补齐 local_jobs 列 "
                f"（{detail}）。提醒与定时任务不会触发；请停止进程并备份该库，"
                "解除只读/清理磁盘空间后重试，或手动执行 ALTER TABLE 补列。"
            )

    # -- host lease (B-10) -------------------------------------------------
    # 单行表 + token fencing：抢租约与 force 回收/领任务的先后是
    # 硬约束——没拿到租约绝不回收别人的 running 行。全部方法同步
    # 跑在工作线程（run/_tick 经 _db_write 调用），与其它库写同锁。

    def _acquire_host_lease(self) -> str:
        """抢 DB 宿主租约；被占/库错一律抛错（fail-closed）。"""
        now = self._now_dt()
        expires = now + timedelta(seconds=self.host_lease_seconds)
        token = uuid.uuid4().hex
        with self._lock:
            try:
                self._conn.execute("BEGIN IMMEDIATE")
                row = self._conn.execute(
                    "SELECT owner, token, expires_at"
                    " FROM local_scheduler_host_lease WHERE id = 1"
                ).fetchone()
                if row is not None and row[1] != self._host_lease_token:
                    # Expiry-check-e: judged stamp (exact str,
                    # <=10y ahead); corrupt/far rows read expired.
                    from src.common.expiry_value import (
                        iso_expiry_or_none)
                    _held = iso_expiry_or_none(
                        row[2], 10 * 365 * 86400.0, now=now, require_tz=False)
                    held_until = _held.replace(tzinfo=None) \
                        if _held is not None else None
                    if held_until is not None and held_until > now:
                        rollback_quietly(self._conn)
                        raise SchedulerHostLeaseBusy(
                            "本地排程器已有宿主在运行"
                            f"（owner={_lease_id_or_none(row[0]) or 'unknown'}，租约至 {_lease_id_or_none(row[2]) or 'unknown'}）；"
                            "本进程不重复运行，提醒由该宿主触发")
                self._conn.execute(
                    "INSERT INTO local_scheduler_host_lease"
                    " (id, owner, token, heartbeat_at, expires_at)"
                    " VALUES (1, ?, ?, ?, ?)"
                    " ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,"
                    " token=excluded.token,"
                    " heartbeat_at=excluded.heartbeat_at,"
                    " expires_at=excluded.expires_at",
                    (self.owner, token, now.isoformat(),
                     expires.isoformat()))
                self._conn.execute("COMMIT")
            except SchedulerHostLeaseBusy:
                raise
            except sqlite3.Error as exc:
                with contextlib.suppress(sqlite3.Error):
                    rollback_quietly(self._conn)
                raise RuntimeError(
                    "本地排程器未启动：无法获取宿主租约"
                    f"（{exc}），为防双跑 fail-closed 不运行") from exc
        self._host_lease_token = token
        self._host_lease_renewed_at = now
        return token

    def _renew_host_lease_if_due(self) -> None:
        """tick 续期（节流）；租约已失/库错抛错停领新任务。"""
        token = self._host_lease_token
        if token is None:
            raise SchedulerHostLeaseLost(
                "本地排程器未持有宿主租约，停领新任务（fail-closed）")
        now = self._now_dt()
        renewed = self._host_lease_renewed_at
        if renewed is not None and (now - renewed).total_seconds() \
                < self.host_lease_seconds / 3.0:
            return
        expires = now + timedelta(seconds=self.host_lease_seconds)
        with self._lock:
            try:
                # ci35 fencing: expiry opens a one-lease takeover
                # window -- renewing inside it would defeat a
                # successor (ci34), so the incumbent stops. After
                # the window, if the token is still ours nobody
                # took over (sleep-wake / clock jump, reminder
                # stability): renewal is the token-conditioned
                # UPDATE below, and a takeover/deletion in the
                # meantime makes rowcount 0 stop claiming.
                row = self._conn.execute(
                    "SELECT expires_at FROM local_scheduler_host_lease"
                    " WHERE id = 1 AND token = ?", (token,)).fetchone()
                if row is not None:
                    from src.common.expiry_value import (
                        iso_expiry_or_none)
                    held = iso_expiry_or_none(
                        row[0], 10 * 365 * 86400.0, now=now,
                        require_tz=False)
                    held_naive = held.replace(tzinfo=None) \
                        if held is not None else None
                    from datetime import timezone as _tz
                    now_naive = now.astimezone(_tz.utc).replace(
                        tzinfo=None) if now.tzinfo is not None else now
                    if held_naive is None or held_naive <= now_naive \
                            < held_naive + timedelta(
                                seconds=self.host_lease_seconds):
                        raise SchedulerHostLeaseLost(
                            "宿主租约已过期，停领新任务（fail-closed）")
                cur = self._conn.execute(
                    "UPDATE local_scheduler_host_lease"
                    " SET heartbeat_at = ?, expires_at = ?"
                    " WHERE id = 1 AND token = ?",
                    (now.isoformat(), expires.isoformat(), token))
            except sqlite3.Error as exc:
                raise SchedulerHostLeaseLost(
                    f"宿主租约续期失败（{exc}），停领新任务"
                    "（fail-closed）") from exc
            if cur.rowcount != 1:
                raise SchedulerHostLeaseLost(
                    "宿主租约已被其它宿主接管，停领新任务"
                    "（fail-closed）")
        self._host_lease_renewed_at = now

    def _release_host_lease(self) -> None:
        """释放本实例租约（token 条件删；失败只记日志，靠过期兜底）。"""
        token = self._host_lease_token
        self._host_lease_token = None
        self._host_lease_renewed_at = None
        if token is None:
            return
        with self._lock:
            try:
                self._conn.execute(
                    "DELETE FROM local_scheduler_host_lease"
                    " WHERE id = 1 AND token = ?", (token,))
            except sqlite3.Error:
                logger.exception(
                    "local scheduler host lease release failed; "
                    "lease will expire on its own")

    def host_lease_status(self) -> Optional[Dict[str, Any]]:
        """当前宿主租约行（无租约返回 None）；只读观测面。"""
        with self._lock:
            row = self._conn.execute(
                "SELECT owner, token, heartbeat_at, expires_at"
                " FROM local_scheduler_host_lease WHERE id = 1"
            ).fetchone()
        if row is None:
            return None
        held = False
        if self._host_lease_token is not None and row[1] == self._host_lease_token:
            from src.common.expiry_value import iso_expiry_or_none
            _held = iso_expiry_or_none(
                row[3], 10 * 365 * 86400.0, now=self._now_dt(),
                require_tz=False)
            held = _held is not None \
                and _held.replace(tzinfo=None) > self._now_dt()
        return {"owner": _lease_id_or_none(row[0]),
                "heartbeat_at": _lease_id_or_none(row[2]),
                "expires_at": _lease_id_or_none(row[3]),
                "held_by_self": held}

    # -- registration -----------------------------------------------------

    def register(
        self, name: str, handler: Handler, *, reentrant: bool = False
    ) -> None:
        """注册 handler。

        ``reentrant=False``（默认）表示**同一个副作用不允许执行两次**：进程
        在 handler 开始后崩溃/重启，该任务会直接进死信，不会被恢复重跑。
        只有明确幂等的 handler 才标 ``reentrant=True`` 允许崩溃后重试。
        """
        # scheduler-check-e: canonical identity (shadow spelling
        # is the same handler, invisible/secret names refuse)
        # and exact bool reentrant ("false" read True and a
        # crash would rerun a non-idempotent handler).
        judged_name = _job_identity(name, 200)
        judged_reentrant = _reentrant_flag(reentrant)
        if judged_name is None or not callable(handler) \
                or judged_reentrant is None:
            raise ValueError(
                "register() needs a judged name, an async callable"
                " and an exact bool reentrant")
        self._handlers[judged_name] = handler
        self._reentrant[judged_name] = judged_reentrant

    def registered_jobs(self) -> List[str]:
        return sorted(_sched_names(list(self._handlers)))

    def set_load_shed_fn(self, fn: Optional[Callable[[], bool]]) -> None:
        """注入/清除 shedding 信号函数（托管者调用；None = 不 shed）。"""
        if fn is not None and not callable(fn):
            raise ValueError("set_load_shed_fn() needs a callable or None")
        self._load_shed_fn = fn

    # -- cancellation signal (P1 Q2) ---------------------------------------

    def _signal_cancel(self, job_ids: List[int]) -> int:
        """向运行中 handler 投递取消信号，返回成功投递的条数。

        调用方必须先把 DB 行落成 ``cancelled`` 并清 lease token
        （fencing 兜底），再调本方法真停 handler：登记 cancel 请求
        （检查点可见 + ``_execute`` 区分用户取消），并对已登记的
        运行中 task 跨线程 ``task.cancel()``。task 尚未登记
        （claim 与 _execute 启动之间）时只登记请求，``_execute``
        启动即查、handler 根本不会跑。to_thread 线程杀不掉是
        已知边界：取消在 await 点抛出，后续步骤不再执行。
        """
        delivered = 0
        for job_id in _cancel_job_ids(job_ids):
            with self._cancel_lock:
                if job_id in self._cancel_requested or len(
                        self._cancel_requested) < _MAX_CANCEL_REQUESTED:
                    self._cancel_requested.add(job_id)
                entry = self._running_tasks.get(job_id)
            if entry is None:
                continue
            loop, task = entry
            if task.done():
                continue
            try:
                loop.call_soon_threadsafe(task.cancel)
            except Exception:  # noqa: BLE001 - 信号投递失败不能回滚已落库的取消
                # 循环已关闭（停机竞态）：DB 已 cancelled + token 已清，
                # handler 即使跑完也写不回终态。
                logger.warning(
                    "local job %s cancel signal delivery failed", job_id,
                    exc_info=True,
                )
                continue
            delivered += 1
        return delivered

    def is_cancel_requested(self, job_id: Optional[int] = None) -> bool:
        """协作式检查点（查询式）：当前 job 是否已被请求取消。

        长 handler 在副作用步骤之间调用：True 即应主动停下，
        不要再执行后续副作用。缺省查当前正在执行的 job。
        """
        target = job_id if job_id is not None else _CURRENT_JOB_ID.get()
        judged = _cancel_job_id_or_none(target)
        if judged is None:
            return False
        with self._cancel_lock:
            return judged in self._cancel_requested

    def raise_if_cancel_requested(self, job_id: Optional[int] = None) -> None:
        """协作式检查点（抛错式）：已请求取消则抛 JobCancelledError。

        典型用法：``await asyncio.to_thread(...)`` 之后、下一个
        副作用步骤之前调用——to_thread 线程本身杀不掉，但检查点
        保证它返回后不再继续后续步骤。handler 吞掉 Task.cancel
        后循环里也应调用本方法，否则只能等其自行返回（终态写
        仍会被 fencing 拒绝，状态保持 cancelled）。
        """
        if self.is_cancel_requested(job_id):
            target = job_id if job_id is not None else _CURRENT_JOB_ID.get()
            raise JobCancelledError(f"local job {target} cancelled")

    # -- producer ---------------------------------------------------------

    def _concurrency_cap(self) -> int:
        """篡改后的并发上限读面：垃圾读建时上限，永不放宽。"""
        return _sv.cap_read(
            self.max_concurrency,
            built_cap=getattr(self, "_built_max_concurrency", None),
            maximum=_sv.MAX_CONCURRENCY)

    def _queue_cap(self) -> int:
        """篡改后的队列上限读面：垃圾读建时上限，永不放宽。"""
        return _sv.cap_read(
            self.max_queue,
            built_cap=getattr(self, "_built_max_queue", None),
            maximum=_sv.MAX_QUEUE)

    @property
    def critical_reserve(self) -> int:
        """队列满时只留给 critical 的保留容量（背压让路，CAP-18）。"""
        return max(1, (self._queue_cap() + 9) // 10)

    def _check_admission(self, priority: str) -> None:
        """事务内背压判定：满队列时非 critical 拒绝，critical 用保留容量。

        调用方须已在 BEGIN IMMEDIATE 内（计数与插入同事务防竞态超限）。
        """
        active = int(
            self._conn.execute(
                "SELECT COUNT(*) FROM local_jobs"
                " WHERE status IN ('pending','running','retry_wait')"
            ).fetchone()[0]
        )
        limit = self._queue_cap()
        if priority == "critical":
            limit += self.critical_reserve
        if active >= limit:
            raise QueueFull(active, limit)

    @staticmethod
    def _canonical_priority(priority: Any) -> str:
        if priority is None:
            return DEFAULT_PRIORITY
        return normalize_priority(priority, strict=True)

    def enqueue(
        self,
        job_name: str,
        *,
        run_at: Union[None, str, datetime] = None,
        delay_seconds: float = 0.0,
        job_key: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_seconds: float = DEFAULT_BACKOFF_SECONDS,
        backoff_multiplier: float = DEFAULT_BACKOFF_MULTIPLIER,
        max_backoff_seconds: float = DEFAULT_MAX_BACKOFF_SECONDS,
        concurrency_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        reentrant: Optional[bool] = None,
        space_id: Optional[str] = None,
        priority: Any = None,
    ) -> int:
        """Schedule ``job_name`` for an absolute time or a delay.

        ``job_key`` makes enqueue idempotent while the job is active: calling
        twice with the same key returns the existing id instead of creating a
        duplicate. ``max_attempts`` counts the first run as attempt 1.

        ``concurrency_key``（默认 ``job_name``）决定串行组：同一个 key 同时
        最多只有一条 running。``timeout_seconds`` 到点硬超时（失败进重试/死信）。
        活动行数达到 ``max_queue`` 时抛 :class:`QueueFull`，不无限堆积。

        事件循环隔离（Wave 4 P1(a)）：本方法是同步 SQLite 写。事件循环
        线程上的调用方（网关内托管的排程器 handler）必须用
        :meth:`enqueue_async`，否则一次慢 COMMIT 会堵住整个网关。
        同步端点 / 工作线程 / CLI 上直接调本方法无此问题。
        """
        _warn_sync_enqueue_on_loop()
        # 形状判定（cron-check + scheduler-check-e）：canonical
        # identity (shadow job_name/job_key/concurrency_key were
        # second identities: unclaimed job, double execution,
        # parallel serial group), strict bounded payload (secret
        # plaintext / NaN / object repr / huge rode to disk),
        # exact bool reentrant.
        judged_name = _job_identity(job_name, 200)
        if judged_name is None:
            raise ValueError("job_name must be a judged identity <= 200 chars")
        job_name = judged_name
        if concurrency_key is not None and concurrency_key != "":
            judged_concurrency = _job_identity(concurrency_key, 200)
            if judged_concurrency is None:
                raise ValueError(
                    "concurrency_key must be a judged identity"
                    " <= 200 chars")
            concurrency_key = judged_concurrency
        # Shadow space claim must be judged on the raw payload:
        # cleaning drops shadow duplicate keys first.
        space_id = _validate_space_id(space_id)
        if payload is not None and not _payload_space_ok(
                payload, space_id):
            raise ValueError(
                "payload space_id does not match enqueue space_id; "
                "pass the server-validated space_id explicitly"
            )
        judged_payload = _enqueue_payload(payload)
        if judged_payload is None:
            raise ValueError(
                "payload must be a strict JSON dict <= 1MB")
        payload = judged_payload
        if job_key is not None:
            judged_key = _job_identity(job_key, 500)
            if judged_key is None:
                raise ValueError(
                    "job_key must be a judged identity <= 500 chars")
            job_key = judged_key
        if reentrant is not None and _reentrant_flag(reentrant) is None:
            raise ValueError("reentrant must be a bool")
        priority = self._canonical_priority(priority)
        # Finite/bounded (retry sweep 2026-12-26): NaN passed the
        # plain < comparisons, then _fail computed a NaN retry_at /
        # raised and left the job stuck running; unbounded attempts
        # are a retry storm. Reject at enqueue.
        if type(max_attempts) is not int \
                or not 1 <= max_attempts <= 1000:
            raise ValueError("max_attempts must be an int in 1..1000")
        for _name, _value in (
                ("backoff_seconds", backoff_seconds),
                ("max_backoff_seconds", max_backoff_seconds),
                ("backoff_multiplier", backoff_multiplier)):
            if type(_value) not in (int, float) \
                    or not math.isfinite(_value):
                raise ValueError(f"{_name} must be finite")
        if backoff_seconds < 0 or max_backoff_seconds < 0:
            raise ValueError("backoff delays must be >= 0")
        if backoff_multiplier < 1:
            raise ValueError("backoff_multiplier must be >= 1")
        # Bounded (backoff-check): a finite-but-huge cap overflowed
        # the retry_at timedelta in _fail and left the job running.
        backoff_seconds = _bv.bounded_seconds(
            backoff_seconds, DEFAULT_BACKOFF_SECONDS)
        max_backoff_seconds = _bv.bounded_seconds(
            max_backoff_seconds, DEFAULT_MAX_BACKOFF_SECONDS)
        backoff_multiplier = _bv.bounded_multiplier(
            backoff_multiplier, DEFAULT_BACKOFF_MULTIPLIER)
        timeout = (
            self.job_timeout_seconds if timeout_seconds is None
            else bounded_duration(timeout_seconds, low=0.001)
        )
        if timeout is None or bounded_duration(timeout, low=0.001) is None:
            raise ValueError("timeout_seconds must be finite and > 0")

        delay = bounded_duration(
            delay_seconds, low=0.0, high=366 * 86400.0)
        if delay is None:
            raise ValueError(
                "delay_seconds must be finite, >= 0 and <= 366 days")
        absolute = _as_iso(run_at)
        if absolute is None:
            absolute = (self._now_dt() + timedelta(seconds=delay)).isoformat()
        elif delay:
            raise ValueError("pass either run_at or delay_seconds, not both")

        key = job_key or uuid.uuid4().hex
        ckey = concurrency_key or job_name
        flag = self._reentrant.get(job_name, False) \
            if reentrant is None else reentrant
        now_iso = self._now_dt().isoformat()
        params = (
            key,
            job_name,
            json.dumps(payload, ensure_ascii=False, allow_nan=False),
            PENDING,
            absolute,
            0,
            max_attempts,
            float(backoff_seconds),
            float(backoff_multiplier),
            float(max_backoff_seconds),
            ckey,
            timeout,
            1 if flag else 0,
            space_id,
            priority,
            now_iso,
            now_iso,
        )
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                # 幂等优先：已存在同 key 的活动任务直接返回，不受队列上限影响。
                existing = self._conn.execute(
                    "SELECT id, space_id FROM local_jobs"
                    " WHERE job_key = ? AND status IN ('pending','running','retry_wait')"
                    " ORDER BY id LIMIT 1",
                    (key,),
                ).fetchone()
                if existing is not None:
                    if existing[1] != space_id:
                        # 跨归属同 key：不返回既有 id（泄漏存在性/劫持），
                        # 也不建第二条（唯一索引本就不允许）。
                        raise JobKeyConflictError(
                            "job_key already active under a different space"
                        )
                    self._conn.execute("COMMIT")
                    return int(existing[0])
                self._check_admission(priority)
                cur = self._conn.execute(
                    "INSERT INTO local_jobs"
                    " (job_key, job_name, payload, status, run_at, attempts,"
                    "  max_attempts, backoff_seconds, backoff_multiplier,"
                    "  max_backoff_seconds, concurrency_key, timeout_seconds,"
                    "  reentrant, space_id, priority, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    params,
                )
                self._conn.execute("COMMIT")
                return int(cur.lastrowid)
            except BaseException:
                rollback_quietly(self._conn)
                raise

    async def enqueue_async(
        self,
        job_name: str,
        *,
        run_at: Union[None, str, datetime] = None,
        delay_seconds: float = 0.0,
        job_key: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_seconds: float = DEFAULT_BACKOFF_SECONDS,
        backoff_multiplier: float = DEFAULT_BACKOFF_MULTIPLIER,
        max_backoff_seconds: float = DEFAULT_MAX_BACKOFF_SECONDS,
        concurrency_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        reentrant: Optional[bool] = None,
        space_id: Optional[str] = None,
        priority: Any = None,
    ) -> int:
        """与 :meth:`enqueue` 同义，但 SQLite 写跑在工作线程，不堵事件循环。

        网关内托管的排程器 handler（`run()` 跑在 uvicorn 循环上）自调度
        时必须用本方法：同步 `enqueue` 的 COMMIT 在积压库下可达数秒，
        直接楔住整个网关（Wave 3 楔子：主线程卡在 `enqueue` 的 COMMIT，
        其余约 40 线程空闲）。语义与同步版完全一致（幂等、队列上限、
        参数校验均在工作线程内执行，异常原样抛回调用方——自调度失败
        由 `_execute` 按重试/死信处理，不静默丢链）。
        """
        return await asyncio.to_thread(
            self.enqueue,
            job_name,
            run_at=run_at,
            delay_seconds=delay_seconds,
            job_key=job_key,
            payload=payload,
            max_attempts=max_attempts,
            backoff_seconds=backoff_seconds,
            backoff_multiplier=backoff_multiplier,
            max_backoff_seconds=max_backoff_seconds,
            concurrency_key=concurrency_key,
            timeout_seconds=timeout_seconds,
            reentrant=reentrant,
            space_id=space_id,
            priority=priority,
        )

    def converge_singleton_job(
        self,
        job_name: str,
        *,
        seed_job_key: str,
        seed_run_at: Union[str, datetime],
        seed_payload: Optional[Dict[str, Any]] = None,
        keep_if: Optional[Callable[[Dict[str, Any]], bool]] = None,
        space_id: Optional[str] = None,
        reentrant: Optional[bool] = None,
        priority: Any = None,
    ) -> Dict[str, Any]:
        """把某作业的活动行原子收敛为一条链（单例周期作业播种用）。

        同一 ``job_name`` + 同一归属（``space_id``，``None`` = 全局）下
        活动行（pending/running/retry_wait）多于一条时，只保留一条
        「合格」链，其余标 ``cancelled``（行保留可查，绝不删数据）；
        没有合格链时取消全部活动行并播种 ``seed_job_key`` 一行。
        保留优先级：pending/retry_wait 先于 running（pending 的下一跳
        才是链的延续；running 多为崩溃残留租约），再按 run_at、id。
        ``keep_if`` 收到活动行 dict（id/job_key/status/run_at/payload/
        attempts/space_id）判定是否合格，在事务内调用，必须纯且快。
        其它归属、其它 job_name 的行绝不触碰；终态行不动。

        返回 ``{job_id, seeded, cancelled_ids}``。整个收敛+播种在
        单个 ``BEGIN IMMEDIATE`` 事务内完成，并发 seed 不产生双链；
        播种受队列上限约束，超限抛 :class:`QueueFull` 且回滚
        （旧链原样保留，不留半收敛状态）。
        """
        _warn_sync_enqueue_on_loop()
        # scheduler-check-e: canonical identity, strict seed
        # payload, exact bool reentrant, judged priority upfront
        # (keeper path previously ignored garbage priority).
        judged_name = _job_identity(job_name, 200)
        judged_seed_key = _job_identity(seed_job_key, 500)
        space_id = _validate_space_id(space_id)
        if seed_payload is not None and not _payload_space_ok(
                seed_payload, space_id):
            raise ValueError(
                "payload space_id does not match enqueue space_id; "
                "pass the server-validated space_id explicitly"
            )
        judged_seed_payload = _enqueue_payload(seed_payload)
        if judged_name is None or judged_seed_key is None \
                or judged_seed_payload is None:
            raise ValueError(
                "converge needs judged job_name/seed_job_key"
                " and a strict JSON seed_payload <= 1MB")
        job_name = judged_name
        seed_job_key = judged_seed_key
        seed_payload = judged_seed_payload
        if reentrant is not None and _reentrant_flag(reentrant) is None:
            raise ValueError("reentrant must be a bool")
        if keep_if is not None and not callable(keep_if):
            raise ValueError("keep_if must be callable or None")
        priority = self._canonical_priority(priority)
        seed_run_iso = _as_iso(seed_run_at)
        scope_sql, scope_params = _scope_clause(space_id)
        now_iso = self._now_dt().isoformat()
        flag = (
            self._reentrant.get(job_name, False)
            if reentrant is None
            else reentrant
        )
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                # scheduler-check-f: shadow stock status/name
                # rows are the same chain; exact-status SQL never
                # saw them and convergence left a second chain.
                rows = self._conn.execute(
                    "SELECT id, job_key, job_name, payload, status,"
                    " run_at, attempts, space_id FROM local_jobs"
                    " WHERE status NOT IN"
                    " ('completed','dead','cancelled')"
                    + scope_sql
                    + " ORDER BY run_at, id LIMIT 100000",
                    scope_params,
                ).fetchall()
                active: List[Dict[str, Any]] = []
                for row in rows:
                    status = _canonical_status(row[4])
                    if status not in ACTIVE_STATUSES:
                        continue
                    if _job_identity(row[2], 200) != job_name:
                        continue
                    # Judged stock row: corrupt payload/attempts
                    # never crash convergence for the whole chain.
                    active.append(
                        {
                            "id": int(row[0]),
                            "job_key": _job_identity(row[1], 500) or "",
                            "payload": _claimed_payload(row[3]) or {},
                            "status": status,
                            "run_at": _run_at_iso(row[5]) or "",
                            "attempts": _sched_count(row[6]),
                            "space_id": _sched_label(row[7]) or None,
                        }
                    )
                # Only exact True keeps a chain ("false" is truthy).
                # keep_if receives a copy: mutating it must not
                # forge the keeper id or hide a second chain.
                eligible = [
                    job for job in active
                    if keep_if is None or keep_if({
                        **job,
                        "payload": dict(job["payload"]),
                    }) is True
                ]
                eligible.sort(
                    key=lambda job: (
                        0 if job["status"] in (PENDING, RETRY_WAIT) else 1,
                        str(job["run_at"]),
                        job["id"],
                    )
                )
                keeper = eligible[0] if eligible else None
                cancelled_ids = [
                    job["id"]
                    for job in active
                    if keeper is None or job["id"] != keeper["id"]
                ]
                running_cancelled_ids = [
                    job["id"]
                    for job in active
                    if job["id"] in cancelled_ids and job["status"] == RUNNING
                ]
                if cancelled_ids:
                    marks = ",".join("?" for _ in cancelled_ids)
                    self._conn.execute(
                        "UPDATE local_jobs SET status = ?, updated_at = ?,"
                        " lease_owner = NULL, lease_expires_at = NULL,"
                        " lease_token = NULL"
                        f" WHERE id IN ({marks})",
                        (CANCELLED, now_iso, *cancelled_ids),
                    )
                if keeper is not None:
                    self._conn.execute("COMMIT")
                    # P1 Q2：被收敛取消的 running handler 真停，
                    # 不只是改 DB（token 已清，终态写亦被 fencing 拒）。
                    self._signal_cancel(running_cancelled_ids)
                    return {
                        "job_id": keeper["id"],
                        "seeded": False,
                        "cancelled_ids": cancelled_ids,
                    }
                # seed key 若被其它作业/归属的活动行占用，唯一索引不允许
                # 第二条；同作业同归属的活动行刚已全部取消，不在此列。
                clash = self._conn.execute(
                    "SELECT id FROM local_jobs WHERE job_key = ?"
                    " AND status IN ('pending','running','retry_wait')"
                    " ORDER BY id LIMIT 1",
                    (seed_job_key,),
                ).fetchone()
                if clash is not None:
                    raise JobKeyConflictError(
                        "job_key already active under a different job or space"
                    )
                self._check_admission(priority)
                cur = self._conn.execute(
                    "INSERT INTO local_jobs"
                    " (job_key, job_name, payload, status, run_at, attempts,"
                    "  max_attempts, backoff_seconds, backoff_multiplier,"
                    "  max_backoff_seconds, concurrency_key, timeout_seconds,"
                    "  reentrant, space_id, priority, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        seed_job_key,
                        job_name,
                        json.dumps(
                            seed_payload, ensure_ascii=False,
                            allow_nan=False
                        ),
                        PENDING,
                        seed_run_iso,
                        0,
                        DEFAULT_MAX_ATTEMPTS,
                        DEFAULT_BACKOFF_SECONDS,
                        DEFAULT_BACKOFF_MULTIPLIER,
                        DEFAULT_MAX_BACKOFF_SECONDS,
                        job_name,
                        self.job_timeout_seconds,
                        1 if flag else 0,
                        space_id,
                        self._canonical_priority(priority),
                        now_iso,
                        now_iso,
                    ),
                )
                self._conn.execute("COMMIT")
                self._signal_cancel(running_cancelled_ids)
                return {
                    "job_id": int(cur.lastrowid),
                    "seeded": True,
                    "cancelled_ids": cancelled_ids,
                }
            except BaseException:
                rollback_quietly(self._conn)
                raise

    def cancel_jobs_by_prefix(
        self, prefix: str, *, space_id: Any = UNSCOPED
    ) -> int:
        """按 ``job_key`` 前缀取消尚未完成的 job，返回取消条数。

        提醒取消/修改时用它把已经排在队列里的后续触发一并撤销：只动
        ``pending/running/retry_wait``（未来工作），已完成/已死信的历史记录
        保留不动。正在执行的 job 被真停（P1 Q2：落库 cancelled + 清
        lease token + 向 handler 投递取消信号），handler 后续步骤不再
        执行、完成写被 fencing 拒绝，不会重复响。
        """
        prefix = _cancel_prefix_or_none(prefix)
        if prefix is None:
            raise ValueError("prefix must be non-empty")
        # Shadow prefix spelling is the same job-key prefix.
        prefix = _sched_label(prefix) or prefix
        now = self._now_dt().isoformat()
        # LIKE 通配符必须转义：prefix 里的 %/_ 若原样进 LIKE，
        # 一条提醒的取消能误伤 key 相近的其他 job（跨归属同理）。
        escaped = like_escape(prefix)
        scope_sql, scope_params = _scope_clause(space_id)
        with self._lock:
            # scheduler-check-f: shadow stock status rows are
            # active too; exact-status SQL left them to run.
            matched = self._conn.execute(
                "SELECT id, status FROM local_jobs"
                " WHERE job_key LIKE ? ESCAPE '\\'" + scope_sql
                + " LIMIT 100000",
                (f"{escaped}%", *scope_params),
            ).fetchall()
            active_ids = [
                int(row[0]) for row in matched
                if _canonical_status(row[1]) in ACTIVE_STATUSES]
            running_ids = [
                int(row[0]) for row in matched
                if _canonical_status(row[1]) == RUNNING]
            cancelled = 0
            for start in range(0, len(active_ids), 500):
                chunk = active_ids[start:start + 500]
                marks = ",".join("?" for _ in chunk)
                cursor = self._conn.execute(
                    "UPDATE local_jobs SET status = ?, updated_at = ?,"
                    " lease_owner = NULL, lease_expires_at = NULL,"
                    " lease_token = NULL"
                    f" WHERE id IN ({marks})",
                    (CANCELLED, now, *chunk),
                )
                cancelled += int(cursor.rowcount)
        self._signal_cancel(running_ids)
        return cancelled

    def cancel_job(
        self, job_id: int, *, space_id: Any = UNSCOPED
    ) -> Optional[Dict[str, Any]]:
        """幂等取消单条 job。跨 Space/不存在返回 None（同形不泄漏）。

        活动 job → ``cancelled``；已 ``cancelled`` 重复调用仍返回成功
        形状；``completed``/``dead`` 终态不被覆盖，如实返回原状态。
        返回 job dict 另加 ``cancelled`` / ``already_terminal`` /
        ``signal_delivered`` 三键。

        真停（P1 Q2）：job 正在执行时，落库 cancelled + 清 lease
        token 后向运行中 handler 投递取消信号（``signal_delivered``
        为 True 表示信号已投递到 task；handler 尚未登记时信号以
        cancel 请求登记形式生效，``_execute`` 启动即停）。重复
        cancel 已 cancelled 但 handler 仍在跑的 job 会再次投递，
        对付吞掉第一次取消的不合作 handler。to_thread 线程杀不掉：
        已在线程内的同步副作用可能跑完，后续步骤不再执行。
        """
        judged_id = _cancel_job_id_or_none(job_id)
        if judged_id is None:
            return None
        job_id = judged_id
        scope_sql, scope_params = _scope_clause(space_id)
        now = self._now_dt().isoformat()
        was_running = False
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._conn.execute(
                    "SELECT status FROM local_jobs WHERE id = ?" + scope_sql,
                    (job_id, *scope_params),
                ).fetchone()
                if row is None:
                    self._conn.execute("COMMIT")
                    return None
                # scheduler-check-f: shadow stock status is the
                # same state; PENDING read not-active and ran.
                status = _canonical_status(row[0]) or ""
                was_running = status == RUNNING
                if status in ACTIVE_STATUSES:
                    self._conn.execute(
                        "UPDATE local_jobs SET status = ?, updated_at = ?,"
                        " lease_owner = NULL, lease_expires_at = NULL,"
                        " lease_token = NULL"
                        " WHERE id = ?",
                        (CANCELLED, now, job_id),
                    )
                    status = CANCELLED
                self._conn.execute("COMMIT")
            except BaseException:
                rollback_quietly(self._conn)
                raise
        signal_delivered = False
        if was_running or (
            status == CANCELLED and self.is_cancel_requested(job_id)
        ):
            signal_delivered = self._signal_cancel([job_id]) > 0
        job = self.get_job(job_id, space_id=space_id)
        if job is None:  # pragma: no cover - 事务内刚确认存在
            return None
        job["cancelled"] = status == CANCELLED
        job["already_terminal"] = status in (COMPLETED, DEAD)
        job["signal_delivered"] = signal_delivered
        return job

    def redrive_dead_letter(
        self,
        job_id: int,
        *,
        space_id: Any = UNSCOPED,
        delay_seconds: float = 0.0,
    ) -> Optional[int]:
        """重投一条死信：建新 job 并返回新 id，原死信行保留可查。

        跨 Space/不存在返回 None；目标不是 ``dead``（含已 cancelled）
        抛 ValueError——cancelled 绝不借重投复活。权限（谁能重投）
        由调用方（网关）校验；本方法只认服务端传入的 Space 范围。
        新 job 复制原 job 的 name/payload/归属/重试与并发参数，
        ``job_key`` 加唯一后缀，不与原 key 的幂等语义纠缠。
        """
        judged_id = _cancel_job_id_or_none(job_id)
        if judged_id is None:
            return None
        job_id = judged_id
        scope_sql, scope_params = _scope_clause(space_id)
        now_dt = self._now_dt()
        now = now_dt.isoformat()
        delay = bounded_duration(
            delay_seconds, low=0.0, high=366 * 86400.0)
        if delay is None:
            raise ValueError(
                "delay_seconds must be finite, >= 0 and <= 366 days")
        run_at = (now_dt + timedelta(seconds=delay)).isoformat()
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                row = self._conn.execute(
                    "SELECT job_key, job_name, payload, status, max_attempts,"
                    " backoff_seconds, backoff_multiplier, max_backoff_seconds,"
                    " concurrency_key, timeout_seconds, reentrant, space_id,"
                    " priority"
                    " FROM local_jobs WHERE id = ?" + scope_sql,
                    (job_id, *scope_params),
                ).fetchone()
                if row is None:
                    self._conn.execute("COMMIT")
                    return None
                if _canonical_status(row[3]) != DEAD:
                    raise ValueError(
                        "only dead letters can be redriven")
                # scheduler-check-f: judged stock copy.  Empty
                # concurrency crashed NOT NULL, secret concurrency
                # ditto, huge max_attempts was a retry storm,
                # empty name inserted an unclaimable copy, garbage
                # space rode cross-scope, timeout 0 rode.
                judged_name = _job_identity(row[1], 200)
                if judged_name is None:
                    raise ValueError(
                        "dead letter job_name is not a judged identity")
                try:
                    judged_space = _validate_space_id(row[11])
                    # scheduler-check-g: padded/shadow stock space
                    # canonicalised by the guard is a second
                    # ownership spelling; redrive only exact.
                    if judged_space != row[11]:
                        raise ValueError("shadow space")
                except ValueError:
                    raise ValueError(
                        "dead letter space_id is not judged") from None
                if judged_space != row[11]:
                    # Stock row spelling (' alice ') is a second
                    # identity beside the canonical id; redriving it
                    # would mint a cross-scope copy.
                    raise ValueError(
                        "dead letter space_id is not judged")
                judged_concurrency = _job_identity(row[8], 200) \
                    or judged_name
                priority = normalize_priority(row[12]) or DEFAULT_PRIORITY
                self._check_admission(priority)
                cur = self._conn.execute(
                    "INSERT INTO local_jobs"
                    " (job_key, job_name, payload, status, run_at, attempts,"
                    "  max_attempts, backoff_seconds, backoff_multiplier,"
                    "  max_backoff_seconds, concurrency_key, timeout_seconds,"
                    "  reentrant, space_id, priority, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        f"{_job_identity(row[0], 500) or 'redrive'}:redrive:"
                        f"{uuid.uuid4().hex[:12]}",
                        judged_name,
                        _sched_payload_text(row[2]),
                        PENDING,
                        run_at,
                        _sched_count(row[4], cap=1000)
                        or DEFAULT_MAX_ATTEMPTS,
                        bounded_duration(row[5], low=0.0)
                        or DEFAULT_BACKOFF_SECONDS,
                        bounded_duration(row[6], low=0.0)
                        or DEFAULT_BACKOFF_MULTIPLIER,
                        bounded_duration(row[7], low=0.0)
                        or DEFAULT_MAX_BACKOFF_SECONDS,
                        judged_concurrency,
                        timeout_seconds_or_none(row[9])
                        or self.job_timeout_seconds,
                        1 if _sched_enabled(row[10]) else 0,
                        judged_space,
                        priority,
                        now,
                        now,
                    ),
                )
                new_id = int(cur.lastrowid)
                self._conn.execute("COMMIT")
            except BaseException:
                rollback_quietly(self._conn)
                raise
        self.audit_event(
            "local_scheduler.dead_letter_redriven",
            "success",
            {"job_id": job_id, "new_job_id": new_id,
             "space_id": _sched_label(row[11]) or None},
        )
        return new_id

    # -- claim / state transitions ----------------------------------------

    def _normalize_stock_rows(self, now_iso: str) -> None:
        """Canonicalize shadow stock rows inside the caller's
        write transaction (scheduler-check-f).

        Shadow status/name/concurrency/priority spellings were
        second identities to exact SQL: claim ran beside a
        shadow serial group, shadow running leases never
        recovered, garbage run_at executed early.  Only rows
        that can differ are scanned; garbage run_at on an
        active row dead-letters instead of executing.
        """
        rows = self._conn.execute(
            "SELECT id, job_name, status, run_at, concurrency_key,"
            " priority FROM local_jobs WHERE"
            " status NOT IN ('pending','running','retry_wait',"
            " 'completed','dead','cancelled')"
            " OR (status IN ('pending','running','retry_wait') AND ("
            "  concurrency_key GLOB '*[^ -~]*'"
            "  OR job_name GLOB '*[^ -~]*'"
            "  OR priority NOT IN"
            "   ('critical','high','medium','low')"
            "  OR run_at NOT GLOB '????-??-??T*'))"
            " LIMIT 100000"
        ).fetchall()
        for row in rows:
            status = _canonical_status(row[2])
            if status is None:
                continue
            name = _job_identity(row[1], 200)
            concurrency = _job_identity(row[4], 200) or name or ""
            priority = normalize_priority(row[5]) or DEFAULT_PRIORITY
            run_at = _run_at_iso(row[3])
            if status in ACTIVE_STATUSES and run_at is None:
                self._conn.execute(
                    "UPDATE local_jobs SET status = 'dead',"
                    " last_error = ?, dead_lettered_at = ?,"
                    " updated_at = ?, lease_owner = NULL,"
                    " lease_expires_at = NULL, lease_token = NULL"
                    " WHERE id = ?",
                    ("run_at is not a judged timestamp",
                     now_iso, now_iso, row[0]),
                )
                continue
            self._conn.execute(
                "UPDATE local_jobs SET status = ?, job_name = ?,"
                " run_at = ?, concurrency_key = ?, priority = ?"
                " WHERE id = ?",
                (status, name or row[1], run_at or row[3],
                 concurrency, priority, row[0]),
            )

    def _claim_due(
        self, limit: int, only_job_names: Optional[frozenset] = None
    ) -> List[Dict[str, Any]]:
        """Atomically claim up to ``limit`` due jobs, one at a time.

        Re-selecting after each update inside the same ``BEGIN IMMEDIATE``
        transaction is what enforces "one job per job_name at a time": the
        newly running row is visible to the next SELECT's NOT EXISTS check.

        ``only_job_names`` 非空时只认领这些作业（shedding 时只认领关键作业，
        非关键作业留在队列里，下个 tick 重试——延期，不是丢弃）。
        """
        now_dt = self._now_dt()
        now = now_dt.isoformat()
        lease_until = (now_dt + timedelta(seconds=self.lease_seconds)).isoformat()
        claimed: List[Dict[str, Any]] = []
        name_filter = ""
        params: List[Any] = [now]
        # scheduler-check-e: judged limit/name filter (garbage
        # limit crashed range(), bare-string names iterated
        # per character, shadow names never matched).
        judged_limit = min(_tick_counter(limit), 1000)
        if only_job_names:
            if type(only_job_names) not in (set, frozenset, list, tuple):
                return []
            judged_names = sorted({
                name for name in (
                    _job_identity(item, 200)
                    for item in list(only_job_names)[:1000])
                if name})
            if not judged_names:
                return []
            placeholders = ",".join("?" for _ in judged_names)
            name_filter = f"   AND j.job_name IN ({placeholders})"
            params.extend(judged_names)
        # CAP-18 有效档 SQL 式（task_priority 唯一口径）：基础档 +
        # aging 升档封顶 3。created_at 为 naive UTC ISO，strftime
        # 按 UTC 解 epoch；now 同口径换算。
        aware = now_dt if now_dt.tzinfo is not None else now_dt.replace(
            tzinfo=timezone.utc)
        params.extend([aware.timestamp(), AGING_PROMOTION_SECONDS])
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._normalize_stock_rows(now)
                for _ in range(judged_limit):
                    row = self._conn.execute(
                        "SELECT id, job_key, job_name, payload, attempts, max_attempts,"
                        " timeout_seconds, space_id, priority, created_at"
                        " FROM local_jobs j"
                        " WHERE j.status IN ('pending','retry_wait')"
                        "   AND j.run_at <= ?"
                        f"{name_filter}"
                        "   AND NOT EXISTS ("
                        "     SELECT 1 FROM local_jobs r"
                        "     WHERE r.status = 'running'"
                        "       AND COALESCE(NULLIF(r.concurrency_key, ''), r.job_name)"
                        "         = COALESCE(NULLIF(j.concurrency_key, ''), j.job_name)"
                        "   )"
                        " ORDER BY MIN(3,"
                        "  (CASE j.priority WHEN 'critical' THEN 3"
                        "   WHEN 'high' THEN 2 WHEN 'low' THEN 0 ELSE 1 END)"
                        "  + MAX(0, CAST((? - CAST(strftime('%s',"
                        "      j.created_at) AS REAL)) / ? AS INTEGER))) DESC,"
                        " (SELECT COUNT(*) FROM local_jobs r2"
                        "  WHERE r2.status = 'running'"
                        "  AND COALESCE(r2.space_id, '') ="
                        "      COALESCE(j.space_id, '')),"
                        " j.run_at, j.id LIMIT 1",
                        tuple(params),
                    ).fetchone()
                    if row is None:
                        break
                    # P1 Q1 fencing：每次 claim 生成唯一 attempt 代次
                    # 令牌。旧 attempt（租约过期被回收后迟到返回）的
                    # 终态/进度写带旧 token，条件更新匹配不到本行。
                    lease_token = uuid.uuid4().hex
                    cursor = self._conn.execute(
                        "UPDATE local_jobs SET status = 'running',"
                        " attempts = attempts + 1, lease_owner = ?,"
                        " lease_expires_at = ?, lease_token = ?,"
                        " exec_started_at = NULL, updated_at = ?"
                        " WHERE id = ?"
                        " AND status IN ('pending','retry_wait')",
                        (self.owner, lease_until, lease_token, now, row[0]),
                    )
                    if cursor.rowcount == 0:
                        continue
                    # Judged stock row (scheduler-check-e):
                    # corrupt payload dead-letters via unknown
                    # handler instead of crashing every claim or
                    # running with garbage; text counters judged.
                    claimed_payload = _claimed_payload(row[3])
                    claimed.append(
                        {
                            "id": int(row[0]),
                            "job_key": _job_identity(row[1], 500) or "",
                            # ci40: label emptied jarvis.* names
                            # -> handler-not-registered dead letter.
                            "job_name": (_job_identity(row[2], 200) or "")
                            if claimed_payload is not None else "",
                            "payload": claimed_payload or {},
                            "attempts": _sched_count(row[4]) + 1,
                            "max_attempts": _sched_count(
                                row[5], cap=1000) or 1,
                            "timeout_seconds": timeout_seconds_or_none(row[6]),
                            "space_id": _sched_label(row[7]) or None,
                            "priority": normalize_priority(row[8])
                            or DEFAULT_PRIORITY,
                            "lease_token": lease_token,
                        }
                    )
                self._conn.execute("COMMIT")
            except BaseException:
                rollback_quietly(self._conn)
                raise
        return claimed

    @staticmethod
    def _fence_clause(lease_token: Any) -> tuple:
        """lease fencing 条件片段（P1 Q1）。

        显式传 token（含 None = 旧行 claim）时要求库里 token 与之
        完全一致（``IS ?`` 对 NULL 与值都成立）；旧 attempt 的 token
        与新 attempt 不一致、或 cancel 已清 token 时匹配不到行，
        写被拒。缺省哨兵只给旧内部直调兼容（生产路径必传 token）。
        """
        if lease_token is _UNSET:
            return "", ()
        if lease_token is not None and _lease_id_or_none(lease_token) is None:
            # Garbage token matches nothing (never bind a container).
            return " AND 1 = 0", ()
        return " AND lease_token IS ?", (lease_token,)

    def _complete(
        self, job_id: int, result: Any, lease_token: Any = _UNSET
    ) -> bool:
        """终态写（fencing）：只有当前 attempt 能写 completed。

        返回是否落盘。旧 attempt 迟到完成、或被 cancel 后 handler
        吞取消跑完，token 不匹配 → False，状态原样保留。
        """
        judged_id = _cancel_job_id_or_none(job_id)
        if judged_id is None:
            return False
        job_id = judged_id
        now = self._now_dt().isoformat()
        fence_sql, fence_params = self._fence_clause(lease_token)
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE local_jobs SET status = 'completed', result = ?,"
                " completed_at = ?, updated_at = ?, lease_owner = NULL,"
                " lease_expires_at = NULL, lease_token = NULL"
                " WHERE id = ? AND status = 'running'" + fence_sql,
                (
                    # scheduler-check-f: strict bounded cleaned
                    # result; secret/NaN/object-repr/huge rode
                    # to disk, circular crashed leaving running.
                    _judged_result(result),
                    now,
                    now,
                    job_id,
                    *fence_params,
                ),
            )
        if cursor.rowcount == 0:
            # 已被取消、已被租约回收、或旧 attempt 迟到：不能覆盖。
            logger.info(
                "local job %s finished after it was no longer the "
                "current attempt; result discarded (status preserved)",
                job_id,
            )
            return False
        return True

    @staticmethod
    def _retry_delay_seconds(*, backoff_seconds: float,
                             backoff_multiplier: float,
                             max_backoff_seconds: float,
                             attempt: int) -> float:
        """Overflow-safe capped exponential delay (retry sweep).

        ``base * multiplier ** (attempt - 1)`` overflows long before
        ``min()`` can cap it for extreme stored values, and the
        OverflowError left the job stuck in running. Compare in log
        space first, like dual_engine.compute_backoff.
        """
        # Judged shapes (backoff-check): tampered stock rows crashed
        # float()/attempt arithmetic, a negative base jumped to the
        # cap, and an unbounded cap overflowed retry_at.
        return _bv.exponential_delay(
            base=backoff_seconds, multiplier=backoff_multiplier,
            cap=max_backoff_seconds, attempt=attempt,
            default_base=DEFAULT_BACKOFF_SECONDS,
            default_multiplier=DEFAULT_BACKOFF_MULTIPLIER,
            default_cap=DEFAULT_MAX_BACKOFF_SECONDS)

    def _fail(self, job: Dict[str, Any], error: str) -> None:
        # Judged (backoff-check + scheduler-check-f): tampered
        # job dict crashed KeyError, secret error rode store /
        # audit / hooks / logs.
        judged = _judged_job(job)
        if judged is None:
            return
        job = judged
        attempt = job["attempts"]
        max_attempts = job["max_attempts"]
        error = _judged_error(error)
        with self._lock:
            row = self._conn.execute(
                "SELECT backoff_seconds, backoff_multiplier, max_backoff_seconds"
                " FROM local_jobs WHERE id = ?",
                (job["id"],),
            ).fetchone()
        if row is None:  # pragma: no cover - 行被外部删除
            logger.error("local job %s vanished before failure handling", job["id"])
            return
        if attempt >= max_attempts:
            self._dead_letter(job, error, attempts=attempt)
            return
        delay = self._retry_delay_seconds(
            backoff_seconds=row[0],
            backoff_multiplier=row[1],
            max_backoff_seconds=row[2], attempt=attempt)
        retry_at = (self._now_dt() + timedelta(seconds=delay)).isoformat()
        now = self._now_dt().isoformat()
        # fencing：claimed job dict 带 lease_token；旧 attempt 的
        # 迟到失败不能把新 attempt 打回 retry_wait。
        fence_sql, fence_params = self._fence_clause(
            job["lease_token"] if "lease_token" in job else _UNSET
        )
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE local_jobs SET status = 'retry_wait', run_at = ?,"
                " last_error = ?, updated_at = ?, lease_owner = NULL,"
                " lease_expires_at = NULL, lease_token = NULL"
                " WHERE id = ? AND status = 'running'" + fence_sql,
                (retry_at, error, now, job["id"], *fence_params),
            )
        if cursor.rowcount == 0:
            logger.info(
                "local job %s failed after being cancelled or superseded; "
                "state preserved",
                job["id"],
            )
            return
        logger.warning(
            "local job %s (%s) attempt %d/%d failed; retry in %.1fs: %s",
            job["id"],
            job["job_name"],
            attempt,
            max_attempts,
            delay,
            error[:200],
        )

    def _dead_letter(self, job: dict[str, Any], error: str, attempts: int) -> None:
        judged = _judged_job(job)
        if judged is None:
            return
        job = judged
        attempts = _sched_count(attempts, cap=1000) or job["attempts"]
        error = _judged_error(error)
        now = self._now_dt().isoformat()
        fence_sql, fence_params = self._fence_clause(
            job["lease_token"] if "lease_token" in job else _UNSET
        )
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE local_jobs SET status = 'dead', last_error = ?,"
                " dead_lettered_at = ?, updated_at = ?, lease_owner = NULL,"
                " lease_expires_at = NULL, lease_token = NULL"
                " WHERE id = ? AND status = 'running'" + fence_sql,
                (error, now, now, job["id"], *fence_params),
            )
        if cursor.rowcount == 0:
            # 已被取消、已由别处结束、或旧 attempt 迟到：死信不能
            # 覆盖 cancelled / 新 attempt 的状态，hook 也不触发。
            logger.info(
                "local job %s would be dead-lettered but is no longer "
                "the current attempt; state preserved",
                job["id"],
            )
            return
        logger.error(
            "local job %s (%s) exhausted %d attempts -> dead letter: %s",
            job["id"],
            job["job_name"],
            attempts,
            error[:200],
        )
        details: Dict[str, Any] = {
            "job_id": job["id"],
            "job_key": job.get("job_key"),
            "job_name": job["job_name"],
            "attempts": attempts,
            "max_attempts": job["max_attempts"],
            "error": _judged_error(error, 500),
        }
        if job.get("space_id"):
            details["space_id"] = job["space_id"]
        self.audit_event("local_scheduler.dead_letter", "failure", details)
        info = {
            "id": job["id"],
            "job_key": job.get("job_key"),
            "job_name": job["job_name"],
            "payload": dict(job.get("payload") or {}),
            "attempts": attempts,
            "last_error": error,
            "space_id": job.get("space_id"),
        }
        fire_dead_letter_hooks(self._dead_letter_hooks, info)

    def _release(self, job_id: int, lease_token: Any = _UNSET) -> None:
        """Graceful shutdown during execution: give the attempt back.

        fencing：旧 attempt 停机释放不能把新 attempt 打回 pending；
        被用户取消的 job 也不走这里（_execute 先查 cancel 登记）。
        """
        judged_id = _cancel_job_id_or_none(job_id)
        if judged_id is None:
            return
        job_id = judged_id
        now = self._now_dt().isoformat()
        fence_sql, fence_params = self._fence_clause(lease_token)
        with self._lock:
            self._conn.execute(
                "UPDATE local_jobs SET status = 'pending', run_at = ?,"
                " attempts = CASE WHEN attempts > 0 THEN attempts - 1 ELSE 0 END,"
                " updated_at = ?, lease_owner = NULL, lease_expires_at = NULL,"
                " lease_token = NULL"
                " WHERE id = ? AND status = 'running'" + fence_sql,
                (now, now, job_id, *fence_params),
            )

    # -- recovery ---------------------------------------------------------

    def recover_expired_leases(self, *, force: bool = False) -> int:
        """Requeue rows whose worker died — survives restart.

        ``force=True`` is used once at :meth:`run` startup: this module assumes
        **one scheduler process per database**, so every row still marked
        ``running`` at startup belongs to a dead predecessor and is reclaimed
        immediately instead of waiting out its lease. While running, the
        periodic sweep stays lease-based (``force=False``) so a live lease is
        never stolen.
        """
        now = self._now_dt()
        now_iso = now.isoformat()
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._normalize_stock_rows(now_iso)
                if _lease_true_flag(force):
                    rows = self._conn.execute(
                        "SELECT id, attempts, max_attempts, reentrant, exec_started_at,"
                        " job_key, job_name, payload, space_id, lease_token,"
                        " lease_expires_at"
                        " FROM local_jobs WHERE status = 'running'"
                    ).fetchall()
                else:
                    # 回收过期租约；本进程正在执行的 job（在 _active_ids 里）
                    # 跳过，避免"没显式心跳就被自己当崩溃回收"→同任务跑两遍。
                    # 本进程停机遗弃 attempt（v53）也纳入：线程结束后
                    # 不等租约到期即可回收，token 匹配才算数。
                    from src.tasks.job_blocking import abandoned_job_ids
                    abandoned_ids = abandoned_job_ids()
                    if abandoned_ids:
                        marks = ",".join("?" * len(abandoned_ids))
                        rows = self._conn.execute(
                            "SELECT id, attempts, max_attempts, reentrant,"
                            " exec_started_at, job_key, job_name, payload,"
                            " space_id, lease_token, lease_expires_at"
                            " FROM local_jobs WHERE status = 'running'"
                            " AND ((lease_expires_at IS NOT NULL"
                            " AND lease_expires_at < ?)"
                            f" OR id IN ({marks}))",
                            (now_iso, *abandoned_ids),
                        ).fetchall()
                    else:
                        rows = self._conn.execute(
                            "SELECT id, attempts, max_attempts, reentrant,"
                            " exec_started_at, job_key, job_name, payload,"
                            " space_id, lease_token, lease_expires_at"
                            " FROM local_jobs WHERE status = 'running'"
                            " AND lease_expires_at IS NOT NULL"
                            " AND lease_expires_at < ?",
                            (now_iso,),
                        ).fetchall()
                dead_infos: List[Dict[str, Any]] = []
                recovered = 0
                from src.tasks.job_blocking import (
                    clear_abandoned_attempt,
                    has_inflight_for_job,
                    is_abandoned_attempt,
                )
                for (
                    job_id, attempts, max_attempts, reentrant, exec_started_at,
                    job_key, job_name, payload, space_id, lease_token,
                    lease_expires_at,
                ) in rows:
                    if job_id in self._active_ids:
                        continue
                    if has_inflight_for_job(job_id):
                        # Same-process restart after shutdown cancel:
                        # the abandoned worker thread is still running
                        # this job's side effects.  Reclaiming now
                        # (force at startup included) would spawn a
                        # concurrent second run (v53 probe peak 2).
                        # Once the thread truly ends the registry
                        # clears and the next sweep recovers the row.
                        continue
                    abandoned_match = is_abandoned_attempt(
                        job_id, lease_token)
                    if (not _lease_true_flag(force)
                            and not abandoned_match
                            and not (isinstance(lease_expires_at, str)
                                     and lease_expires_at < now_iso)):
                        # Included only by abandoned-id match but
                        # this is a fresh attempt (new token) with
                        # a live lease: never steal it.
                        continue
                    if abandoned_match:
                        clear_abandoned_attempt(job_id, lease_token)
                    # scheduler-check-f: judged stock row.  Text
                    # counters / corrupt payload crashed the whole
                    # sweep, reentrant="false" reran a
                    # non-idempotent handler, secret labels rode
                    # audit/hooks.
                    attempts = _sched_count(attempts, cap=1000)
                    max_attempts = _sched_count(
                        max_attempts, cap=1000) or 1
                    reentrant = _sched_enabled(reentrant)
                    exec_started = type(exec_started_at) is str \
                        and bool(exec_started_at.strip())
                    job_key = _sched_label(job_key)
                    job_name = _sched_label(job_name)
                    payload = _claimed_payload(payload) or {}
                    space_id = _sched_label(space_id) or None
                    if exec_started and not reentrant:
                        # 默认口径：不可重入。handler 已开始 = 副作用可能已发生，
                        # 重启后再跑就是第二条副作用 → 直接死信，不重跑。
                        cursor = self._conn.execute(
                            "UPDATE local_jobs SET status = 'dead',"
                            " last_error = ?, dead_lettered_at = ?, updated_at = ?,"
                            " lease_owner = NULL, lease_expires_at = NULL,"
                            " lease_token = NULL"
                            " WHERE id = ? AND status = 'running'"
                            " AND lease_token IS ?",
                            (
                                "执行已开始后进程退出；任务默认不可重入，"
                                "为避免重复副作用不再重跑",
                                now_iso,
                                now_iso,
                                job_id,
                                lease_token,
                            ),
                        )
                        if cursor.rowcount == 0:
                            continue
                        recovered += 1
                        dead_infos.append({
                            "id": int(job_id), "job_key": job_key,
                            "job_name": job_name,
                            "payload": payload,
                            "attempts": attempts,
                            "last_error": "执行已开始后进程退出；任务默认不可重入，"
                            "为避免重复副作用不再重跑",
                            "space_id": space_id,
                        })
                        continue
                    if attempts >= max_attempts:
                        cursor = self._conn.execute(
                            "UPDATE local_jobs SET status = 'dead',"
                            " last_error = 'lease expired (worker crashed)',"
                            " dead_lettered_at = ?, updated_at = ?,"
                            " lease_owner = NULL, lease_expires_at = NULL,"
                            " lease_token = NULL"
                            " WHERE id = ? AND status = 'running'"
                            " AND lease_token IS ?",
                            (now_iso, now_iso, job_id, lease_token),
                        )
                        if cursor.rowcount == 0:
                            continue
                        recovered += 1
                        dead_infos.append({
                            "id": int(job_id), "job_key": job_key,
                            "job_name": job_name,
                            "payload": payload,
                            "attempts": attempts,
                            "last_error": "lease expired (worker crashed)",
                            "space_id": space_id,
                        })
                    else:
                        cursor = self._conn.execute(
                            "UPDATE local_jobs SET status = 'retry_wait',"
                            " run_at = ?, last_error = 'lease expired (worker crashed)',"
                            " updated_at = ?, lease_owner = NULL,"
                            " lease_expires_at = NULL, lease_token = NULL"
                            " WHERE id = ? AND status = 'running'"
                            " AND lease_token IS ?",
                            (now_iso, now_iso, job_id, lease_token),
                        )
                        recovered += int(cursor.rowcount)
                self._conn.execute("COMMIT")
            except BaseException:
                rollback_quietly(self._conn)
                raise
        if recovered:
            logger.warning(
                "local scheduler recovered %d crashed job lease(s): %s",
                recovered,
                ", ".join(str(r[0]) for r in rows[:20]),
            )
            self.audit_event(
                "local_scheduler.recovered",
                "attention",
                {"count": recovered,
                 "job_ids": [int(r[0]) for r in rows]},
            )
        # 恢复路径进的死信与重试耗尽同等可见：审计 + hook（如提醒标
        # missed），死信行已先落盘，通知失败不回滚。
        for info in dead_infos:
            details = {
                "job_id": info["id"],
                "job_key": info["job_key"],
                "job_name": info["job_name"],
                "attempts": info["attempts"],
                "error": info["last_error"][:500],
            }
            if info.get("space_id"):
                details["space_id"] = info["space_id"]
            self.audit_event(
                "local_scheduler.dead_letter", "failure", details)
            fire_dead_letter_hooks(self._dead_letter_hooks, info)
        return recovered

    def heartbeat(
        self, job_id: Optional[int] = None, lease_token: Any = _UNSET
    ) -> None:
        """handler 显式上报进度：只续**自己**的租约。

        本进程不再每个 tick 全量续租，避免挂死的 handler 永远显示 running。
        需要长时间执行的任务应在循环里调用 ``scheduler.heartbeat()``；不调用
        也不会被本进程误回收（回收只针对别的 owner），但会被超时兜底。

        fencing（P1 Q1）：handler 内调用自动带当前 attempt 的
        lease token；旧 attempt 迟到的 heartbeat token 不匹配，
        续不了新 attempt 的租约。handler 外显式传 job_id 且无
        token 上下文时退回 lease_owner 条件（同进程 owner 续租）。
        """
        target = job_id if job_id is not None else _CURRENT_JOB_ID.get()
        target = _cancel_job_id_or_none(target)
        if target is None:
            return
        if lease_token is _UNSET and _CURRENT_JOB_ID.get() == target:
            lease_token = _CURRENT_LEASE_TOKEN.get()
        fence_sql, fence_params = self._fence_clause(lease_token)
        lease_seconds = bounded_duration(
            self.lease_seconds, low=0.001) or DEFAULT_LEASE_SECONDS
        lease_until = (self._now_dt() + timedelta(
            seconds=lease_seconds)).isoformat()
        with self._lock:
            self._conn.execute(
                "UPDATE local_jobs SET lease_expires_at = ?, updated_at = ?"
                " WHERE id = ? AND status = 'running' AND lease_owner = ?"
                + fence_sql,
                (
                    lease_until,
                    self._now_dt().isoformat(),
                    target,
                    self.owner,
                    *fence_params,
                ),
            )

    async def heartbeat_async(self, job_id: Optional[int] = None) -> None:
        """与 :meth:`heartbeat` 同义，但 SQLite 写跑在工作线程，不堵事件循环。

        长时间 handler 在事件循环线程上续租时用本方法；同步调用方继续
        用 :meth:`heartbeat`。token 上下文在调用线程先取好再传，
        to_thread 不保证 contextvar 传播口径一致时也不丢 fencing。
        """
        token = (
            _CURRENT_LEASE_TOKEN.get()
            if job_id is None or _CURRENT_JOB_ID.get() == job_id
            else _UNSET
        )
        await asyncio.to_thread(self.heartbeat, job_id, token)

    def _mark_executing(self, job_id: int, lease_token: Any = _UNSET) -> bool:
        """记下「handler 真正开始」的时刻；恢复时据此判断副作用是否可能已发生。

        fencing：返回 False 表示本 attempt 已不是当前 attempt
        （被 cancel 清 token / 被回收后新 attempt claim），调用方
        绝不能再跑 handler——副作用一步都不能发生。
        """
        judged_id = _cancel_job_id_or_none(job_id)
        if judged_id is None:
            return False
        job_id = judged_id
        now = self._now_dt().isoformat()
        fence_sql, fence_params = self._fence_clause(lease_token)
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE local_jobs SET exec_started_at = ?, updated_at = ?"
                " WHERE id = ? AND status = 'running'"
                " AND exec_started_at IS NULL" + fence_sql,
                (now, now, job_id, *fence_params),
            )
        return cursor.rowcount > 0

    # -- consumer loop ----------------------------------------------------

    async def _db_write(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """在工作线程跑一次同步库操作，并跟踪它直到落盘。

        事件循环隔离（Wave 4 P1(a)）的统一入口。关键点：等待者被取消
        时**写本身不取消**——``asyncio.shield`` 把等待与写解耦（直接
        await 写任务的话，取消会沿 ``_fut_waiter`` 链把写任务一并取消，
        写到一半被丢、作业卡在 running）。写任务留在
        ``_inflight_writes`` 里，``run()`` 停机时排空它们再返回，
        ``close()`` 不会撞上半截写。
        """
        task = asyncio.ensure_future(asyncio.to_thread(fn, *args, **kwargs))
        self._inflight_writes.add(task)
        task.add_done_callback(self._inflight_writes.discard)
        return await asyncio.shield(task)

    async def _execute(self, job: Dict[str, Any]) -> None:
        self._active_ids.add(job["id"])
        lease_token = job.get("lease_token")
        lease_ctx = _CURRENT_LEASE_TOKEN.set(lease_token)
        # 登记运行中 task（P1 Q2）：cancel_job 从别的线程也能
        # call_soon_threadsafe 把取消投递到本 task。
        current = asyncio.current_task()
        if current is not None:
            with self._cancel_lock:
                self._running_tasks[int(job["id"])] = (
                    asyncio.get_running_loop(),
                    current,
                )
        token = _CURRENT_JOB_ID.set(job["id"])
        # 终态写（_complete / _fail / _dead_letter）是否已提交：一旦提交，
        # 取消就绝不能再 _release——handler 已跑完，释放会把已完成作业打
        # 回 pending 导致重跑（不可重入作业会重复副作用）。未提交时取消
        # 才释放（handler 可能没跑完，沿用旧口径）。
        terminal: Dict[str, bool] = {"submitted": False}

        async def _terminal(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
            terminal["submitted"] = True
            return await self._db_write(fn, *args, **kwargs)

        deferred = False
        deferred_state: dict[str, bool] = {"deferred": False}
        try:
            # claim 与启动之间已被 cancel：handler 一步都不跑。
            self.raise_if_cancel_requested(job["id"])
            try:
                deferred = await self._execute_inner(
                    job, _terminal, deferred_state)
            except asyncio.CancelledError:
                if self.is_cancel_requested(job["id"]):
                    # 用户取消（P1 Q2）：DB 已是 cancelled、token 已清。
                    # 绝不 _release（会复活成 pending 重跑）、绝不写
                    # 终态；已提交的在途终态写也会被 fencing 拒绝。
                    logger.info(
                        "local job %s cancelled while running; "
                        "handler stopped, status stays cancelled",
                        job["id"],
                    )
                elif deferred_state["deferred"]:
                    # Shutdown cancel abandoned a still-running
                    # worker thread: the watcher owns the release
                    # (and _active_ids) until the thread truly
                    # ends.  Releasing now would let a same-process
                    # restart claim the job and double-run it
                    # concurrently with the abandoned thread (v53).
                    logger.info(
                        "local job %s shutdown-cancelled with worker "
                        "thread still in flight; release deferred",
                        job["id"],
                    )
                elif not terminal["submitted"]:
                    # 停机取消打断了 handler 执行或 _mark_executing：
                    # 同步把 attempt 还回去，作业回 pending 而不是卡
                    # 在 running。停机时循环本就在拆，单行按 id 更新
                    # 不是楔子（楔子是 enqueue COMMIT 与认领扫描）。
                    # fencing：只释放自己这个 attempt。
                    self._release(job["id"], lease_token)
                # 已提交终态写时不释放：在途写由 _db_write 跟踪、run()
                # 停机时排空，终态必落盘（或被 cancel fencing 拒绝）。
                raise
        finally:
            with self._cancel_lock:
                entry = self._running_tasks.get(int(job["id"]))
                if entry is not None and entry[1] is current:
                    del self._running_tasks[int(job["id"])]
                self._cancel_requested.discard(int(job["id"]))
            _CURRENT_LEASE_TOKEN.reset(lease_ctx)
            _CURRENT_JOB_ID.reset(token)
            if not deferred and not deferred_state["deferred"]:
                self._active_ids.discard(job["id"])

    async def _execute_inner(
        self,
        job: Dict[str, Any],
        _terminal: Callable[..., Any],
        deferred_state: dict[str, bool] | None = None,
    ) -> bool:
        # True = timeout fail-write deferred to a watcher that
        # owns _active_ids until the abandoned worker thread
        # truly ends (v52, no concurrent retry double-run).
        handler = self._handlers.get(job["job_name"])
        if handler is None:
            # 未知 handler 是配置错误：直接死信，不静默卡在 pending。
            await _terminal(
                self._dead_letter,
                job,
                f"handler not registered: {job['job_name']}",
                attempts=job["attempts"],
            )
            return False
        # handler 真正开始前先落「执行已开始」标记：崩溃恢复据此判断
        # 副作用是否可能已经发生（默认不可重入的任务不会被重跑）。
        # 库写走工作线程，不堵事件循环（Wave 4 P1(a)）。
        # fencing：标记写带 lease token；写不进去 = 本 attempt 已被
        # cancel / 回收取代，handler 一步都不跑（副作用零发生）。
        marked = await self._db_write(
            self._mark_executing, job["id"], job.get("lease_token")
        )
        if not marked:
            if self.is_cancel_requested(job["id"]):
                raise JobCancelledError(
                    f"local job {job['id']} cancelled before handler start"
                )
            logger.info(
                "local job %s superseded before handler start; "
                "handler not run",
                job["id"],
            )
            return False
        self.raise_if_cancel_requested(job["id"])
        timeout = _judged_job_timeout(job, self.job_timeout_seconds)
        from src.tasks.job_blocking import (
            inflight_futures_for,
            reset_current_job_key,
            set_current_job_key,
        )
        attempt_key = f"{job['id']}:{job.get('lease_token')}"
        key_token = set_current_job_key(attempt_key)
        try:
            result = await asyncio.wait_for(
                handler(**job["payload"]), timeout=timeout
            )
        except asyncio.TimeoutError:
            error = (
                f"TimeoutError: handler exceeded {timeout:g}s "
                "and was cancelled")
            abandoned = inflight_futures_for(attempt_key)
            if abandoned:
                # Cancellation only abandoned the await; the sync
                # worker thread is still running the side effects.
                # Failing now would let the retry run concurrently
                # with it (probe peak 3).  Keep the row running
                # and let a watcher write the fail (retry/dead)
                # only after the thread truly ends.  A hung
                # thread leaves the job honestly running, never
                # double-run; fencing still rejects the late
                # write if the job was cancelled meanwhile.
                watcher = asyncio.ensure_future(
                    self._fail_after_abandoned(job, error, abandoned))
                self._timeout_watchers.add(watcher)
                watcher.add_done_callback(
                    self._timeout_watchers.discard)
                reset_current_job_key(key_token)
                return True
            reset_current_job_key(key_token)
            await _terminal(self._fail, job, error)
        except asyncio.CancelledError:
            abandoned = inflight_futures_for(attempt_key)
            if abandoned:
                # Shutdown/user cancel only abandoned the await;
                # the sync worker thread keeps running.  Defer
                # the release to a watcher (same ownership as the
                # v52 timeout path) so the row stays running and
                # no restart/retry can double-run concurrently.
                from src.tasks.job_blocking import (
                    mark_abandoned_attempt,
                )
                mark_abandoned_attempt(
                    job["id"], job.get("lease_token"))
                watcher = asyncio.ensure_future(
                    self._release_after_abandoned(
                        job, job.get("lease_token"), abandoned))
                self._timeout_watchers.add(watcher)
                watcher.add_done_callback(
                    self._timeout_watchers.discard)
                if deferred_state is not None:
                    deferred_state["deferred"] = True
            reset_current_job_key(key_token)
            # handler 本身被取消：外层按 terminal 标志决定是否释放。
            raise
        except Exception as exc:  # noqa: BLE001 - 失败必须落 retry/dead，不能吞
            reset_current_job_key(key_token)
            await _terminal(
                self._fail, job, f"{type(exc).__name__}: {exc}"
            )
        else:
            # 协作式检查点：handler 吞掉 Task.cancel 跑完时，终态写
            # 前再查一次；即使不查，_complete 的 token fencing 也会
            # 拒绝（cancel 已清 token），状态保持 cancelled。
            reset_current_job_key(key_token)
            self.raise_if_cancel_requested(job["id"])
            await _terminal(
                self._complete, job["id"], result, job.get("lease_token")
            )
        return False

    async def _fail_after_abandoned(
            self, job: Dict[str, Any], error: str,
            abandoned: list) -> None:
        try:
            await asyncio.gather(
                *(asyncio.wrap_future(f) for f in abandoned),
                return_exceptions=True)
            await self._db_write(self._fail, job, error)
        finally:
            self._active_ids.discard(job["id"])

    async def _release_after_abandoned(
            self, job: dict[str, Any], lease_token: Any,
            abandoned: list) -> None:
        try:
            await asyncio.gather(
                *(asyncio.wrap_future(f) for f in abandoned),
                return_exceptions=True)
            # Fencing inside _release: only this attempt, only
            # while still running -- a user-cancelled row stays
            # cancelled, a superseded attempt is untouched.
            await self._db_write(
                self._release, job["id"], lease_token)
            from src.tasks.job_blocking import (
                clear_abandoned_attempt,
            )
            clear_abandoned_attempt(job["id"], lease_token)
        finally:
            self._active_ids.discard(job["id"])

    def _shedding_now(self) -> bool:
        """当前是否处于 shedding（信号函数失败按不 shed 计，不杀排程器）。"""
        fn = self._load_shed_fn
        if fn is None or not callable(fn):
            return False
        try:
            return _tick_flag(fn())
        except Exception:  # noqa: BLE001 - 信号失败不阻断排程
            logger.warning("local scheduler load-shed signal failed", exc_info=True)
            return False

    def _count_due_non_critical(self) -> int:
        """当前到期未领的非关键作业数（shedding 延期计数用；近似口径，
        含可能被同 key running 行挡住的——计数只用于可见性，不作执行依据）。"""
        now = self._now_dt().isoformat()
        placeholders = ",".join("?" for _ in sorted(CRITICAL_SCHEDULER_JOBS))
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*) FROM local_jobs"
                " WHERE status IN ('pending','retry_wait')"
                "   AND run_at <= ?"
                f"   AND job_name NOT IN ({placeholders})",
                (now, *sorted(CRITICAL_SCHEDULER_JOBS)),
            ).fetchone()
        return int(row[0]) if row else 0

    async def _tick(self) -> None:
        # 宿主租约续期先行：已失即抛错停领（run() 收尾释放/排空），
        # 绝不在无租约状态下继续 claim。
        await self._db_write(self._renew_host_lease_if_due)
        self._ticks = _tick_counter(self._ticks) + 1
        # 不再每 tick 全量续租：租约只由 handler 显式 heartbeat() 续。
        # 每 30 个 tick 扫一次**别人**的过期租约（本进程的行不会被回收）。
        # 全部库操作走工作线程，不堵事件循环（Wave 4 P1(a)）。
        if self._ticks % 30 == 0:
            await self._db_write(self.recover_expired_leases)
        try:
            cap = self._concurrency_cap()
        except Exception:  # noqa: BLE001 - garbage cap claims nothing
            cap = 0
        slots = _tick_slots(cap, self._active)
        if slots <= 0:
            return
        # FULLMARKS Phase 2：shedding 时非关键例行作业延期——只认领关键
        # （提醒）作业，其余留在队列里下个 tick 重试；进/出 shed 各记一条
        # WARNING，单 tick 延期数记 DEBUG + 累计计数（stats 可见）。
        shedding = self._shedding_now()
        was_shedding = _tick_flag(self._shedding)
        if shedding and not was_shedding:
            logger.warning(
                "LOCAL SCHEDULER LOAD SHED ON: deferring non-critical jobs "
                "(reminders still run)"
            )
        elif not shedding and was_shedding:
            logger.warning(
                "LOCAL SCHEDULER LOAD SHED OFF (recovered): resuming "
                "non-critical jobs"
            )
        self._shedding = shedding
        only: Optional[frozenset] = CRITICAL_SCHEDULER_JOBS if shedding else None
        if shedding:
            deferred = _tick_counter(
                await self._db_write(self._count_due_non_critical))
            if deferred:
                self._shed_deferred = _tick_counter(
                    self._shed_deferred) + deferred
                logger.debug(
                    "local scheduler load shed: deferred %d non-critical "
                    "job(s) this tick (total deferred %d)",
                    deferred,
                    self._shed_deferred,
                )
        claimed = await self._db_write(
            self._claim_due, slots, only_job_names=only)
        for job in _claimed_rows(claimed, slots):
            task = asyncio.create_task(self._execute(job))
            self._active.add(task)
            task.add_done_callback(self._active.discard)

    async def run(self) -> None:
        """Run until :meth:`stop` is called. Call after registering handlers.

        B-10：先抢 DB 宿主租约才回收/领任务；抢不到（另一宿主在跑）
        抛 :class:`SchedulerHostLeaseBusy`、库错抛 RuntimeError，
        一律 fail-closed 不跑。运行中租约丢失抛
        :class:`SchedulerHostLeaseLost` 停领新任务。退出（正常/异常/
        取消）排空在途写后释放租约。
        """
        if self._running:
            raise SchedulerHostLeaseBusy(
                "本地排程器已在本实例运行，不重复 run()")
        await self._db_write(self._acquire_host_lease)
        self._running = True
        self._stop.clear()
        self._tick_error = None
        # tick 在途跟踪：stop 时等当前 tick 收尾再释放宿主租约，
        # 防 tick 的 claim 落在租约释放之后与新宿主并发领任务
        # （旧串行循环天然无此竞态，触发器化后显式补上）。
        tick_idle = asyncio.Event()
        tick_idle.set()
        try:
            # 启动即回收上一个进程崩溃时留下的 running 行（force：不等
            # 租约）——已持宿主租约，回收的必是死宿主的行。
            # 库操作走工作线程：run() 跑在网关事件循环上，同步回收堵首屏。
            await self._db_write(self.recover_expired_leases, force=True)
            # 纯定时唤醒归 APScheduler（timing_trigger 单出口）：首 tick
            # 立即触发、其后等间隔、max_instances=1+coalesce 不重叠不
            # 积压。触发器启动失败（未装/配置错）上抛 fail-closed，
            # 绝不回落手写循环；tick 抛错经回调登记后在此上抛停领。
            from .timing_trigger import TickTrigger

            def _on_tick_error(exc: BaseException) -> None:
                if self._tick_error is None:
                    self._tick_error = exc
                self._running = False
                self._ready = False
                self._stop.set()

            async def _guarded_tick() -> None:
                tick_idle.clear()
                try:
                    await self._tick()
                finally:
                    tick_idle.set()

            trigger = TickTrigger(
                self.tick_seconds, _guarded_tick, on_error=_on_tick_error)
            self._trigger = trigger
            trigger.start(asyncio.get_running_loop())
            # 就绪点：触发器已启动、首 tick 已排上。此前是启动段
            # （抢租约/回收/触发器判定，冷启动可达秒级），与到期
            # 作业的执行段分开观测——等待方按状态等就绪，不拿
            # 执行预算去覆盖冷启动。
            self._ready = True
            await self._stop.wait()
            if self._tick_error is not None:
                raise self._tick_error
        finally:
            self._running = False
            self._ready = False
            if self._trigger is not None:
                with contextlib.suppress(Exception):
                    self._trigger.shutdown()
                self._trigger = None
            if not tick_idle.is_set():
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(
                        asyncio.shield(tick_idle.wait()), timeout=5.0)
            if self._active:
                for task in list(self._active):
                    task.cancel()
                await asyncio.gather(
                    *list(self._active), return_exceptions=True)
            # 排空在途库写再返回：被取消的 _execute 可能留下一个已
            # 提交、仍在工作线程里落盘的终态写；不等它落盘就
            # close() 会撞上半截写，作业还可能被误读为未完成。
            if self._inflight_writes:
                await asyncio.gather(
                    *list(self._inflight_writes), return_exceptions=True
                )
            if self._timeout_watchers:
                # Bounded drain: a thread finishing during
                # shutdown still gets its fail/retry write; a
                # hung thread must not hang shutdown (the row
                # stays running for restart recovery, v52).
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(
                        asyncio.shield(asyncio.gather(
                            *list(self._timeout_watchers),
                            return_exceptions=True)),
                        timeout=2.0)
            with contextlib.suppress(Exception):
                await self._db_write(self._release_host_lease)

    @property
    def running(self) -> bool:
        """``run()`` 是否已进入主循环。

        托管者（网关）在**别的线程**里启动它，需要一个可观测信号确认
        "协程真的跑起来了"，而不是"提交了任务就当成功"。
        """
        return self._running

    @property
    def ready(self) -> bool:
        """触发器已启动、tick 真正开始（到期作业会被领走）。

        与 ``running`` 的区别：``running`` 在抢到宿主租约时即置位，
        其后还有回收与触发器启动（判定冷启动可达秒级）；``ready``
        只在触发器启动后置位、停机/tick 出错即清。等待「排程器
        上线」应等本信号，不要用固定睡眠或执行预算猜启动时长。
        """
        return self._ready

    def stop(self) -> None:
        self._running = False
        self._ready = False
        self._stop.set()

    # -- inspection / hooks ---------------------------------------------

    def _now_dt(self) -> datetime:
        """Judged clock: tampered/garbage now_fn output reads
        real UTC now instead of crashing every transition."""
        try:
            value = self._now()
        except Exception:  # noqa: BLE001 - judged shape
            return utc_now()
        if type(value) is datetime and 1970 <= value.year <= 2100:
            return value
        return utc_now()

    def now(self) -> datetime:
        """The scheduler's clock (fake-able in tests)."""
        return self._now_dt()

    def audit_event(self, action: str, outcome: str, details: Dict[str, Any]) -> None:
        """Emit an audit event; failure is logged, never propagates.

        Durable state is written **before** this is called (dead letters and
        lease recovery are already committed), so a broken audit sink must not
        roll the transition back or kill the loop.
        """
        judged_action = _sched_label(action) or "local_scheduler.event"
        judged_outcome = _sched_label(outcome) or "unknown"
        from src.common.scheduler_value import judged_payload_dict

        judged_details = judged_payload_dict(details)
        try:
            self._audit_sink(judged_action, judged_outcome,
                             judged_details)
        except Exception:  # noqa: BLE001
            logger.exception(
                "local scheduler audit write failed (action=%s)",
                judged_action)

    _JOB_COLUMNS = (
        "id, job_key, job_name, payload, status, run_at, attempts,"
        " max_attempts, last_error, result, created_at, completed_at,"
        " dead_lettered_at, concurrency_key, timeout_seconds, reentrant,"
        " space_id, priority"
    )

    def _job_from_row(
        self,
        row: Any,
        *,
        now_epoch: float,
        priority_cache: Optional[Dict[Any, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        # scheduler-check-b: stored row judged first; a bad row
        # reads None (list skips it) instead of poisoning the
        # whole table, secret payload keys never ride out.
        fields = _job_fields(row)
        if fields is None:
            return None
        # priority/effective_priority 每行都要走 TS 判定核（多次 IPC）；
        # 同一次 list 里 (priority, created_at, now) 完全相同的行判定
        # 输入逐字相同、结论必然相同，按精确输入去重不改变语义，
        # 避免列 500 行时上千次判定 IPC 把调用方（轮询/界面）堵死。
        cache_key = (repr(row[17])[:64], fields["created_at"],
                     now_epoch)
        cached = priority_cache.get(cache_key) if priority_cache else None
        if cached is None:
            cached = (
                normalize_priority(row[17]) or DEFAULT_PRIORITY,
                effective_priority(
                    row[17], _epoch_of_iso(row[10]), now=now_epoch
                ),
            )
            if priority_cache is not None:
                priority_cache[cache_key] = cached
        fields["priority"] = cached[0]
        fields["effective_priority"] = cached[1]
        return fields

    def get_job(
        self, job_id: int, *, space_id: Any = UNSCOPED
    ) -> Optional[Dict[str, Any]]:
        judged_id = _cancel_job_id_or_none(job_id)
        if judged_id is None:
            return None
        scope_sql, scope_params = _scope_clause(space_id)
        with self._lock:
            row = self._conn.execute(
                f"SELECT {self._JOB_COLUMNS}"
                " FROM local_jobs WHERE id = ?" + scope_sql,
                (judged_id, *scope_params),
            ).fetchone()
        if row is None:
            return None
        return self._job_from_row(
            row, now_epoch=_epoch_of_dt(self._now_dt())
        )

    def list_jobs(
        self,
        status: Optional[str] = None,
        limit: int = 100,
        *,
        space_id: Any = UNSCOPED,
    ) -> List[Dict[str, Any]]:
        """Inspect jobs by status (``None`` = any), newest first.

        单条 SQL 取整行快照（旧实现先查 id 再逐行 get_job：N+1 查询
        且每行多次判定 IPC，轮询方每 2ms 列 500 行会把事件循环与
        排程器锁一起堵死，到期作业反而领不走）。形状/顺序/limit
        与旧实现一致，状态取同一快照只会更一致。
        """
        if status is not None:
            status = _job_status(status, JOB_STATUSES)
            if status is None:
                return []
        scope_sql, scope_params = _scope_clause(space_id)
        where = " WHERE 1=1" + scope_sql
        params: List[Any] = list(scope_params)
        if status is not None:
            where += " AND lower(trim(status)) = ?"
            params.append(status)
        with self._lock:
            rows = self._conn.execute(
                f"SELECT {self._JOB_COLUMNS} FROM local_jobs" + where
                + " ORDER BY id DESC LIMIT ?",
                (*params, _job_limit(limit)),
            ).fetchall()
        now_epoch = _epoch_of_dt(self._now_dt())
        priority_cache: Dict[Any, Any] = {}
        out = []
        for row in rows:
            job = self._job_from_row(
                row, now_epoch=now_epoch,
                priority_cache=priority_cache)
            if job is not None:
                out.append(job)
        return out

    def due_counts(
        self,
        now_iso: Optional[str] = None,
        *,
        space_id: Any = UNSCOPED,
    ) -> Dict[str, int]:
        """到期未领 + 运行中计数（单条 SQL，不整形行、不走判定核）。

        给排空/健康轮询用：轮询方只需要计数时绝不能用 list_jobs
        整形几百行——那会反过来堵住被轮询的排程器本身。
        """
        scope_sql, scope_params = _scope_clause(space_id)
        # Garbage now_iso reads the scheduler clock, never binds
        # a container or counts against a secret-shaped string.
        now = _run_at_iso(now_iso) if now_iso is not None else None
        now = now or self._now_dt().isoformat()
        with self._lock:
            row = self._conn.execute(
                "SELECT"
                " COALESCE(SUM(CASE WHEN lower(trim(status))"
                "   IN ('pending','retry_wait')"
                "   AND run_at <= ? THEN 1 ELSE 0 END), 0),"
                " COALESCE(SUM(CASE WHEN lower(trim(status))"
                "   = 'running' THEN 1 ELSE 0 END), 0)"
                " FROM local_jobs WHERE 1=1" + scope_sql,
                (now, *scope_params),
            ).fetchone()
        return {"due": _sched_count(row[0], cap=10 ** 9),
                "running": _sched_count(row[1], cap=10 ** 9)}

    def list_dead_letters(
        self, limit: int = 100, *, space_id: Any = UNSCOPED
    ) -> List[Dict[str, Any]]:
        return self.list_jobs(DEAD, limit, space_id=space_id)

    def dead_letter_count(self, *, space_id: Any = UNSCOPED) -> int:
        scope_sql, scope_params = _scope_clause(space_id)
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*) FROM local_jobs"
                " WHERE lower(trim(status)) = 'dead'"
                + scope_sql,
                scope_params,
            ).fetchone()
        return _sched_count(row[0], cap=10 ** 9) if row else 0

    def stats(self, *, space_id: Any = UNSCOPED) -> Dict[str, int]:
        scope_sql, scope_params = _scope_clause(space_id)
        with self._lock:
            rows = self._conn.execute(
                "SELECT status, COUNT(*) FROM local_jobs WHERE 1=1"
                + scope_sql
                + " GROUP BY status",
                scope_params,
            ).fetchall()
        return _sched_stats(dict(rows))

    def queue_status(self, *, space_id: Any = UNSCOPED) -> Dict[str, Any]:
        """CAP-18 队列面：活动量/容量/保留容量/优先级分布（Space 收敛）。

        独立方法不混进 stats（既有形状约定，同 shed_status 先例）。
        by_priority 只数活动行（pending/running/retry_wait），
        四档恒全键、零不省略，前端不猜缺失档。
        """
        scope_sql, scope_params = _scope_clause(space_id)
        with self._lock:
            rows = self._conn.execute(
                "SELECT priority, COUNT(*) FROM local_jobs"
                " WHERE status IN ('pending','running','retry_wait')"
                + scope_sql
                + " GROUP BY priority",
                scope_params,
            ).fetchall()
        by_priority = {name: 0 for name in PRIORITIES}
        for priority, count in rows:
            key = normalize_priority(priority) or DEFAULT_PRIORITY
            by_priority[key] += _sched_count(count, cap=10 ** 9)
        return {
            "active": sum(by_priority.values()),
            "max_queue": self._queue_cap(),
            "critical_reserve": _sched_count(
                self.critical_reserve, cap=10 ** 9),
            "by_priority": by_priority,
        }

    def timing_status(self) -> Dict[str, Any]:
        """定时触发健康面（APScheduler 实况；未 run 时如实未运行）。

        单独的方法不混进 stats（既有形状约定）；触发器只唤醒 tick，
        任务真相仍在 local_jobs 账本，本面不另建计数真相。
        """
        if self._trigger is not None:
            return self._trigger.status()
        return {
            "engine": "apscheduler",
            "version": "",
            "running": False,
            "interval_seconds": self.tick_seconds,
            "job_count": 0,
            "next_run_time": None,
        }

    def shed_status(self) -> Dict[str, int]:
        """负载 shedding 可见性（FULLMARKS Phase 2）：延期累计数与当前态。

        单独的方法，不混进 :meth:`stats`——既有调用方（/v1/scheduler/stats
        与断言整 dict 的测试）对 stats 的形状有约定，不加键。
        """
        return {
            "shed_deferred": _sched_count(
                self._shed_deferred, cap=10 ** 9),
            "shedding": 1 if _sched_enabled(self._shedding) else 0,
        }
