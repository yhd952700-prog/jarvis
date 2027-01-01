"""本地排程器注册的作业（单机、按时间点执行）。

边界：这里的作业只跑在**本进程**内，走 `src/tasks/local_scheduler.py`
（SQLite + 指数退避 + 死信）。两个系统周期作业（recovery_scan /
audit_reconciliation，本体在 `src/tasks/system_jobs.py`）也归这里
自续排，LocalScheduler 是唯一周期调度权威（B-09：taskiq 已删）。

当前注册三个真实作业：

* `jarvis.local.heartbeat` —— 周期性心跳，写审计、并把下一次心跳按
  时间 slot 派生 `job_key` 重新入队（同 recovery_scan 先例：重启/
  重试同 slot 去重）；seed 时原子收敛存量重复链为一条，其余标
  cancelled（旧 `start:<now>` seed key 每重启一条新链的毛病已修）。
* `jarvis.reminder.fire` —— 定时提醒到点触发（`src/tasks/reminders.py`），
  通知走托盘气泡/控制台，失败由排程器重试并最终进死信。
* `jarvis.backup.daily` —— 每日自动备份（`src/backup/auto_backup.py`），
  每天本地时间 03:00 跑一次，留最近 7 天；跑完按日期重新入队下一天。
* `jarvis.retention.daily` —— 每日自动清理（R5-24a，
  `src/data_retention.py`），每天本地时间 03:30 按保留期清理对话 /
  知识 / 工作流 / 简报四类过期数据，缺文件跳过；跑完自续排下一天。
* `jarvis.memory.sleep.daily` —— 记忆睡眠整理（V3-V10 前五项之二），
  每天本地时间 03:45 逐 Space 合并近重复/删过期/沉淀偏好决定
  （kernels/memory 唯一权威）；跑完自续排下一天。
* `jarvis.email.poll` —— 邮件规则轮询（`src/ai/email_rules.py`），
  周期拉 Gmail 未读按规则建草稿计划；开关默认关、Google 没接通时
  如实跳过，只按间隔重新入队自己。
* `jarvis.routines.triggers` —— 例程邮件/日历触发轮询
  （`src/tasks/routines.py`），周期检查触发条件并按间隔续排自己。
* `jarvis.bot.patrol` —— Bot 巡检（`src/ai/bot_patrol.py`），周期
  判定停摆并带护栏自动拉起，按间隔续排自己。

  以上三条间隔链与 heartbeat 同口径：slot 派生 `job_key` + seed
  时原子收敛存量重复链为一条（旧 `now+interval` 时刻派生 key 每
  重启多一条链的毛病已修）；区别只在 seed 排下一 slot 起点而非
  立即跑，保留首跑延迟、避免启动突发。
* `jarvis.morning_brief.daily` —— 晨间简报（S3-2 试点 Bot，
  `src/tasks/morning_brief.py`），每天早上把邮箱/日历/热点/今日待办
  只读汇总成一页简报投递到默认聊天会话并按日存档；跑完自续排下一天。
* `jarvis.content_patrol.daily` —— 内容巡检（S3-4 试点 Bot，
  `src/tasks/content_patrol.py`），每天只读巡检内容生产台账与进度，
  异常即报投递到默认聊天会话并按日存档；跑完自续排下一天。
* `jarvis.task_residual.poll` —— 任务统一残留观察证据
  （`src/tasks/task_residual_job.py`），每小时只读对账五项残留并
  落盘观察窗证据（轮转有界）；无观察证据如实标，不伪造零调用。
* `jarvis.dispatch.watchdog` —— Paperclip dispatch 租约 watchdog
  （`src/integrations/paperclip/task_dispatch.py`），周期回收租约
  过期且无心跳的 live claim 并重排 wake；判定/回收归 dispatch
  store 唯一权威，本作业只补定时触发（A heartbeat 续租先行，
  长任务续租中不会被误回收）。
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass as _dataclass
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any, Dict, List, Optional

from src.backup.auto_backup import (
    AUTO_BACKUP_HOUR,
    AutoBackupDeferred,
    run_daily_auto_backup,
)
from src.common.engines import data_dir
from src.common.env_parse import env_interval_seconds
from src.common.interval_value import interval_or_raise
from src.data_retention import prune_all, retention_settings
from src.dual_engine import interval_chain_judgement as _interval_chain
from src.tasks.cost_anomaly_job import (
    COST_ANOMALY_JOB,
    _make_cost_anomaly_handler,
    seed_cost_anomaly,
)
from src.tasks.job_blocking import run_job_blocking
from src.tasks.local_scheduler import LocalScheduler
from src.tasks.reminder_time import daily_job_key, local_timezone, next_local_run
from src.tasks.reminders import (
    REMINDER_DIGEST_JOB,
    REMINDER_FIRE_JOB,
    get_reminder_service,
)
from src.tasks.routines import ROUTINE_FIRE_JOB
from src.tasks.system_jobs import register_system_jobs, seed_system_jobs
from src.tasks.task_residual_job import (
    DEFAULT_TASK_RESIDUAL_SECONDS,
    MIN_TASK_RESIDUAL_SECONDS,
    TASK_RESIDUAL_JOB,
    TASK_RESIDUAL_KEY_PREFIX,
)
from src.upgrade.update_check import register_update_check_job, seed_update_check_job

# 清单（local_job_manifest/optional_job_group_manifest）以字符串名在
# 调用时经模块 globals 解析以下导入函数；显式引用登记，防误删导入。
_STRING_RESOLVED_HANDLERS = (
    _make_cost_anomaly_handler, seed_cost_anomaly,
    register_system_jobs, seed_system_jobs,
    register_update_check_job, seed_update_check_job,
)

AuditSink = Callable[[str, str, Dict[str, Any]], None]

logger = logging.getLogger(__name__)

LOCAL_HEARTBEAT_JOB = "jarvis.local.heartbeat"
HEARTBEAT_KEY_PREFIX = "jarvis.local.heartbeat"
DEFAULT_HEARTBEAT_SECONDS = 300.0
MIN_HEARTBEAT_SECONDS = 10.0

DISPATCH_WATCHDOG_JOB = "jarvis.dispatch.watchdog"
DISPATCH_WATCHDOG_KEY_PREFIX = "jarvis.dispatch.watchdog"
DEFAULT_DISPATCH_WATCHDOG_SECONDS = 300.0
MIN_DISPATCH_WATCHDOG_SECONDS = 60.0

DAILY_BACKUP_JOB = "jarvis.backup.daily"
BACKUP_JOB_KEY_PREFIX = "jarvis.backup.daily"

#: R5-24a 每日自动清理：每天本地时间 03:30 跑一次（避开 03:00 备份）。
RETENTION_JOB = "jarvis.retention.daily"
RETENTION_JOB_KEY_PREFIX = "jarvis.retention.daily"
RETENTION_HOUR = 3
RETENTION_MINUTE = 30

#: 记忆睡眠整理：每天本地时间 03:45（避开 03:00 备份、03:30 清理）。
MEMORY_SLEEP_JOB = "jarvis.memory.sleep.daily"
MEMORY_SLEEP_JOB_KEY_PREFIX = "jarvis.memory.sleep.daily"
MEMORY_SLEEP_HOUR = 3
MEMORY_SLEEP_MINUTE = 45

EMAIL_POLL_JOB = "jarvis.email.poll"
EMAIL_POLL_KEY_PREFIX = "jarvis.email.poll"
DEFAULT_EMAIL_POLL_SECONDS = 900.0
MIN_EMAIL_POLL_SECONDS = 60.0

#: S3-2 例程邮件/日历触发轮询（src/tasks/routines.py 的 poll_*_triggers）。
ROUTINE_TRIGGERS_JOB = "jarvis.routines.triggers"
ROUTINE_TRIGGERS_KEY_PREFIX = "jarvis.routines.triggers"
DEFAULT_ROUTINE_TRIGGERS_SECONDS = 300.0
MIN_ROUTINE_TRIGGERS_SECONDS = 30.0

#: S3-4 Bot 巡检（src/ai/bot_patrol.py：停摆判定 + 带护栏自动拉起）。
BOT_PATROL_JOB = "jarvis.bot.patrol"
BOT_PATROL_KEY_PREFIX = "jarvis.bot.patrol"
DEFAULT_BOT_PATROL_SECONDS = 300.0
MIN_BOT_PATROL_SECONDS = 30.0


# --- interval chain judgement adapter (dual-engine 176A) ---
# Judgement sole authority is the TS core
# sidecar/src/interval-chain-judgement.ts (IPC
# scheduler.interval_chain, global_legacy envelope); the
# former Python judgement below was deleted. This adapter
# only extracts typed facts (epoch/interval numeric facts,
# microsecond facts, probe error presence) in the old
# evaluation order and refills prefixes / datetimes /
# exception text locally. Core unavailable fails closed:
# no slot, key or eligibility verdict is fabricated.
# Narrowing registered: non-standard operands (evil
# objects, subclasses) keep their Python probes locally;
# the TS core selects the error source and verdict.

_EPOCH_NAIVE = datetime(1970, 1, 1)


def _float_fact(value: float) -> dict[str, Any]:
    if value != value:
        return {"kind": "nan"}
    if value == float("inf"):
        return {"kind": "inf"}
    if value == float("-inf"):
        return {"kind": "neg_inf"}
    return {"kind": "float", "value": value}


def _num_fact(value: Any) -> dict[str, Any] | None:
    """Typed numeric fact, or None for a probe operand."""
    kind = type(value)
    if kind is bool:
        return {"kind": "bool", "value": value}
    if kind is int:
        return {"kind": "int", "value": str(value)}
    if kind is float:
        return _float_fact(value)
    if kind is Fraction:
        return {
            "kind": "rational",
            "num": str(value.numerator),
            "den": str(value.denominator),
        }
    if kind is Decimal:
        if value.is_finite():
            num, den = value.as_integer_ratio()
            return {
                "kind": "decimal_rational",
                "num": str(num),
                "den": str(den),
            }
        special = (
            "nan" if value.is_nan()
            else "inf" if value > 0 else "neg_inf"
        )
        return {"kind": "decimal", "special": special}
    return None


def _epoch_from_fact(fact: dict[str, Any]) -> float:
    kind = fact.get("kind")
    if kind == "nan":
        return float("nan")
    if kind == "inf":
        return float("inf")
    if kind == "neg_inf":
        return float("-inf")
    return float(fact["value"])


def _raise_verdict(
    verdict: dict[str, Any],
    sources: dict[str, BaseException],
    *,
    interval: Any = None,
) -> None:
    """Raise the exception the TS verdict selects; returns
    only when the verdict is not an error verdict."""
    action = verdict.get("action")
    if action == "raise":
        source = str(verdict.get("source"))
        exc = sources.get(source)
        if exc is not None:
            raise exc
        raise _interval_chain.IntervalChainContractError(
            f"interval chain probe source missing: {source}"
        )
    if action == "raise_zero_div":
        raise ZeroDivisionError("float floor division by zero")
    if action == "raise_value":
        raise ValueError("cannot convert float NaN to integer")
    if action == "raise_overflow":
        messages = {
            "inf_int": "cannot convert float infinity to integer",
            "int_too_large": "int too large to convert to float",
            "fraction_float_overflow": (
                "integer division result too large for a float"
            ),
        }
        raise OverflowError(
            messages.get(str(verdict.get("message_kind")), "overflow")
        )
    if action == "raise_type":
        messages = {
            "decimal_interval": (
                "unsupported operand type(s) for //: "
                "'float' and 'decimal.Decimal'"
            ),
            "decimal_mul_float": (
                "unsupported operand type(s) for *: "
                "'decimal.Decimal' and 'float'"
            ),
            "float_mul_decimal": (
                "unsupported operand type(s) for *: "
                "'float' and 'decimal.Decimal'"
            ),
            "fraction_mul_decimal": (
                "unsupported operand type(s) for *: "
                "'Fraction' and 'decimal.Decimal'"
            ),
            "decimal_mul_fraction": (
                "unsupported operand type(s) for *: "
                "'decimal.Decimal' and 'Fraction'"
            ),
            "product_decimal": (
                "'decimal.Decimal' object cannot be "
                "interpreted as an integer"
            ),
            "product_fraction": (
                "'Fraction' object cannot be interpreted "
                "as an integer"
            ),
        }
        raise TypeError(
            messages.get(str(verdict.get("message_kind")), "type error")
        )
    if action == "raise_invalid_operation":
        raise InvalidOperation(
            "[<class 'decimal.InvalidOperation'>]"
        )
    if action == "raise_timedelta":
        # Refill the exact platform exception locally.
        timedelta(seconds=interval)
        raise OverflowError("timedelta out of range")
    if action == "raise_slot_start":
        # Constructing the datetime surfaces the exact
        # platform error the old code raised.
        datetime.fromtimestamp(
            _epoch_from_fact(verdict["epoch"]), tz=UTC
        )
        raise OverflowError("timestamp out of range")


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    return _interval_chain.judge(method, params)


def _aware_epoch(now: datetime) -> float:
    aware = now if now.tzinfo is not None else now.replace(
        tzinfo=UTC
    )
    return aware.timestamp()


def _naive_utc(now: datetime) -> datetime:
    return (
        now
        if now.tzinfo is None
        else now.astimezone(UTC).replace(tzinfo=None)
    )


def _naive_us(naive: datetime) -> int:
    delta = naive - _EPOCH_NAIVE
    return (
        (delta.days * 86400 + delta.seconds) * 1000000
        + delta.microseconds
    )


def _chain_interval(value: Any) -> float:
    """Interval-chain cadence judgement (interval-check-b).

    Bare float() crashed on container/garbage payload intervals,
    bool read 1s, and inf/huge parked the chain effectively
    forever while status still read alive. Cap at 31 days: no
    chain here legitimately ticks slower than monthly.
    """
    return interval_or_raise(value, high=86400.0 * 31)


def _check_min_interval(
    interval: float, minimum: float, *, suffix_s: bool
) -> None:
    verdict = _judge(
        "min_gate",
        {
            "interval": _float_fact(interval),
            "minimum": _float_fact(minimum),
            "suffix_s": suffix_s,
        },
    )
    if verdict.get("action") == "raise_value":
        suffix = "s" if verdict.get("suffix_s") else ""
        raise ValueError(
            f"interval_seconds must be >= {verdict['segment']}{suffix}"
        )


def _interval_chain_next(
    now: datetime, key_prefix: str, interval: float
) -> tuple[int, datetime, str]:
    """下一 slot + 起点 + job_key 三次判定批处理（同步）。

    async handler 必须经 run_job_blocking 调用本函数：判定 IPC
    在 sidecar 未起/重启时单次可等约 25s，直调会冻结网关事件
    循环（CA 续命者）。求值序与旧直调逐字一致。
    """
    slot, run_at = _next_interval_slot(now, interval)
    return slot, run_at, interval_job_key(key_prefix, interval, slot)


def _daily_chain(next_run_fn, job_key_fn, now: datetime):
    """每日链 next_run + job_key 两次判定批处理（同步，run_job_blocking 用）。"""
    run_at = next_run_fn(now)
    return run_at, job_key_fn(run_at)


def heartbeat_interval_seconds() -> float:
    """``JARVIS_LOCAL_HEARTBEAT_INTERVAL`` in seconds (default 300, min 10)."""
    return _chain_interval(env_interval_seconds("JARVIS_LOCAL_HEARTBEAT_INTERVAL", DEFAULT_HEARTBEAT_SECONDS, MIN_HEARTBEAT_SECONDS))


def interval_slot(now: datetime, interval_seconds: float) -> int:
    """时间 slot 编号：floor(epoch / interval)，重启不产生新链。

    ``now`` naive 按 UTC 理解（排程器的时钟就是 naive UTC）。
    间隔链（heartbeat / email_poll / routine_triggers / bot_patrol）
    共用这一套 slot 派生，key 只差前缀。判定唯一权威是 TS
    核心（双引擎 176A），本函数只提取事实。
    """
    sources: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    try:
        epoch = _aware_epoch(now)
    except Exception as exc:
        sources["now"] = exc
        params["now_error"] = type(exc).__name__
        epoch = 0.0
    params["epoch"] = _float_fact(epoch)
    fact = _num_fact(interval_seconds)
    probe_result: Any = None
    probe_ok = False
    if fact is None:
        if "now" not in sources:
            try:
                probe_result = epoch // interval_seconds
                probe_ok = True
            except Exception as exc:
                sources["interval"] = exc
                params["interval_error"] = type(exc).__name__
        fact = {"kind": "probe"}
    params["interval"] = fact
    verdict = _judge("slot", params)
    if verdict.get("action") == "raise" and probe_ok:
        return int(probe_result)
    _raise_verdict(verdict, sources)
    return int(verdict["slot"])


def interval_job_key(key_prefix: str, interval_seconds: float, slot: int) -> str:
    """slot 派生 job_key；带 interval 段，配置改间隔后旧 key 不撞新链。

    %g 段与 slot 文本判定在 TS 核心（双引擎 176A）；前缀是
    本地标识符，不进 IPC。
    """
    sources: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    try:
        prefix_text = f"{key_prefix}"
    except Exception as exc:
        sources["prefix"] = exc
        params["prefix_error"] = type(exc).__name__
        prefix_text = ""
    fact = _num_fact(interval_seconds)
    if fact is None or fact["kind"] in ("rational", "decimal_rational", "decimal"):
        if "prefix" not in sources:
            try:
                segment = f"{interval_seconds:g}"
                fact = {"kind": "probe", "segment": segment}
            except Exception as exc:
                sources["interval"] = exc
                params["interval_error"] = type(exc).__name__
                fact = {"kind": "probe"}
        else:
            fact = {"kind": "probe"}
    params["interval"] = fact
    slot_fact = _num_fact(slot)
    slot_deferred = False
    if slot_fact is None or slot_fact["kind"] not in ("int", "bool"):
        # Defer the slot format probe until the TS core has
        # judged the interval segment (old f-string order:
        # an interval format error never reaches the slot).
        slot_fact = {"kind": "probe"}
        slot_deferred = not sources
    params["slot"] = slot_fact
    verdict = _judge("key", params)
    if (
        slot_deferred
        and verdict.get("action") == "raise"
        and verdict.get("source") == "slot"
    ):
        try:
            params["slot"] = {"kind": "probe", "text": f"{slot}"}
        except Exception as exc:
            sources["slot"] = exc
            params["slot_error"] = type(exc).__name__
        verdict = _judge("key", params)
    _raise_verdict(verdict, sources)
    return f"{prefix_text}:{verdict['suffix']}"


def interval_slot_start(slot: int, interval_seconds: float) -> datetime:
    """slot 起点（naive UTC，与排程器存库口径一致）。

    起点 epoch 判定在 TS 核心（双引擎 176A）；datetime
    构造留本地，平台错误原样上抛。
    """
    sources: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    slot_fact = _num_fact(slot)
    interval_fact = _num_fact(interval_seconds)
    probe_result: Any = None
    probe_ok = False
    if slot_fact is None or interval_fact is None:
        try:
            probe_result = datetime.fromtimestamp(
                slot * interval_seconds, tz=UTC
            ).replace(tzinfo=None)
            probe_ok = True
        except Exception as exc:
            role = "slot" if slot_fact is None else "interval"
            sources[role] = exc
            params[f"{role}_error"] = type(exc).__name__
        if slot_fact is None:
            slot_fact = {"kind": "probe"}
        if interval_fact is None:
            interval_fact = {"kind": "probe"}
    params["slot"] = slot_fact
    params["interval"] = interval_fact
    verdict = _judge("slot_start", params)
    if verdict.get("action") == "raise" and probe_ok:
        return probe_result
    _raise_verdict(verdict, sources)
    if "epoch_int" in verdict:
        return datetime.fromtimestamp(
            int(verdict["epoch_int"]), tz=UTC
        ).replace(tzinfo=None)
    return datetime.fromtimestamp(
        _epoch_from_fact(verdict["epoch"]), tz=UTC
    ).replace(tzinfo=None)


def _next_interval_slot(
    now: datetime, interval_seconds: float
) -> tuple[int, datetime]:
    """下一 slot 编号与其起点（严格在未来）。

    非整数间隔（如 33.3）的浮点边界：slot 起点反算可能落回当前
    slot，下一跳 key 会与本行自身去重而断链；故保证严格在未来。
    handler 迟跑/重试时仍指向同一下一 slot，入队去重，不断链不
    双链（旧实现按 ``now + interval`` 派生 key，时刻不同即多链）。
    判定唯一权威是 TS 核心（双引擎 176A）。
    """
    sources: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    naive_now_us = 0
    epoch = 0.0
    naive_now = None
    try:
        naive_now = _naive_utc(now)
        epoch = _aware_epoch(now)
        naive_now_us = _naive_us(naive_now)
    except Exception as exc:
        sources["now"] = exc
        params["now_error"] = type(exc).__name__
    params["epoch"] = _float_fact(epoch)
    params["naive_now_us"] = str(naive_now_us)
    fact = _num_fact(interval_seconds)
    probe_result: Any = None
    probe_ok = False
    if fact is None:
        if "now" not in sources:
            # Non-standard operand: probe the old slot
            # expression; TS selects the error source.
            try:
                probe_result = epoch // interval_seconds
                probe_ok = True
            except Exception as exc:
                sources["interval"] = exc
                params["interval_error"] = type(exc).__name__
                probe_ok = False
        fact = {"kind": "probe"}
    params["interval"] = fact
    verdict = _judge("next_slot", params)
    if verdict.get("action") == "raise" and probe_ok:
        # Evil operand whose floordiv succeeded: finish the
        # old expression locally (registered narrowing).
        slot = int(probe_result) + 1
        run_at = datetime.fromtimestamp(
            slot * interval_seconds, tz=UTC
        ).replace(tzinfo=None)
        while run_at <= naive_now:
            slot += 1
            run_at = datetime.fromtimestamp(
                slot * interval_seconds, tz=UTC
            ).replace(tzinfo=None)
        return slot, run_at
    _raise_verdict(verdict, sources, interval=interval_seconds)
    run_at = datetime.fromtimestamp(
        _epoch_from_fact(verdict["epoch"]), tz=UTC
    ).replace(tzinfo=None)
    return int(verdict["slot"]), run_at


def heartbeat_slot(now: datetime, interval_seconds: float) -> int:
    return interval_slot(now, interval_seconds)


def heartbeat_job_key(interval_seconds: float, slot: int) -> str:
    return interval_job_key(HEARTBEAT_KEY_PREFIX, interval_seconds, slot)


def heartbeat_slot_start(slot: int, interval_seconds: float) -> datetime:
    return interval_slot_start(slot, interval_seconds)


async def local_heartbeat(
    scheduler: LocalScheduler,
    interval_seconds: float | None = None,
    **_: Any,
) -> dict[str, Any]:
    """Audit a heartbeat and chain the next slot deterministically.

    下一跳排到下一个 slot 起点、key 按 slot 派生：本跳迟跑/重试时
    仍指向同一下一 slot，入队去重，不断链不双链（旧实现按
    ``now + interval`` 派生 key，重试时刻不同即多一条链）。
    """
    interval = heartbeat_interval_seconds() if interval_seconds is None else _chain_interval(interval_seconds)
    await run_job_blocking(
        _check_min_interval, interval, MIN_HEARTBEAT_SECONDS,
        suffix_s=False)
    scheduler.audit_event(
        "local_scheduler.heartbeat",
        "success",
        {"interval_seconds": interval, "scheduler_owner": scheduler.owner},
    )
    next_slot, next_run_at, job_key = await run_job_blocking(
        _interval_chain_next, scheduler.now(), HEARTBEAT_KEY_PREFIX,
        interval)
    # 自调度入队走工作线程（Wave 4 P1(a)）：同步 enqueue 的 COMMIT 在
    # 积压库下会堵住网关事件循环。失败时异常照常上抛，由排程器重试/
    # 死信处理（job_key 幂等，重试不会重复排期），不断链。
    await scheduler.enqueue_async(
        LOCAL_HEARTBEAT_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"interval_seconds": interval, "slot": next_slot},
    )
    return {
        "interval_seconds": interval,
        "next_run_at": next_run_at.isoformat(),
        "slot": next_slot,
    }


def _interval_chain_eligible(
    job: dict[str, Any], *, now: datetime, interval: float
) -> bool:
    """存量链是否可保留：payload 间隔与现行配置一致，且下一跳不远于
    ``now + interval``（远未来行多为旧配置/时钟漂移残留，保留会让
    链长时间静默，宁可取消重播）。legacy key（``start:<now>`` /
    时刻派生）只要满足这两条同样可保留，其 handler 下一跳即转
    slot key，链自然迁移。判定唯一权威是 TS 核心（双引擎
    176A）；两段式调用保旧求值序（间隔不一致时不探 run_at）。
    """
    sources: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    payload_interval = 0.0
    try:
        raw = (job.get("payload") or {}).get("interval_seconds")
    except Exception as exc:
        sources["job"] = exc
        params["job_error"] = type(exc).__name__
        raw = None
    if "job" not in sources:
        try:
            payload_interval = float(raw)
        except (TypeError, ValueError):
            params["payload_error"] = True
        except Exception as exc:
            sources["job"] = exc
            params["job_error"] = type(exc).__name__
    params["payload_interval"] = _float_fact(payload_interval)
    fact = _num_fact(interval)
    probe_mismatch: bool | None = None
    if fact is None:
        if not sources and not params.get("payload_error"):
            try:
                probe_mismatch = bool(payload_interval != interval)
            except Exception as exc:
                sources["interval"] = exc
                params["interval_error"] = type(exc).__name__
        fact = {"kind": "probe"}
    params["interval"] = fact
    verdict = _judge("eligible_phase1", params)
    if verdict.get("action") == "raise" and probe_mismatch is not None:
        if probe_mismatch:
            return False
    else:
        _raise_verdict(verdict, sources, interval=interval)
        if verdict.get("eligible") is False:
            return False
    # Phase 2: run_at window, probed only after phase 1 passes.
    sources2: dict[str, BaseException] = {}
    params2: dict[str, Any] = {"interval": fact}
    run_at_us = 0
    now_us = 0
    try:
        run_at = datetime.fromisoformat(str(job.get("run_at")))
    except ValueError:
        params2["run_at_parse_error"] = True
        run_at = None
    except Exception as exc:
        sources2["run_at"] = exc
        params2["run_at_error"] = type(exc).__name__
        run_at = None
    if run_at is not None:
        try:
            run_at_us = _naive_us(_naive_utc(run_at))
        except Exception as exc:
            sources2["run_at"] = exc
            params2["run_at_error"] = type(exc).__name__
    if not sources2 and not params2.get("run_at_parse_error"):
        try:
            now_us = _naive_us(_naive_utc(now))
        except Exception as exc:
            sources2["now"] = exc
            params2["now_error"] = type(exc).__name__
    params2["run_at_us"] = str(run_at_us)
    params2["now_us"] = str(now_us)
    verdict2 = _judge("eligible_phase2", params2)
    _raise_verdict(verdict2, sources2, interval=interval)
    return bool(verdict2["eligible"])


def _seed_interval_chain(
    scheduler: LocalScheduler,
    *,
    job_name: str,
    key_prefix: str,
    interval: float,
    audit_action: str,
    label: str,
    immediate: bool = False,
) -> int:
    """播种一条间隔链并收敛存量重复链，返回保留/播种的那一行 id。

    幂等：已有合格链（见 :func:`_interval_chain_eligible`）时保留
    一条、其余活动行标 cancelled，不再播新行——重启多少次都只剩
    一条链。无合格链时取消全部活动行并播种：``immediate`` 播当前
    slot 立即跑（heartbeat），否则播下一 slot 起点（真实工作链，
    保留首跑延迟、避免启动突发）。只动全局（space_id=NULL）同名
    行，用户/Space 数据不触碰；cancelled 行保留可查，不删任何行。
    收敛+播种在排程器单事务内完成，并发 seed 不产生双链。
    """
    now = scheduler.now()
    sources: dict[str, BaseException] = {}
    params: dict[str, Any] = {"immediate": immediate}
    naive_now_us = 0
    epoch = 0.0
    try:
        if immediate:
            epoch = _aware_epoch(now)
        else:
            naive_now = _naive_utc(now)
            epoch = _aware_epoch(now)
            naive_now_us = _naive_us(naive_now)
    except Exception as exc:
        sources["now"] = exc
        params["now_error"] = type(exc).__name__
    params["epoch"] = _float_fact(epoch)
    params["naive_now_us"] = str(naive_now_us)
    params["interval"] = _num_fact(interval) or {"kind": "probe"}
    verdict = _judge("seed_slot", params)
    _raise_verdict(verdict, sources, interval=interval)
    slot = int(verdict["slot"])
    if verdict.get("seed") == "now":
        seed_run_at = now
    else:
        seed_run_at = datetime.fromtimestamp(
            _epoch_from_fact(verdict["epoch"]), tz=UTC
        ).replace(tzinfo=None)
    result = scheduler.converge_singleton_job(
        job_name,
        seed_job_key=interval_job_key(key_prefix, interval, slot),
        seed_run_at=seed_run_at,
        seed_payload={"interval_seconds": interval, "slot": slot},
        keep_if=lambda job: _interval_chain_eligible(
            job, now=now, interval=interval
        ),
        space_id=None,
        reentrant=True,
    )
    cancelled = result["cancelled_ids"]
    if cancelled:
        logger.warning(
            "%s 链收敛：保留 job %s（seeded=%s），取消重复链 %s",
            label,
            result["job_id"],
            result["seeded"],
            cancelled,
        )
        scheduler.audit_event(
            audit_action,
            "success",
            {
                "kept_job_id": result["job_id"],
                "seeded": result["seeded"],
                "cancelled_job_ids": cancelled,
                "interval_seconds": interval,
                "scheduler_owner": scheduler.owner,
            },
        )
    return int(result["job_id"])


def seed_heartbeat(scheduler: LocalScheduler) -> int:
    """播种心跳链（当前 slot 立即跑）并收敛存量重复链。"""
    return _seed_interval_chain(
        scheduler,
        job_name=LOCAL_HEARTBEAT_JOB,
        key_prefix=HEARTBEAT_KEY_PREFIX,
        interval=heartbeat_interval_seconds(),
        audit_action="local_scheduler.heartbeat_converged",
        label="heartbeat",
        immediate=True,
    )


def seed_email_poll(scheduler: LocalScheduler) -> int:
    """播种邮件轮询链（下一 slot 起点）并收敛存量重复链。"""
    return _seed_interval_chain(
        scheduler,
        job_name=EMAIL_POLL_JOB,
        key_prefix=EMAIL_POLL_KEY_PREFIX,
        interval=email_poll_interval_seconds(),
        audit_action="local_scheduler.email_poll_converged",
        label="email_poll",
    )


def seed_routine_triggers(scheduler: LocalScheduler) -> int:
    """播种例程触发轮询链（下一 slot 起点）并收敛存量重复链。"""
    return _seed_interval_chain(
        scheduler,
        job_name=ROUTINE_TRIGGERS_JOB,
        key_prefix=ROUTINE_TRIGGERS_KEY_PREFIX,
        interval=routine_triggers_interval_seconds(),
        audit_action="local_scheduler.routine_triggers_converged",
        label="routine_triggers",
    )


def seed_bot_patrol(scheduler: LocalScheduler) -> int:
    """播种 Bot 巡检链（下一 slot 起点）并收敛存量重复链。"""
    return _seed_interval_chain(
        scheduler,
        job_name=BOT_PATROL_JOB,
        key_prefix=BOT_PATROL_KEY_PREFIX,
        interval=bot_patrol_interval_seconds(),
        audit_action="local_scheduler.bot_patrol_converged",
        label="bot_patrol",
    )


def seed_task_residual(scheduler: LocalScheduler) -> int:
    """播种残留观察链（下一 slot 起点）并收敛存量重复链。"""
    return _seed_interval_chain(
        scheduler,
        job_name=TASK_RESIDUAL_JOB,
        key_prefix=TASK_RESIDUAL_KEY_PREFIX,
        interval=task_residual_interval_seconds(),
        audit_action="local_scheduler.task_residual_converged",
        label="task_residual",
    )


def seed_dispatch_watchdog(scheduler: LocalScheduler) -> int:
    """播种 dispatch watchdog 链（下一 slot）并收敛存量重复链。"""
    return _seed_interval_chain(
        scheduler,
        job_name=DISPATCH_WATCHDOG_JOB,
        key_prefix=DISPATCH_WATCHDOG_KEY_PREFIX,
        interval=dispatch_watchdog_interval_seconds(),
        audit_action="local_scheduler.dispatch_watchdog_converged",
        label="dispatch_watchdog",
    )


def _next_daily_run(hour: int, minute: int,
                    now: Optional[datetime] = None) -> datetime:
    """下一个本地时间 hour:minute（判定在 TS 核心，双引擎
    177A，与 reminder_time.next_local_hour_run 同一权威）：
    backup/retention/memory_sleep 共用；naive now 按 UTC
    理解（排程器时钟口径），已过点顺延一天。本函数只提取
    事实，local_timezone 探针缝不变。"""
    return next_local_run(hour, minute, now, tz_probe=local_timezone)


def next_daily_backup_run(now: Optional[datetime] = None) -> datetime:
    """下一个本地时间 03:00（aware；入队时排程器转成 naive UTC 存库）。

    ``now`` 只给测试用；生产永远用当前时间算。naive 的 ``now`` 按 UTC
    理解（排程器的时钟就是 naive UTC），不按系统本地时区猜。
    """
    return _next_daily_run(AUTO_BACKUP_HOUR, 0, now)


def _daily_backup_job_key(run_at: datetime) -> str:
    """按目标日期派生的 job_key：种子与自调度用同一个 key，重启后重复
    入队会返回已有的 job id，不会同一天备两次。"""
    return daily_job_key(BACKUP_JOB_KEY_PREFIX, run_at)


async def daily_backup(
    scheduler: LocalScheduler,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次每日自动备份，并按心跳的自调度模式排下一天 03:00。"""
    try:
        meta = await run_job_blocking(run_daily_auto_backup, data_dir())
    except AutoBackupDeferred as exc:
        # 资源让路推迟：不是失败，不进死信；记 deferred 审计并照常
        # 排下一天（S3-1 本机资源让路）。
        logger.warning("每日自动备份被资源管家推迟：%s", exc)
        scheduler.audit_event(
            "local_scheduler.daily_backup",
            "deferred",
            {"reason": type(exc).__name__, "scheduler_owner": scheduler.owner},
        )
        next_run_at, job_key = await run_job_blocking(
            _daily_chain, next_daily_backup_run, _daily_backup_job_key,
            scheduler.now())
        await scheduler.enqueue_async(
            DAILY_BACKUP_JOB,
            run_at=next_run_at,
            job_key=job_key,
            payload={},
        )
        return {"status": "deferred", "next_run_at": next_run_at.isoformat()}
    scheduler.audit_event(
        "local_scheduler.daily_backup",
        "success",
        {"backup_id": meta.backup_id, "scheduler_owner": scheduler.owner},
    )
    # 下一次按排程器的时钟算（不是墙钟）：排程器的 now() 在测试里可 fake，
    # 且正在跑的作业行还是 running 状态 —— 用墙钟会在测试里算回当天
    # 03:00，与当前作业的 job_key 撞车、入队被去重掉。
    next_run_at, job_key = await run_job_blocking(
        _daily_chain, next_daily_backup_run, _daily_backup_job_key,
        scheduler.now())
    await scheduler.enqueue_async(
        DAILY_BACKUP_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={},
    )
    return {"backup_id": meta.backup_id, "next_run_at": next_run_at.isoformat()}


def next_daily_retention_run(now: Optional[datetime] = None) -> datetime:
    """下一个本地时间 03:30（aware；与 next_daily_backup_run 同口径）。

    03:30 刻意避开 03:00 的每日备份：清理与备份不同时抢库。
    """
    return _next_daily_run(RETENTION_HOUR, RETENTION_MINUTE, now)


def _retention_job_key(run_at: datetime) -> str:
    """按目标日期派生的 job_key：种子与自调度用同一个 key，重启后重复
    入队会返回已有的 job id，不会同一天清两次。"""
    return daily_job_key(RETENTION_JOB_KEY_PREFIX, run_at)


async def retention_daily(
    scheduler: LocalScheduler,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次四类自动清理（R5-24a），并按自调度模式排下一天 03:30。

    先排下一天再清理：清理中途失败/崩溃也不丢次日链（备份是跑完再排，
    这里刻意反过来——清理失败靠排程器重试，次日链不能断）。
    """
    next_run_at, job_key = await run_job_blocking(
        _daily_chain, next_daily_retention_run, _retention_job_key,
        scheduler.now())
    await scheduler.enqueue_async(
        RETENTION_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={},
    )
    settings = retention_settings()
    if not settings.get("enabled", True):
        scheduler.audit_event(
            "local_scheduler.retention.daily",
            "skipped",
            {"reason": "disabled", "scheduler_owner": scheduler.owner},
        )
        return {"status": "skipped", "next_run_at": next_run_at.isoformat()}
    try:
        result = await run_job_blocking(prune_all, data_dir(), settings)
    except Exception as exc:  # noqa: BLE001 - 清理失败要进死信，不能静默跳过
        logger.exception("每日自动清理失败：%s", exc)
        scheduler.audit_event(
            "local_scheduler.retention.daily",
            "error",
            {"error": type(exc).__name__, "scheduler_owner": scheduler.owner},
        )
        raise
    scheduler.audit_event(
        "local_scheduler.retention.daily",
        "success",
        {"counts": result, "scheduler_owner": scheduler.owner},
    )
    # 删除证明（后端建议 D 分片 B）：留存清理回执入审计单账本。
    # 单轮上限截断时残留未知，如实分档 residual_unknown，
    # 绝不宣称删净；回执失败不阻断已完成的清理，如实标注。
    proof = None
    proof_error = ""
    try:
        from src.reliability.deletion_proof import issue_deletion_proof

        flat_counts: dict = {}
        capped = False
        max_delete = int(settings.get("max_delete") or 0)
        for category, value in result.items():
            if isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    if isinstance(sub_value, int) and not isinstance(
                            sub_value, bool):
                        flat_counts[f"{category}.{sub_key}"] = sub_value
                        if max_delete and sub_value >= max_delete:
                            capped = True
            elif isinstance(value, int) and not isinstance(value, bool):
                flat_counts[category] = value
        proof = await run_job_blocking(
            issue_deletion_proof,
            source="retention_daily",
            actor=str(scheduler.owner or "system"),
            counts=flat_counts,
            retained={"policy": "retention_settings",
                      "capped_at_max_delete": capped,
                      "note": "未过期数据按保留期保留；过期残留未经"
                              "独立复核，不宣称删净"},
            residual=None,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("retention deletion proof failed", exc_info=True)
        proof_error = type(exc).__name__
    return {**result, "next_run_at": next_run_at.isoformat(),
            "deletion_proof": proof,
            "deletion_proof_error": proof_error}


def next_daily_memory_sleep_run(now: Optional[datetime] = None) -> datetime:
    """下一个本地时间 03:45（避开 03:00 备份与 03:30 保留清理）。"""
    return _next_daily_run(MEMORY_SLEEP_HOUR, MEMORY_SLEEP_MINUTE, now)


def _memory_sleep_job_key(run_at: datetime) -> str:
    return daily_job_key(MEMORY_SLEEP_JOB_KEY_PREFIX, run_at)


def run_memory_sleep_all_spaces() -> Dict[str, Any]:
    """逐 Space 桶睡眠整理（kernels/memory 唯一权威，绝不跨桶合并）。"""
    from src.kernels.memory import get_memory_kernel

    kernel = get_memory_kernel()
    totals = {
        "spaces": 0, "scanned": 0, "expired_removed": 0,
        "merged_clusters": 0, "merged_away": 0,
        "preference_sedimented": 0, "bad_rows_skipped": 0,
    }
    for space_id in kernel.space_ids():
        result = kernel.sleep_consolidate(space_id=space_id)
        totals["spaces"] += 1
        for key in totals:
            if key != "spaces":
                totals[key] += int(result.get(key) or 0)
    return totals


async def memory_sleep_daily(
    scheduler: LocalScheduler,
    **_: Any,
) -> Dict[str, Any]:
    """每夜记忆睡眠整理，并自续排下一天 03:45（先排后跑，失败不断链）。"""
    next_run_at, job_key = await run_job_blocking(
        _daily_chain, next_daily_memory_sleep_run,
        _memory_sleep_job_key, scheduler.now())
    await scheduler.enqueue_async(
        MEMORY_SLEEP_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={},
    )
    try:
        result = await run_job_blocking(run_memory_sleep_all_spaces)
    except Exception as exc:  # noqa: BLE001 - 失败进死信，不能静默
        logger.exception("记忆睡眠整理失败：%s", exc)
        scheduler.audit_event(
            "local_scheduler.memory_sleep.daily",
            "error",
            {"error": type(exc).__name__, "scheduler_owner": scheduler.owner},
        )
        raise
    scheduler.audit_event(
        "local_scheduler.memory_sleep.daily",
        "success",
        {"counts": result, "scheduler_owner": scheduler.owner},
    )
    return {**result, "next_run_at": next_run_at.isoformat()}


def email_poll_interval_seconds() -> float:
    """``JARVIS_EMAIL_POLL_INTERVAL`` in seconds (default 900, min 60)."""
    return _chain_interval(env_interval_seconds("JARVIS_EMAIL_POLL_INTERVAL", DEFAULT_EMAIL_POLL_SECONDS, MIN_EMAIL_POLL_SECONDS))


async def email_poll(
    scheduler: LocalScheduler,
    interval_seconds: float | None = None,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次邮件规则轮询，并按心跳的自调度模式排下一轮。

    开关没开 / Google 没接通时 poll_gmail_once 如实回报原因、本轮不拉
    邮件；无论跑没跑，都按间隔重新入队自己（翻开关不用重启排程器）。
    """
    from src.ai.email_rules import poll_gmail_once

    interval = (
        email_poll_interval_seconds() if interval_seconds is None else _chain_interval(interval_seconds)
    )
    await run_job_blocking(
        _check_min_interval, interval, MIN_EMAIL_POLL_SECONDS,
        suffix_s=True)
    result = await run_job_blocking(poll_gmail_once)
    scheduler.audit_event(
        "local_scheduler.email_poll",
        "success",
        {
            "ran": bool(result.get("ran")),
            "reason": result.get("reason", ""),
            "matched": result.get("matched", 0),
            "scheduler_owner": scheduler.owner,
        },
    )
    next_slot, next_run_at, job_key = await run_job_blocking(
        _interval_chain_next, scheduler.now(), EMAIL_POLL_KEY_PREFIX,
        interval)
    await scheduler.enqueue_async(
        EMAIL_POLL_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"interval_seconds": interval, "slot": next_slot},
    )
    return {**result, "next_run_at": next_run_at.isoformat(), "slot": next_slot}


def bot_patrol_interval_seconds() -> float:
    """``JARVIS_BOT_PATROL_INTERVAL`` in seconds (default 300, min 30)."""
    return _chain_interval(env_interval_seconds("JARVIS_BOT_PATROL_INTERVAL", DEFAULT_BOT_PATROL_SECONDS, MIN_BOT_PATROL_SECONDS))


async def bot_patrol(
    scheduler: LocalScheduler,
    interval_seconds: float | None = None,
    **_: Any,
) -> Dict[str, Any]:
    """跑一轮 Bot 巡检，并按心跳的自调度模式排下一轮（S3-4）。

    巡检大脑在 ``src/ai/bot_patrol.py``：停摆判定、护栏（窗口上限/
    退避/试用期从严）、急停与暂停态绝不拉起、拉起记审计 + 通报。
    本作业只负责按间隔续排自己；巡检本身 best-effort，单轮失败由
    排程器重试口径处理，不静默消失。
    """
    from src.ai.bot_patrol import run_patrol_once

    interval = (
        bot_patrol_interval_seconds()
        if interval_seconds is None else _chain_interval(interval_seconds)
    )
    await run_job_blocking(
        _check_min_interval, interval, MIN_BOT_PATROL_SECONDS,
        suffix_s=True)
    result = await run_patrol_once()
    scheduler.audit_event(
        "local_scheduler.bot_patrol",
        "success",
        {
            "bots_checked": len(result.get("bots") or []),
            "restarted": int(result.get("restarted") or 0),
            "escalated": int(result.get("escalated") or 0),
            "estop_active": bool(result.get("estop_active")),
            "scheduler_owner": scheduler.owner,
        },
    )
    next_slot, next_run_at, job_key = await run_job_blocking(
        _interval_chain_next, scheduler.now(), BOT_PATROL_KEY_PREFIX,
        interval)
    await scheduler.enqueue_async(
        BOT_PATROL_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"interval_seconds": interval, "slot": next_slot},
    )
    return {**result, "next_run_at": next_run_at.isoformat(), "slot": next_slot}


def task_residual_interval_seconds() -> float:
    """``JARVIS_TASK_RESIDUAL_INTERVAL`` in seconds (default 3600, min 300)."""
    return _chain_interval(env_interval_seconds("JARVIS_TASK_RESIDUAL_INTERVAL", DEFAULT_TASK_RESIDUAL_SECONDS, MIN_TASK_RESIDUAL_SECONDS))


async def task_residual_poll(
    scheduler: LocalScheduler,
    interval_seconds: float | None = None,
    **_: Any,
) -> dict[str, Any]:
    """跑一轮残留观察证据产出，并按间隔续排自己。

    先续排下一 slot 再产出：产出失败进重试/死信也不断链（与
    retention_daily 同口径）。报告 consistent=False（有报警或
    无观察证据）不是作业失败；只有生成/落盘异常才标错审计并
    上抛。审计单列 observation present/started_at/total/
    by_kind/error 与 zero_call_evidence——started_at 缺失的
    total=0、或 consistent=True，都不读成零调用。
    """
    from src.tasks.task_residual_job import produce_residual_evidence

    interval = (
        task_residual_interval_seconds()
        if interval_seconds is None else _chain_interval(interval_seconds)
    )
    await run_job_blocking(
        _check_min_interval, interval, MIN_TASK_RESIDUAL_SECONDS,
        suffix_s=True)
    next_slot, next_run_at, job_key = await run_job_blocking(
        _interval_chain_next, scheduler.now(),
        TASK_RESIDUAL_KEY_PREFIX, interval)
    await scheduler.enqueue_async(
        TASK_RESIDUAL_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"interval_seconds": interval, "slot": next_slot},
    )
    try:
        result = await run_job_blocking(
            produce_residual_evidence, scheduler_db=scheduler.db_path)
    except Exception as exc:  # noqa: BLE001 - 标错审计后上抛重试
        scheduler.audit_event(
            "local_scheduler.task_residual",
            "error",
            {"error": type(exc).__name__,
             "scheduler_owner": scheduler.owner},
        )
        raise
    scheduler.audit_event(
        "local_scheduler.task_residual",
        "success",
        {
            "consistent": result["consistent"],
            "alarm_count": result["alarm_count"],
            "observation_present": result["observation_present"],
            "observation_started_at": result["observation_started_at"],
            "observation_total": result["observation_total"],
            "observation_by_kind": result["observation_by_kind"],
            "observation_error": result["observation_error"],
            "zero_call_evidence": result["zero_call_evidence"],
            "evidence_path": result["path"],
            "pruned": result["pruned"],
            "rotation_error": result["rotation_error"],
            "scheduler_owner": scheduler.owner,
        },
    )
    return {**result, "next_run_at": next_run_at.isoformat(),
            "slot": next_slot}


def dispatch_watchdog_interval_seconds() -> float:
    """``JARVIS_DISPATCH_WATCHDOG_INTERVAL`` (default 300, min 60)."""
    return _chain_interval(env_interval_seconds(
        "JARVIS_DISPATCH_WATCHDOG_INTERVAL",
        DEFAULT_DISPATCH_WATCHDOG_SECONDS,
        MIN_DISPATCH_WATCHDOG_SECONDS))


async def dispatch_watchdog_poll(
    scheduler: LocalScheduler,
    interval_seconds: float | None = None,
    **_: Any,
) -> dict[str, Any]:
    """跑一轮 dispatch watchdog 并按间隔续排自己。

    先续排下一 slot 再扫描：扫描失败进重试/死信也不断链。
    回收判定归 TaskDispatchStore.watchdog_scan 唯一权威（租约
    过期且无心跳才回收、wake 重排、重复扫描幂等）；本作业
    只触发 + 审计 expired_count/claim_ids，不造第二判定。
    """
    from src.integrations.paperclip.task_dispatch import (
        get_dispatch_store,
    )

    interval = (
        dispatch_watchdog_interval_seconds()
        if interval_seconds is None else _chain_interval(interval_seconds)
    )
    await run_job_blocking(
        _check_min_interval, interval,
        MIN_DISPATCH_WATCHDOG_SECONDS, suffix_s=True)
    next_slot, next_run_at, job_key = await run_job_blocking(
        _interval_chain_next, scheduler.now(),
        DISPATCH_WATCHDOG_KEY_PREFIX, interval)
    await scheduler.enqueue_async(
        DISPATCH_WATCHDOG_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"interval_seconds": interval, "slot": next_slot},
    )
    try:
        result = await run_job_blocking(
            get_dispatch_store().watchdog_scan)
    except Exception as exc:  # noqa: BLE001 - 标错审计后上抛重试
        scheduler.audit_event(
            "local_scheduler.dispatch_watchdog",
            "error",
            {"error": type(exc).__name__,
             "scheduler_owner": scheduler.owner},
        )
        raise
    scheduler.audit_event(
        "local_scheduler.dispatch_watchdog",
        "success",
        {
            "expired_count": result["expired_count"],
            "expired_claim_ids": [
                e["claim_id"] for e in result["expired"]],
            "scheduler_owner": scheduler.owner,
        },
    )
    return {**result, "next_run_at": next_run_at.isoformat(),
            "slot": next_slot}


def routine_triggers_interval_seconds() -> float:
    """``JARVIS_ROUTINE_TRIGGERS_INTERVAL`` in seconds (default 300, min 30)."""
    return _chain_interval(env_interval_seconds("JARVIS_ROUTINE_TRIGGERS_INTERVAL", DEFAULT_ROUTINE_TRIGGERS_SECONDS, MIN_ROUTINE_TRIGGERS_SECONDS))


async def routine_fire(
    scheduler: LocalScheduler,
    routine_id: str,
    occurrence: float,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次例程定时触发作业，并链下一次到点（能力阶段，宪章决定 ④）。

    执行体在 ``src/tasks/routines.py::fire_scheduled_routine``（认领去重/
    窗口/手动/错过口径都在那）；这里只负责跑完后按新的 ``next_run_at``
    续排下一次。例程已删时断链，不再续排。
    """
    from src.tasks.routines import (
        TRIGGER_SCHEDULE,
        enqueue_routine_fire,
        fire_scheduled_routine,
        get_routine_store,
    )

    store = get_routine_store()
    # 执行时刻取调度器自己的时钟（生产 = utc_now，与 time.time() 同义；
    # 测试 = FakeClock）：fire_scheduled_routine 默认用真实墙钟，测试把
    # FakeClock 钉在窗口内时墙钟仍在窗口外，_fire_one 会判窗口外跳过。
    # 注意调度器时钟是 naive-UTC，先挂 tzinfo 再转时间戳，免得本地时区
    # 把它读偏。
    moment = scheduler.now().replace(tzinfo=timezone.utc).timestamp()
    result = await run_job_blocking(
        fire_scheduled_routine, store, str(routine_id), float(occurrence),
        now=moment,
    )
    routine = store.get_routine(str(routine_id))
    if routine is not None and routine.get("trigger_type") == TRIGGER_SCHEDULE:
        # enqueue_routine_fire 是同步 SQLite 写，走工作线程（Wave 4 P1(a)）；
        # 它内部已吞掉入队失败（返回 None、不阻断），播种会补排。
        await run_job_blocking(enqueue_routine_fire, scheduler, routine)
    return result


def seed_routine_fire_jobs(scheduler: LocalScheduler) -> int:
    """启动播种：为每条启用的定时例程排下一次触发作业（幂等）。

    失败隔离与情报周报同口径：例程库读不到时只记 WARNING，不阻断
    排程器启动；网关建例程/改时间时也会即时排队，播种只是兜底。
    """
    try:
        from src.tasks.routines import enqueue_routine_fire, get_routine_store

        store = get_routine_store()
        count = 0
        for routine in store.list_routines(limit=500):
            if routine.get("trigger_type") != "schedule":
                continue
            if not routine.get("enabled"):
                continue
            if enqueue_routine_fire(scheduler, routine) is not None:
                count += 1
        return count
    except Exception as exc:  # noqa: BLE001 - 播种失败不能拖垮排程器启动
        logger.warning(
            "例程触发作业未播种：%s: %s", type(exc).__name__, exc
        )
        return 0


async def routine_triggers_poll(
    scheduler: LocalScheduler,
    interval_seconds: float | None = None,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次例程邮件/日历触发轮询，并按间隔重新入队自己（S3-2）。

    邮件侧两道开关没开/未接通时 poll_email_triggers 如实回报原因、
    不触发；日历侧走本机 CalendarStore。去重记账在例程库里落盘，
    本作业崩溃重跑不会重复触发。
    """
    from src.tasks.routines import (
        RoutineRunner,
        get_routine_store,
        poll_calendar_triggers,
        poll_email_triggers,
    )

    interval = (
        routine_triggers_interval_seconds()
        if interval_seconds is None else _chain_interval(interval_seconds)
    )
    await run_job_blocking(
        _check_min_interval, interval, MIN_ROUTINE_TRIGGERS_SECONDS,
        suffix_s=False)
    store = get_routine_store()
    runner = RoutineRunner(store)
    email_result = await run_job_blocking(poll_email_triggers, store, runner)
    calendar_result = await run_job_blocking(poll_calendar_triggers, store, runner)
    scheduler.audit_event(
        "local_scheduler.routine_triggers",
        "success",
        {
            "email_ran": bool(email_result.get("ran")),
            "email_reason": email_result.get("reason", ""),
            "email_fired": len(email_result.get("fired") or []),
            "calendar_fired": len(calendar_result.get("fired") or []),
            "scheduler_owner": scheduler.owner,
        },
    )
    next_slot, next_run_at, job_key = await run_job_blocking(
        _interval_chain_next, scheduler.now(),
        ROUTINE_TRIGGERS_KEY_PREFIX, interval)
    await scheduler.enqueue_async(
        ROUTINE_TRIGGERS_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"interval_seconds": interval, "slot": next_slot},
    )
    return {
        "email": email_result,
        "calendar": calendar_result,
        "next_run_at": next_run_at.isoformat(),
        "slot": next_slot,
    }


# ---------------------------------------------------------------------------
# 启动清单（治理 B-10）：核心作业与可选作业组的单一 registry。
# 注册顺序 = 清单顺序；播种顺序 = seed_order（与历史 seed_local_jobs
# 逐项一致）；可选组 register/seed 阶段如实登记（system 注册在
# register 阶段、播种在 seed 阶段尾；update_check 播种在 seed 后；
# intel/morning/content/daily 注册+播种合一且失败隔离）。
# 新增周期作业只改清单一行，禁止在 register/seed/build 里再散写。
# ---------------------------------------------------------------------------

@_dataclass(frozen=True)
class LocalJobSpec:
    name: str
    handler_factory: str  # 本模块 _make_* 函数名（调用时解析）
    reentrant: bool
    seed: Optional[str] = None  # 本模块 seed 函数名；None = 不播种
    seed_order: int = 0  # seed_local_jobs 内的播种顺序（0 = 不播种）
    seed_returns_id: bool = True  # False = 播种结果不进返回列表
    needs_reminder_service: bool = False


def local_job_manifest() -> tuple:
    """核心作业清单（注册顺序即此顺序，口径与收敛前逐项相同）。

    reentrant 理由：heartbeat/提醒/摘要/备份/清理/邮件轮询/例程
    触发/Bot 巡检均幂等或有业务层去重标记，崩溃后可重跑；
    routine_fire 默认不可重入——动作可能已发聊天，崩溃后不重发，
    进死信。
    """
    return (
        LocalJobSpec(LOCAL_HEARTBEAT_JOB, "_make_heartbeat_handler",
                     True, "seed_heartbeat", 1),
        LocalJobSpec(REMINDER_FIRE_JOB, "_make_reminder_handler",
                     True, needs_reminder_service=True),
        LocalJobSpec(REMINDER_DIGEST_JOB,
                     "_make_reminder_digest_handler", True,
                     needs_reminder_service=True),
        LocalJobSpec(DAILY_BACKUP_JOB, "_make_daily_backup_handler",
                     True, "_seed_daily_backup", 2),
        LocalJobSpec(RETENTION_JOB, "_make_retention_handler",
                     True, "_seed_retention", 3),
        LocalJobSpec(MEMORY_SLEEP_JOB, "_make_memory_sleep_handler",
                     True, "_seed_memory_sleep", 8),
        LocalJobSpec(EMAIL_POLL_JOB, "_make_email_poll_handler",
                     True, "seed_email_poll", 4),
        LocalJobSpec(ROUTINE_TRIGGERS_JOB,
                     "_make_routine_triggers_handler", True,
                     "seed_routine_triggers", 5),
        LocalJobSpec(ROUTINE_FIRE_JOB, "_make_routine_fire_handler",
                     False, "seed_routine_fire_jobs", 7,
                     seed_returns_id=False),
        LocalJobSpec(BOT_PATROL_JOB, "_make_bot_patrol_handler",
                     True, "seed_bot_patrol", 6),
        # CAP-18 成本异常每日扫描：判定/暂停归既有唯一权威，
        # 本作业只补周期触发（低优先级，见 cost_anomaly_job）。
        LocalJobSpec(COST_ANOMALY_JOB, "_make_cost_anomaly_handler",
                     True, "seed_cost_anomaly", 9),
        # 任务统一残留观察证据：每小时只读对账落盘，删旧门观察窗
        # 靠它积累实盘（residual_report 此前生产零调用）。
        LocalJobSpec(TASK_RESIDUAL_JOB, "_make_task_residual_handler",
                     True, "seed_task_residual", 10),
        # Paperclip B：dispatch 租约 watchdog 定时回收（A heartbeat
        # 续租已先行，长任务不误回收）。
        LocalJobSpec(DISPATCH_WATCHDOG_JOB,
                     "_make_dispatch_watchdog_handler",
                     True, "seed_dispatch_watchdog", 11),
    )


@_dataclass(frozen=True)
class OptionalJobGroupSpec:
    key: str
    register: str  # 本模块函数名（调用时解析）
    # seed 阶段：combined=注册函数内已播种；seed_local_tail=
    # seed_local_jobs 尾部播种；after_seed=build 在 seed 后播种。
    seed_phase: str
    seed: Optional[str] = None


def optional_job_group_manifest() -> tuple:
    """可选/系统作业组清单（注册顺序即此顺序）。"""
    return (
        # 系统周期作业：recovery_scan slot
        # 自续排 + audit_reconciliation 每日 03:30 UTC。
        OptionalJobGroupSpec("system_jobs", "register_system_jobs",
                             "seed_local_tail", "seed_system_jobs"),
        # 每周自动检查更新：只提示新版本，绝不自动安装。
        OptionalJobGroupSpec("update_check", "register_update_check_job",
                             "after_seed", "seed_update_check_job"),
        OptionalJobGroupSpec("intel_weekly", "_register_intel_weekly_jobs",
                             "combined"),
        OptionalJobGroupSpec("morning_brief",
                             "_register_morning_brief_jobs", "combined"),
        OptionalJobGroupSpec("content_patrol",
                             "_register_content_patrol_jobs", "combined"),
        OptionalJobGroupSpec("daily_summary",
                             "_register_daily_summary_jobs", "combined"),
    )


def _seed_daily(scheduler: LocalScheduler, job: str, next_run, job_key) -> int:
    """每日作业播种唯一判定（backend-five23）：backup/retention/
    memory_sleep 此前逐字复制 next_run+enqueue+job_key，重启重复
    入队靠 job_key 返回已有 id。next_run/job_key 在调用点按模块
    全局解析（测试 patch 缝不变）。"""
    run_at = next_run(scheduler.now())
    return scheduler.enqueue(
        job, run_at=run_at, job_key=job_key(run_at), payload={})


def _seed_daily_backup(scheduler: LocalScheduler) -> int:
    """每日自动备份播种：首启排到下一个本地时间 03:00。"""
    return _seed_daily(
        scheduler, DAILY_BACKUP_JOB,
        next_daily_backup_run, _daily_backup_job_key)


def _seed_retention(scheduler: LocalScheduler) -> int:
    """每日自动清理播种：首启排到下一个本地时间 03:30。"""
    return _seed_daily(
        scheduler, RETENTION_JOB,
        next_daily_retention_run, _retention_job_key)


def _seed_memory_sleep(scheduler: LocalScheduler) -> int:
    """记忆睡眠整理播种：首启排到下一个本地时间 03:45。"""
    return _seed_daily(
        scheduler, MEMORY_SLEEP_JOB,
        next_daily_memory_sleep_run, _memory_sleep_job_key)


def register_local_jobs(
    scheduler: LocalScheduler, *, reminder_service=None
) -> List[str]:
    """Register every local job handler; idempotent.

    由启动清单驱动（local_job_manifest +
    optional_job_group_manifest，B-10）；顺序与收敛前逐项相同：
    核心作业 → system 组 → 死信回调 → update/intel/morning/
    content/daily 组。

    ``reminder_service`` is only for tests: production resolves the
    process-wide service lazily so the scheduler process and the AI
    tool share one store (same SQLite database).
    """
    for spec in local_job_manifest():
        factory = globals()[spec.handler_factory]
        handler = (factory(scheduler, reminder_service)
                   if spec.needs_reminder_service
                   else factory(scheduler))
        scheduler.register(spec.name, handler, reentrant=spec.reentrant)
    groups = optional_job_group_manifest()
    # system 组在死信回调之前注册（历史顺序）。
    for group in groups:
        if group.key == "system_jobs":
            globals()[group.register](scheduler)

    # 重试耗尽的提醒不能静默消失：排程器死信时回调提醒服务记 missed + 摘要。
    def _on_dead_letter(info: Dict[str, Any]) -> None:
        if info.get("job_name") in (REMINDER_FIRE_JOB, REMINDER_DIGEST_JOB):
            try:
                svc = reminder_service or get_reminder_service(scheduler=scheduler)
                svc.handle_dead_letter(info)
            except Exception:  # noqa: BLE001 - 死信已落盘，回调失败只记录
                logger.exception(
                    "reminder dead-letter hook failed (job_id=%s)", info.get("id")
                )
            return
        # 能力阶段：例程触发作业死信同样不能静默消失——往聊天里说一句。
        if info.get("job_name") == ROUTINE_FIRE_JOB:
            try:
                from src.tasks.routines import get_routine_store, notify_chat

                payload = info.get("payload") or {}
                routine = get_routine_store().get_routine(
                    str(payload.get("routine_id") or "")
                )
                name = (routine or {}).get("name") or str(
                    payload.get("routine_id") or "例程"
                )
                notify_chat(
                    f"例程「{name}」定时触发重试 3 次都没跑成，已进死信："
                    f"{info.get('last_error') or ''}。去例程页看运行记录。"
                )
            except Exception:  # noqa: BLE001 - 死信已落盘，回调失败只记录
                logger.exception(
                    "routine dead-letter hook failed (job_id=%s)", info.get("id")
                )
            return

    scheduler.on_dead_letter(_on_dead_letter)
    for group in groups:
        if group.key != "system_jobs":
            globals()[group.register](scheduler)
    return scheduler.registered_jobs()


def _register_intel_weekly_jobs(scheduler: LocalScheduler) -> bool:
    """注册并预约情报周报；情报模块缺失/导入失败不能拖垮 worker 启动。

    失败只记一条 WARNING 并继续（不循环重试，避免启动时刷日志）。
    """
    try:
        from src.intel.scheduling import register_weekly_jobs, seed_weekly_jobs
    except Exception as exc:  # noqa: BLE001 - 可选模块，任何导入失败都不该阻断启动
        logger.warning(
            "情报周报未注册：无法导入 src.intel.scheduling（%s: %s）。"
            "本次启动继续，不做重试。",
            type(exc).__name__,
            exc,
        )
        return False
    try:
        register_weekly_jobs(scheduler)
        seed_weekly_jobs(scheduler)
    except Exception as exc:  # noqa: BLE001 - 注册失败同样不能阻断启动
        logger.warning(
            "情报周报未注册：注册/预约失败（%s: %s）。本次启动继续，不做重试。",
            type(exc).__name__,
            exc,
        )
        return False
    return True


def _register_morning_brief_jobs(scheduler: LocalScheduler) -> bool:
    """注册并预约晨间简报（S3-2 试点 Bot）；与情报周报同一失败隔离口径：
    模块缺失/导入失败不能拖垮 worker 启动，失败只记一条 WARNING。"""
    try:
        from src.tasks.morning_brief import (
            register_morning_brief_jobs,
            seed_morning_brief_jobs,
        )
    except Exception as exc:  # noqa: BLE001 - 可选模块，任何导入失败都不该阻断启动
        logger.warning(
            "晨间简报未注册：无法导入 src.tasks.morning_brief（%s: %s）。"
            "本次启动继续，不做重试。",
            type(exc).__name__,
            exc,
        )
        return False
    try:
        register_morning_brief_jobs(scheduler)
        seed_morning_brief_jobs(scheduler)
    except Exception as exc:  # noqa: BLE001 - 注册失败同样不能阻断启动
        logger.warning(
            "晨间简报未注册：注册/预约失败（%s: %s）。本次启动继续，不做重试。",
            type(exc).__name__,
            exc,
        )
        return False
    return True


def _register_content_patrol_jobs(scheduler: LocalScheduler) -> bool:
    """注册并预约内容巡检（S3-4 试点 Bot）；与晨间简报同一失败隔离口径：
    模块缺失/导入失败不能拖垮 worker 启动，失败只记一条 WARNING。"""
    try:
        from src.tasks.content_patrol import (
            register_content_patrol_jobs,
            seed_content_patrol_jobs,
        )
    except Exception as exc:  # noqa: BLE001 - 可选模块，任何导入失败都不该阻断启动
        logger.warning(
            "内容巡检未注册：无法导入 src.tasks.content_patrol（%s: %s）。"
            "本次启动继续，不做重试。",
            type(exc).__name__,
            exc,
        )
        return False
    try:
        register_content_patrol_jobs(scheduler)
        seed_content_patrol_jobs(scheduler)
    except Exception as exc:  # noqa: BLE001 - 注册失败同样不能阻断启动
        logger.warning(
            "内容巡检未注册：注册/预约失败（%s: %s）。本次启动继续，不做重试。",
            type(exc).__name__,
            exc,
        )
        return False
    return True


def _register_daily_summary_jobs(scheduler: LocalScheduler) -> bool:
    """Register + seed the S3-4 daily activity summary; failure-isolated
    exactly like the morning brief (import/registration failure must
    never break worker startup)."""
    try:
        from src.tasks.daily_summary import (
            register_daily_summary_jobs,
            seed_daily_summary_jobs,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("daily summary not registered: import failed (%s: %s)", type(exc).__name__, exc)
        return False
    try:
        register_daily_summary_jobs(scheduler)
        seed_daily_summary_jobs(scheduler)
    except Exception as exc:  # noqa: BLE001
        logger.warning("daily summary not registered: register/seed failed (%s: %s)", type(exc).__name__, exc)
        return False
    return True


def build_local_scheduler(audit_sink: Optional[AuditSink] = None) -> LocalScheduler:
    """Configured local scheduler: handlers registered, first heartbeat queued.

    Used by `jarvis-worker` and `jarvis-scheduler` entrypoints. Only **one**
    process may run it against a given database（文件锁 + B-10 DB 宿主
    租约双互斥）；supervisor disables it on the 2-process worker group
    and enables it on the single-instance scheduler.
    """
    scheduler = LocalScheduler(audit_sink=audit_sink)
    register_local_jobs(scheduler)
    seed_local_jobs(scheduler)
    for group in optional_job_group_manifest():
        if group.seed_phase == "after_seed" and group.seed:
            globals()[group.seed](scheduler)
    return scheduler


def seed_local_jobs(scheduler: LocalScheduler) -> List[int]:
    """Seed every local chain (idempotent across restarts).

    由清单 seed_order 驱动（B-10，顺序与收敛前逐项一致）：
    间隔链（心跳/邮件轮询/例程触发/Bot 巡检）走各自 seed 函数：
    slot key 幂等 + 存量重复链收敛，重启多次每条链只剩一行。
    尾部播种 system 组。
    """
    ids: List[int] = []
    specs = sorted(
        (s for s in local_job_manifest() if s.seed),
        key=lambda s: s.seed_order)
    for spec in specs:
        result = globals()[spec.seed](scheduler)
        if spec.seed_returns_id:
            ids.append(result)
    for group in optional_job_group_manifest():
        if group.seed_phase == "seed_local_tail" and group.seed:
            ids.extend(globals()[group.seed](scheduler))
    return ids


def _make_heartbeat_handler(scheduler: LocalScheduler):
    async def handler(interval_seconds: float | None = None, **_: Any) -> Dict[str, Any]:
        return await local_heartbeat(scheduler, interval_seconds)

    return handler


def _make_daily_backup_handler(scheduler: LocalScheduler):
    async def handler(**payload: Any) -> Dict[str, Any]:
        return await daily_backup(scheduler, **payload)

    return handler


def _make_retention_handler(scheduler: LocalScheduler):
    async def handler(**payload: Any) -> Dict[str, Any]:
        return await retention_daily(scheduler, **payload)

    return handler


def _make_memory_sleep_handler(scheduler: LocalScheduler):
    async def handler(**payload: Any) -> Dict[str, Any]:
        return await memory_sleep_daily(scheduler, **payload)

    return handler


def _make_email_poll_handler(scheduler: LocalScheduler):
    async def handler(interval_seconds: float | None = None, **_: Any) -> Dict[str, Any]:
        return await email_poll(scheduler, interval_seconds)

    return handler


def _make_routine_triggers_handler(scheduler: LocalScheduler):
    async def handler(interval_seconds: float | None = None, **_: Any) -> Dict[str, Any]:
        return await routine_triggers_poll(scheduler, interval_seconds)

    return handler


def _make_bot_patrol_handler(scheduler: LocalScheduler):
    async def handler(interval_seconds: float | None = None, **_: Any) -> Dict[str, Any]:
        return await bot_patrol(scheduler, interval_seconds)

    return handler


def _make_task_residual_handler(scheduler: LocalScheduler):
    async def handler(interval_seconds: float | None = None, **_: Any) -> dict[str, Any]:
        return await task_residual_poll(scheduler, interval_seconds)

    return handler


def _make_dispatch_watchdog_handler(scheduler: LocalScheduler):
    async def handler(interval_seconds: float | None = None,
                      **_: Any) -> dict[str, Any]:
        return await dispatch_watchdog_poll(scheduler, interval_seconds)

    return handler


def _make_routine_fire_handler(scheduler: LocalScheduler):
    async def handler(routine_id: str, occurrence: float, **_: Any) -> Dict[str, Any]:
        return await routine_fire(scheduler, routine_id, occurrence)

    return handler


def _make_reminder_handler(scheduler: LocalScheduler, service=None):
    async def handler(**payload: Any) -> Dict[str, Any]:
        svc = service or get_reminder_service(scheduler=scheduler)
        # 通知会阻塞（PowerShell 气泡/文件写入），放线程池执行，别卡住 tick 循环。
        return await run_job_blocking(svc.handle_fire, payload)

    return handler


def _make_reminder_digest_handler(scheduler: LocalScheduler, service=None):
    async def handler(**payload: Any) -> Dict[str, Any]:
        svc = service or get_reminder_service(scheduler=scheduler)
        return await run_job_blocking(svc.handle_digest, payload)

    return handler
