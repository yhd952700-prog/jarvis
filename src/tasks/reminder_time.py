"""中文自然语言 → 提醒时间解析（TS 唯一权威适配）。

判定唯一权威是双引擎 TS 核心 ``sidecar/src/reminder-time.ts``
（Rakazo schedule 判定形态，Apache-2.0 @1cf4ae3；墙钟换算复用
``sidecar/src/routines-schedule.ts`` 的
``wallTime``/``instantOfWallTime``）：相对延迟、每天/每周重复、
绝对日期、相对日、星期前缀、时段词、中文数字、提前量、标题
提取与反问文案都在 TS 核心，本模块不再自带任何判定（原 Python
语法判定已删）。设计原则不变：**能算的算，算不准的一律反问**
（:class:`NeedsClarification`），不猜一个最接近的时间。

时区
----
仓库内部统一存 naive UTC（见 ``src/_time.py``）。用户说的"十点"
是**本地**十点：本模块只做形状/接缝——把 ``tz`` 解析成 IANA 名
或固定偏移、把 ``now`` 换成 epoch 微秒传给 TS 核心，判定与
墙钟换算都在核心。本地时区优先级：``JARVIS_TIMEZONE_OFFSET_HOURS``
→ ``TZ``（IANA 名）→ 系统时区 → UTC，不硬编码上海作默认
（走查 F14）。DST gap 偏差登记：春令跳时空档内的墙钟时刻在 TS
核心落 gap 末端（routines 先例），Python ZoneInfo fold=0 原为
跳时前偏移（至多差 gap 长度）；秋令重复时刻两边同为第一次。

Space：创建传已校验 space_id、更新传提醒现 space_id；未绑
（聊天工具/教导流/服务调用）走 global_legacy 桶（不授予任何
权限），payload 跨 Space 认领由 TS 核心拒绝。核心不可用
fail-closed 503，绝不回落本地判定、不伪造时间。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from typing import Any

from src._time import utc_now

WEEKDAY_NAMES = "一二三四五六日"


class NeedsClarification(ValueError):
    """时间无法唯一确定时抛出；``question`` 直接问回用户。"""

    def __init__(self, question: str) -> None:
        super().__init__(question)
        self.question = question


class ReminderTimeUnavailable(RuntimeError):
    """TS 提醒时间核心不可用（fail-closed 503，不伪造时间）。"""

    status_code = 503
    code = "reminder_time_unavailable"


@dataclass(frozen=True)
class ReminderSpec:
    """解析结果（绝对时间用 naive UTC，重复规则里的时分用本地时间）。"""

    title: str
    run_at: datetime
    repeat_kind: str  # once / daily / weekly
    weekday: int | None = None  # 0=周一
    hour: int | None = None
    minute: int | None = None
    time_text: str = ""
    source_text: str = ""
    # 提前量（分钟）：响铃时刻 = run_at - lead_minutes。事件时刻仍是
    # run_at（标题/展示按它），只有排程 job 提前。0 = 到点才响。
    lead_minutes: int = 0


def local_timezone() -> tzinfo:
    """本地时区（优先 IANA ``ZoneInfo``，其次固定偏移，最后系统时区）。

    ``JARVIS_TIMEZONE_OFFSET_HOURS`` 是**固定偏移**，不随夏令时变化，主要
    给测试/无 tzdata 环境用；需要 DST 语义请设 ``TZ`` 为 IANA 时区名。

    注意：这里**不**再硬编码某个城市作默认——以前默认 ``Asia/Shanghai``
    会让身在别处的用户（例如 Hughes 在 America/Tijuana）说的“明天早上
    8 点”被读成上海时间、提前 16 小时响（走查 F14）。没显式设置时就用
    本机系统时区（安装版就是用户电脑的时区），再退回 UTC。
    """
    from zoneinfo import ZoneInfo

    raw = os.environ.get("JARVIS_TIMEZONE_OFFSET_HOURS")
    if raw:
        try:
            return timezone(timedelta(hours=float(raw)))
        except ValueError as exc:
            raise ValueError(
                "JARVIS_TIMEZONE_OFFSET_HOURS must be a number, "
                f"got {raw!r}"
            ) from exc
    name = (os.environ.get("TZ") or "").strip()
    if name:
        try:
            return ZoneInfo(name)
        except Exception:  # noqa: BLE001 - 缺 tzdata / 非法 TZ 时退回系统时区
            pass
    tz = datetime.now().astimezone().tzinfo
    return tz or UTC


def warm_reminder_core() -> None:
    """预热 TS 核心（冷启动不吃短延迟）。

    真时钟创建「2秒后」类提醒时，调用方先预热再取 now，否则
    sidecar 冷启动耗时会把 run_at 吃到过去、提醒立即响。核心
    不可用与 parse 同口径 fail-closed 503。
    """
    from src.dual_engine.computer import (
        ComputerContractError,
        ensure_default_supervisor,
    )

    try:
        ensure_default_supervisor()
    except ComputerContractError as exc:
        raise ReminderTimeUnavailable(
            f"提醒时间核心不可用，无法解析提醒时间（fail-closed）：{exc}"
        ) from exc


def _zone_spec(zone: tzinfo, now_utc: datetime) -> dict[str, Any]:
    """tzinfo → 核心的 zone 描述（形状转换，不含判定）。

    ZoneInfo 传 IANA 名（DST 规则在 TS 核心按名解析）；固定偏移
    （含系统时区快照）传偏移分钟。无 key 的其它 tzinfo 按 now
    时刻的偏移传——与它在 Python 里对未来时刻的偏移可能不同，
    这类 tzinfo 本仓不产生（local_timezone 只产 ZoneInfo/固定
    偏移，账号时区同理）。
    """
    key = getattr(zone, "key", None)
    if isinstance(key, str) and key:
        return {"kind": "iana", "name": key}
    offset = now_utc.replace(tzinfo=UTC).astimezone(zone).utcoffset()
    minutes = (offset or timedelta(0)).total_seconds() / 60.0
    return {"kind": "offset", "offset_minutes": minutes}


def parse_reminder(
    text: str,
    now: datetime | None = None,
    *,
    tz: tzinfo | None = None,
    space_id: Any = None,
    client: Any = None,
) -> ReminderSpec:
    """把一句中文提醒解析成 :class:`ReminderSpec`（判定在 TS 核心）。

    Raises:
        NeedsClarification: 时间无法唯一确定（缺时刻 / 日期含糊 /
            口语模糊），question 直接问回用户。
        ReminderTimeUnavailable: TS 核心不可用（503，fail-closed）。
    """
    from src.dual_engine.computer import ComputerContractError
    from src.dual_engine.reminder_time import (
        ReminderTimeRefusalError,
        default_client,
        envelope_space_id,
    )

    now_value = now if now is not None else utc_now()
    if now_value.tzinfo is not None:
        now_utc = now_value.astimezone(UTC).replace(tzinfo=None)
    else:
        now_utc = now_value
    zone = tz or local_timezone()
    epoch = datetime(1970, 1, 1)
    delta = now_utc - epoch
    now_epoch_us = (
        (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds
    )

    core = client if client is not None else default_client()
    try:
        outcome = core.call(
            "parse_reminder",
            envelope_space_id(space_id),
            {
                "text": text if isinstance(text, str) else "",
                "now_epoch_us": now_epoch_us,
                "zone": _zone_spec(zone, now_utc),
            },
        )
    except ReminderTimeRefusalError as exc:
        if exc.reason == "needs_clarification":
            raise NeedsClarification(str(exc)) from exc
        if exc.reason == "invalid_number":
            # 原 Python _cn_int 对「十十点」类病句抛 KeyError，逐字保留。
            raise KeyError(str(exc)) from exc
        raise ReminderTimeUnavailable(
            f"提醒时间核心拒绝（fail-closed）：{exc.reason}: {exc}"
        ) from exc
    except ComputerContractError as exc:
        raise ReminderTimeUnavailable(
            f"提醒时间核心不可用，无法解析提醒时间（fail-closed）：{exc}"
        ) from exc
    if not isinstance(outcome, dict):
        raise ReminderTimeUnavailable(
            "提醒时间核心返回了无效结果（fail-closed）"
        )
    try:
        run_at = epoch + timedelta(
            microseconds=int(outcome["run_at_epoch_us"]))
        return ReminderSpec(
            title=str(outcome["title"]),
            run_at=run_at,
            repeat_kind=str(outcome["repeat_kind"]),
            weekday=outcome["weekday"],
            hour=outcome["hour"],
            minute=outcome["minute"],
            time_text=str(outcome["time_text"]),
            source_text=str(outcome["source_text"]),
            lead_minutes=int(outcome["lead_minutes"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ReminderTimeUnavailable(
            "提醒时间核心返回了无效结果（fail-closed）"
        ) from exc


__all__ = [
    "NeedsClarification",
    "ReminderSpec",
    "ReminderTimeUnavailable",
    "WEEKDAY_NAMES",
    "local_timezone",
    "parse_reminder",
    "warm_reminder_core",
]


def next_local_hour_run(hour: int, now=None):
    """下一个本地时间整点运行时刻唯一权威（backend-five15）。

    content_patrol / daily_summary / morning_brief 此前逐字复制
    同一判定：naive 入参按 UTC 解释、转本地时区、当日整点已过
    （含恰在整点，``<=``）则顺延次日。各作业只保留自己的小时
    来源（env 配置）与幂等键前缀。
    """
    from datetime import datetime, timedelta, timezone

    tz = local_timezone()
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    current = current.astimezone(tz)
    target = current.replace(
        hour=hour, minute=0, second=0, microsecond=0
    )
    if target <= current:
        target += timedelta(days=1)
    return target


def register_daily_job(scheduler, job_name: str, execute):
    """每日作业注册唯一判定（backend-five23）：content_patrol /
    morning_brief / daily_summary 此前各写一份 handler 闭包+
    register+registered_jobs。execute 为各作业自己的 async 本体
    （含自续排与审计），本判定只管注册形状。"""
    async def handler(**payload):
        return await execute(scheduler, **payload)

    scheduler.register(job_name, handler)
    return scheduler.registered_jobs()


def seed_daily_job(scheduler, job_name: str, next_run, job_key, now=None) -> int:
    """每日作业播种唯一判定（backend-five23）：同上三处此前各写
    一份 next_run+enqueue+job_key；同一天重复调用靠 job_key 幂等。"""
    run_at = next_run(now or scheduler.now())
    return scheduler.enqueue(
        job_name, run_at=run_at, job_key=job_key(run_at), payload={})
