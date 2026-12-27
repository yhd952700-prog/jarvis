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
    from src.common.reminder_value import judged_reminder_outcome
    judged = judged_reminder_outcome(outcome)
    if judged is None:
        raise ReminderTimeUnavailable(
            "提醒时间核心返回了无效结果（fail-closed）"
        )
    try:
        run_at = epoch + timedelta(
            microseconds=judged["run_at_epoch_us"])
        return ReminderSpec(
            title=judged["title"],
            run_at=run_at,
            repeat_kind=judged["repeat_kind"],
            weekday=judged["weekday"],
            hour=judged["hour"],
            minute=judged["minute"],
            time_text=judged["time_text"],
            source_text=judged["source_text"],
            lead_minutes=judged["lead_minutes"],
        )
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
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


# --- daily run judgement adapter (dual-engine 177A) ---
# Judgement sole authority is the TS core
# sidecar/src/daily-run-judgement.ts (IPC
# scheduler.daily_run, global_legacy envelope); the
# former Python copies here (next_local_hour_run)
# and in local_handlers (_next_daily_run) were
# deleted. This adapter only extracts typed facts
# (local wall-clock fields, fold, __index__ numeric
# facts, probe error presence) in the old
# evaluation order and refills datetimes / job_key
# prefixes / exception text locally. Core
# unavailable fails closed: no run_at, job_key or
# seed verdict is fabricated. Narrowing registered:
# non-datetime now operands and datetime subclasses
# overriding field attributes keep their Python
# probes locally; the TS core selects the error
# source and verdict. A non-int minute operand's
# __index__ probe is deferred until the hour
# conversion has been judged, as datetime.replace
# converts hour, then minute, then range-validates
# hour, then minute.


def _daily_judge(method, params):
    from src.dual_engine import daily_run_judgement as _daily_run

    return _daily_run.judge(method, params)


def _raise_daily_verdict(verdict, sources):
    """Raise the exception the TS verdict selects;
    returns only when it is not an error verdict."""
    action = verdict.get("action")
    if action == "raise":
        source = str(verdict.get("source"))
        exc = sources.get(source)
        if exc is not None:
            raise exc
        from src.dual_engine import daily_run_judgement as _daily_run

        raise _daily_run.DailyRunContractError(
            f"daily run probe source missing: {source}")
    if action == "raise_value":
        messages = {
            "hour_range": "hour must be in 0..23",
            "minute_range": "minute must be in 0..59",
        }
        raise ValueError(
            messages.get(str(verdict.get("message_kind")), "value error"))
    if action == "raise_overflow":
        messages = {
            "int_too_large_c_long": (
                "Python int too large to convert to C long"),
            "greater_maximum": "signed integer is greater than maximum",
            "less_minimum": "signed integer is less than minimum",
            "date_out_of_range": "date value out of range",
        }
        raise OverflowError(
            messages.get(str(verdict.get("message_kind")), "overflow"))


def _index_fact(value, sources, errors, key):
    import operator

    try:
        return {"value": str(operator.index(value))}
    except Exception as exc:  # noqa: BLE001 - probe, TS selects source
        sources[key] = exc
        errors[key] = "x"
        return None


def next_local_run(hour, minute, now=None, *, tz_probe=None):
    """下一个本地时间 hour:minute（判定在 TS 核心，双引擎 177A）。

    naive 入参按 UTC 解释、转本地时区、当日目标已过（含恰在
    目标时刻）顺延次日；六个每日作业共用这一判定。
    """
    sources = {}
    errors = {}
    params = {"errors": errors}
    local = None
    try:
        tz = (tz_probe or local_timezone)()
    except Exception as exc:  # noqa: BLE001 - probe, TS selects source
        sources["tz"] = exc
        errors["tz"] = "x"
        tz = None
    if tz is not None:
        truthy = False
        if now is not None:
            try:
                truthy = bool(now)
            except Exception as exc:  # noqa: BLE001
                sources["now_bool"] = exc
                errors["now_bool"] = "x"
        if "now_bool" not in errors:
            current = now if truthy else datetime.now(timezone.utc)
            try:
                naive = current.tzinfo is None
            except Exception as exc:  # noqa: BLE001
                sources["tzinfo"] = exc
                errors["tzinfo"] = "x"
                naive = False
                current = None
            if current is not None and naive:
                try:
                    current = current.replace(tzinfo=timezone.utc)
                except Exception as exc:  # noqa: BLE001
                    sources["replace_tz"] = exc
                    errors["replace_tz"] = "x"
                    current = None
            if current is not None:
                try:
                    local = current.astimezone(tz)
                except Exception as exc:  # noqa: BLE001
                    sources["astimezone"] = exc
                    errors["astimezone"] = "x"
    if local is not None:
        try:
            fields = {
                "year": local.year, "month": local.month,
                "day": local.day, "hour": local.hour,
                "minute": local.minute, "second": local.second,
                "microsecond": local.microsecond, "fold": local.fold,
            }
            if not all(type(v) is int for v in fields.values()):
                raise TypeError("datetime fields must be int")
            params["local"] = fields
        except Exception as exc:  # noqa: BLE001
            sources["fields"] = exc
            errors["fields"] = "x"
            local = None
    if not errors:
        params["hour"] = _index_fact(hour, sources, errors, "hour_index")
    minute_deferred = type(minute) not in (int, bool)
    if not errors and not minute_deferred:
        params["minute"] = _index_fact(
            minute, sources, errors, "minute_index")
    elif not errors:
        params["minute_pending"] = True
    verdict = _daily_judge("next_run", params)
    if verdict.get("action") == "need_minute":
        params.pop("minute_pending", None)
        params["minute"] = _index_fact(
            minute, sources, errors, "minute_index")
        verdict = _daily_judge("next_run", params)
    _raise_daily_verdict(verdict, sources)
    return datetime(
        verdict["year"], verdict["month"], verdict["day"],
        verdict["hour"], verdict["minute"],
        tzinfo=local.tzinfo, fold=verdict["fold"])


def next_local_hour_run(hour: int, now=None):
    """下一个本地时间整点运行时刻（判定在 TS 核心，双引擎 177A）。

    content_patrol / daily_summary / morning_brief 共用：naive
    入参按 UTC 解释、转本地时区、当日整点已过（含恰在整点）
    顺延次日。各作业只保留小时来源与幂等键前缀。
    """
    return next_local_run(hour, 0, now)


def daily_job_key(prefix, run_at) -> str:
    """按目标日期派生幂等键（日期判定在 TS 核心，双引擎 177A）；
    前缀是 Python 侧标识，本地回填不进 IPC。"""
    sources = {}
    errors = {}
    params = {"errors": errors}
    try:
        date_value = run_at.date()
    except Exception as exc:  # noqa: BLE001 - probe, TS selects source
        sources["date"] = exc
        errors["date"] = "x"
        date_value = None
    if date_value is not None:
        try:
            fields = {
                "year": date_value.year, "month": date_value.month,
                "day": date_value.day,
            }
            if not all(type(v) is int for v in fields.values()):
                raise TypeError("date fields must be int")
            params["date"] = fields
        except Exception as exc:  # noqa: BLE001
            sources["date_fields"] = exc
            errors["date_fields"] = "x"
    verdict = _daily_judge("job_key", params)
    _raise_daily_verdict(verdict, sources)
    return f"{prefix}:{verdict['suffix']}"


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
    """每日作业播种（now 源判定在 TS 核心，双引擎 177A）：
    显式 now 优先、否则排程器时钟；同一天重复调用靠
    job_key 幂等。"""
    sources = {}
    errors = {}
    truthy = False
    if now is not None:
        try:
            truthy = bool(now)
        except Exception as exc:  # noqa: BLE001 - probe, TS selects
            sources["now_bool"] = exc
            errors["now_bool"] = "x"
    verdict = _daily_judge(
        "seed_source", {"errors": errors, "now_truthy": truthy})
    _raise_daily_verdict(verdict, sources)
    moment = now if verdict.get("source") == "now" else scheduler.now()
    run_at = next_run(moment)
    return scheduler.enqueue(
        job_name, run_at=run_at, job_key=job_key(run_at), payload={})
