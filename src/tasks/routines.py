"""例程（任务 5）：定时 / webhook 触发的自动任务。

定时（cron）与 webhook 是第一批触发器；第三季 S3-2 落地第二/三批：
邮件触发（``email``，复用 ``src/ai/email_rules.py`` 的 Gmail 轮询链与
两道开关，未接通如实报未接通）与日历触发（``calendar``，复用
``CalendarStore.due_events``，经本地排程器周期轮询）。新消息触发器
仍未接，不在创建接口里出现，不画假选项。

持久化：全部状态落 SQLite（WAL），不是内存态——7-3 §12 的疑问已核实：
本地排程器（``src/tasks/local_scheduler.py``）与提醒库都是 SQLite 落盘，
重启不丢任务。例程同样落盘，重启后接着跑。

动作（第一批，只做能真实执行的三种）：
- ``chat_message``：把一句话发到 Hughes 的默认聊天会话里；
- ``create_plan``：按给定步骤建一份草稿计划，等 Hughes 批了再执行，
  例程批了不等于步骤批了，含危险动作的步骤执行到时仍弹卡。
- ``web_research``（C-额外补齐）：定时联网查询并把结果推送到聊天；
  复用 ``src.ai.web_research`` 的只读检索路径，联网检索开关没开时
  老实报错、查不到时老实说查不到，绝不编结果。
需要模型干活的动作是 ``agent_goal``（第三季 S3-2 落地）：到点后按
``action_text``（目标描述）+ ``agent_bot``（指定 Bot/员工，可空=队长）
经 ``src/tasks/agent_goal.py`` 生成目标并派活执行——走既有
GoalTaskGraph/TeamOrchestrator 与 DispatchQueue，不另造编排。运行记录、
连续失败 3 次自动暂停与其它动作同口径，Token 用量记真实编排用量。

失败：每次运行都记一条运行记录（触发原因/耗时/结果/产物/Token 用量/
关联 plan_id），与审计用同一个 ``correlation_id``（即 run_id）。
连续失败 3 次自动暂停，并往聊天里说一句人话；全局暂停期间到点的例程
记“已跳过（全局暂停）”，不补跑。

错过规则（2026-11-14，A2a 第 8 项；实现见 ``decide_missed_run``）：
错过一次、且还没过下一次到点，就补做一次，运行记录里注明“补做”；
过期了（已过下一次到点）或连续错过多次的，跳过并记一条“已跳过，
不补做”，绝不悄悄攒一堆补做。全局暂停期间到点的同样记跳过、不补跑。

动作（新增 ``daily_digest``，第 19 项）：每天早上 8 点推今天待办，
走现有例程机制（cron ``0 8 * * *``，时区 America/Tijuana），
执行时现算汇总（今天到点的例程＋最近失败的运行记录），只报结果，
不推过程；设置里关掉“每天待办汇总”就是把这条例程停用。
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence
from zoneinfo import ZoneInfo

from src.common.sqlite_connection import connect_sqlite
from src.common.ids import prefixed_id as _new_id
from src.common.principal_names import HUMAN_ID_PREFIX, normalize_principal
from ..common.sqlite_no_mmap import apply_no_mmap
from src.common.coded_error import CodedError
from src.common.heartbeat_value import (
    heartbeat_count,
    heartbeat_text,
    now_or_default,
)
from src.common.sqlite_store import SqliteCloseMixin
from src.common.json_codec import dumps_json as _dumps
from src.common.json_codec import loads_or as _loads
from src.common.digest_value import (digest_epoch_or_none, digest_owner_ok,
                                     digest_rows, digest_text, digest_word)
from src.common.pagination import clamp_limit, clamp_page
from src.common.cron_value import (
    cron_expr_or_none,
    epoch_or_none,
    flag_or_none,
    timezone_name_or_none,
)
from src.common.trigger_value import (
    calendar_mode_or_none,
    email_rule_keywords,
    event_rows_or_empty,
    keyword_or_none,
    message_rows_or_empty,
    minutes_before_or_none,
)
from src.common.routine_value import (
    RUN_STATUSES,
    artifacts_or_none,
    claim_key_or_none,
    clean_artifacts,
    clean_run_text,
    cost_shape_ok,
    e6_json_or_none,
    failures_or_none,
    judged_e6_dict,
    judged_trigger_config,
    owners_or_none,
    plan_steps_json_or_none,
    plan_steps_or_none,
    routine_body_or_none,
    routine_id_or_none,
    routine_label_or_none,
    space_id_or_none,
    tokens_or_none,
    window_or_none,
    window_shape_ok,
)

logger = logging.getLogger(__name__)

ROUTINE_ENV_VAR = "JARVIS_ROUTINES_DB"
TRIGGER_SCHEDULE = "schedule"
TRIGGER_WEBHOOK = "webhook"
#: S3-2 第二批：新邮件触发（复用 email_rules 的 Gmail 轮询链）。
TRIGGER_EMAIL = "email"
#: S3-2 第三批：日历事件触发（复用 CalendarStore，本地排程器轮询）。
TRIGGER_CALENDAR = "calendar"
ALLOWED_TRIGGERS = (TRIGGER_SCHEDULE, TRIGGER_WEBHOOK, TRIGGER_EMAIL, TRIGGER_CALENDAR)
ACTION_CHAT_MESSAGE = "chat_message"
ACTION_CREATE_PLAN = "create_plan"
ACTION_WEB_RESEARCH = "web_research"
#: 每天早上 8 点推今天待办（第 19 项）：执行时现算汇总，只报结果。
ACTION_DAILY_DIGEST = "daily_digest"
#: 每天晚上 9 点推今日小结（A2b 第 14 项）：执行时现算汇总，只报结果。
ACTION_EVENING_DIGEST = "evening_digest"
#: 到点提醒休息（A2b 第 12 项）：午饭 12:00、熬夜 23:00，轻声提醒。
ACTION_REST_REMINDER = "rest_reminder"
#: S3-2：派模型干活的动作（目标描述在 action_text，执行 Bot 在 agent_bot）。
ACTION_AGENT_GOAL = "agent_goal"
#: U4 晨间简报模板动作（执行面在 _execute，模板库在 briefing.py）。
ACTION_MORNING_BRIEFING = "morning_briefing"
ALLOWED_ACTIONS = (ACTION_CHAT_MESSAGE, ACTION_CREATE_PLAN, ACTION_WEB_RESEARCH,
                   ACTION_DAILY_DIGEST, ACTION_EVENING_DIGEST, ACTION_REST_REMINDER,
                   ACTION_AGENT_GOAL, ACTION_MORNING_BRIEFING)
AUTO_PAUSE_AFTER_FAILURES = 3

#: 「未传」哨兵（与显式传 None 区分）：update_routine_details 的
#: cost_limit 用它——未传不动，显式 None 清上限。
_UNSET: Any = object()

#: 执行窗口（能力阶段，宪章决定 ④；Grok routines 语义）：例程只在
#: 本地时区的 [window_start, window_end) 内执行，默认 08:00–22:00
# :（Grok 默认窗口）。起止相同表示全天；起始晚于结束表示跨夜窗口
# :（如 22:00–06:00）。窗口外到点记 skipped，不补做。
DEFAULT_WINDOW_START = "08:00"
DEFAULT_WINDOW_END = "22:00"


# ── 例程配置校验判定唯一权威 ─────────────────────────────
# 判定唯一权威是双引擎 TS 核心
# ``sidecar/src/routine-config-judgement.ts``（IPC
# ``routine.config``，global_legacy 信封，第一百三十六批 A）。
# 下面六个 validate_* 只作 typed-fact 提取与本地回填；判定
# （窗口形状/范围、费用上限空/布尔/数值/上下界、周期选取、
# 触发器关键词在位/模式/分钟界、计划步骤逐条检查序、E6
# condition 选取）全在 TS 核心，Python 旧判定已删除。只采
# typed facts（分段数/整数转换结果、数值与转换错误 kind、
# 枚举等值探针、字段在位布尔、条目结构探针）进 IPC，关键
# 词/标题/步骤原文/chain_to 不进 IPC 本地回填。核心不可用
# 时调用抛错 fail-closed，绝不回落本地判定编造配置结论。


def _routine_config_judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import routine_config as _contract

    return _contract.judge(method, _contract.GLOBAL_SPACE, params)


def _num_fact(value: float) -> dict[str, Any]:
    number = float(value)
    if number != number:
        return {"kind": "nan"}
    if number == float("inf"):
        return {"kind": "inf", "sign": 1}
    if number == float("-inf"):
        return {"kind": "inf", "sign": -1}
    if number == 0.0 and str(number).startswith("-"):
        return {"kind": "finite", "value": 0.0, "sign": -1}
    return {"kind": "finite", "value": number}


def _fact_number(fact: dict[str, Any]) -> float:
    if fact.get("kind") == "nan":
        return float("nan")
    if fact.get("kind") == "inf":
        return float("-inf") if fact.get("sign") == -1 else float("inf")
    value = float(fact.get("value") or 0.0)
    if value == 0.0 and fact.get("sign") == -1:
        return -0.0
    return value


def _raise_verdict_error(verdict: dict[str, Any],
                         errors: dict[tuple, BaseException]) -> None:
    key = (str(verdict.get("fact")), int(verdict.get("index", -1)))
    err = errors.get(key)
    if err is not None:
        raise err
    raise RuntimeError(f"routine config core verdict drift: {verdict!r}")


def validate_window(value: Any) -> str:
    """校验 "HH:MM"（24 小时制）；非法抛 RoutineError(422)。

    判定在 TS 核心（routine-config window）；本适配器只采
    分段数与整数转换结果作 typed facts。
    """
    errors: dict[tuple, BaseException] = {}
    try:
        text = str(value or "").strip()
    except BaseException as err:  # noqa: BLE001 - error outcome fact
        errors[("text", -1)] = err
        verdict = _routine_config_judge("window", {
            "text_error": True, "part_count": 0,
            "hour_error": False, "minute_error": False,
            "hour": "", "minute": ""})
        _raise_verdict_error(verdict, errors)
        raise AssertionError("unreachable") from None
    if not window_shape_ok(value):
        raise RoutineError(422, "bad_window", f"执行窗口要写成 HH:MM，例如 08:00，收到：{value!r}")
    parts = text.split(":")
    hour_text = ""
    minute_text = ""
    hour_error = False
    minute_error = False
    if len(parts) == 2:
        try:
            hour_text = str(int(parts[0]))
        except ValueError:
            hour_error = True
        if not hour_error:
            try:
                minute_text = str(int(parts[1]))
            except ValueError:
                minute_error = True
    verdict = _routine_config_judge("window", {
        "text_error": False, "part_count": len(parts),
        "hour_error": hour_error, "minute_error": minute_error,
        "hour": hour_text, "minute": minute_text})
    outcome = verdict.get("outcome")
    if outcome == "ok":
        return f"{int(verdict['hour']):02d}:{int(verdict['minute']):02d}"
    if outcome == "bad_range":
        raise RoutineError(422, "bad_window", f"执行窗口小时 0–23、分 0–59，收到：{value!r}")
    raise RoutineError(422, "bad_window", f"执行窗口要写成 HH:MM，例如 08:00，收到：{value!r}")


#: v1.0 301：费用上限结算周期（与员工预算 ``src/ai/budget.py::PERIODS`` 同口径）。
COST_PERIODS = ("day", "week", "month")
COST_PERIOD_LABELS = {"day": "每天", "week": "每周", "month": "每月"}


def validate_cost_limit(value: Any) -> Optional[float]:
    """校验费用上限：None/空 = 不限；否则为 ≥0 的数（非法抛 RoutineError 422）。

    判定在 TS 核心（routine-config cost_limit）；本适配器只采
    空等值/布尔/数值与转换错误 kind 作 typed facts，round
    本地回填保 Python 舍入语义。
    """
    if not cost_shape_ok(value):
        raise RoutineError(422, "bad_cost_limit", f"费用上限必须是数字，收到：{value!r}")
    errors: dict[tuple, BaseException] = {}
    is_none = value is None
    eq_empty = False
    eq_error = False
    if not is_none:
        try:
            eq_empty = bool(value == "")
        except BaseException as err:  # noqa: BLE001 - error outcome fact
            eq_error = True
            errors[("eq", -1)] = err
    is_bool = isinstance(value, bool)
    float_error_kind = ""
    number: float | None = None
    if not eq_error and not is_none and not eq_empty and not is_bool:
        try:
            number = float(value)
        except TypeError as err:
            float_error_kind = "type"
            errors[("float", -1)] = err
        except ValueError as err:
            float_error_kind = "value"
            errors[("float", -1)] = err
        except BaseException as err:  # noqa: BLE001 - replayed by verdict
            float_error_kind = "other"
            errors[("float", -1)] = err
    verdict = _routine_config_judge("cost_limit", {
        "eq_error": eq_error, "eq_empty": eq_empty,
        "is_none": is_none, "is_bool": is_bool,
        "float_error_kind": float_error_kind,
        "value": _num_fact(number) if number is not None else None})
    outcome = verdict.get("outcome")
    if outcome == "none":
        return None
    if outcome == "ok":
        return round(_fact_number(verdict["value"]), 6) + 0.0
    if outcome == "error":
        _raise_verdict_error(verdict, errors)
    if outcome == "bad_bool":
        raise RoutineError(422, "bad_cost_limit", "费用上限必须是数字，收到布尔值。")
    if outcome == "negative":
        raise RoutineError(422, "bad_cost_limit", "费用上限不能为负数。")
    if outcome == "too_big":
        raise RoutineError(422, "bad_cost_limit", "费用上限过大。")
    raise RoutineError(422, "bad_cost_limit", f"费用上限必须是数字，收到：{value!r}")


def validate_cost_period(value: Any) -> str:
    """校验结算周期：day / week / month（默认 day；非法抛 RoutineError 422）。

    判定在 TS 核心（routine-config cost_period）；本适配器只采
    枚举等值探针作 typed facts，周期原文不进 IPC。
    """
    errors: dict[tuple, BaseException] = {}
    try:
        period = str(value or "day").strip().lower()
    except BaseException as err:  # noqa: BLE001 - error outcome fact
        errors[("text", -1)] = err
        verdict = _routine_config_judge("cost_period", {
            "text_error": True, "probe": -1})
        _raise_verdict_error(verdict, errors)
        raise AssertionError("unreachable") from None
    probe = COST_PERIODS.index(period) if period in COST_PERIODS else -1
    verdict = _routine_config_judge("cost_period", {
        "text_error": False, "probe": probe})
    if verdict.get("outcome") == "ok":
        return str(verdict["period"])
    raise RoutineError(422, "bad_cost_period", "结算周期只能是 day / week / month。")


def in_execution_window(routine: Dict[str, Any], moment: float) -> bool:
    """到点时刻（UTC 秒）是否落在例程的执行窗口内（例程自身时区）。

    判定唯一权威是双引擎 TS 核心（routines-schedule
    execution_window，见 src/dual_engine/routines.py）：起止相同 =
    全天；起始晚于结束 = 跨夜窗口；窗口/时区坏数据按在窗口内计并
    回 reason，本适配器打 warning 让坏数据可见。TS 核心不可用时
    fail-closed 返回 False（本次记 skipped，不回落 Python 判定）。
    """
    from src.dual_engine.routines import default_client, routine_space_id

    if type(routine) is not dict:
        return False
    start = str(routine.get("window_start") or DEFAULT_WINDOW_START)
    end = str(routine.get("window_end") or DEFAULT_WINDOW_END)
    try:
        verdict = default_client().execution_window(
            routine_space_id(routine), window_start=start, window_end=end,
            timezone_name=str(routine.get("timezone") or "Asia/Shanghai"),
            moment_ms=int(round(float(moment) * 1000)))
    except Exception as exc:  # noqa: BLE001 - fail closed, no local copy
        logger.warning(
            "routine %s execution-window core unavailable (%s); "
            "treating as out-of-window (fail closed)",
            routine.get("routine_id"), exc)
        return False
    if verdict.get("reason") in ("invalid_timezone", "invalid_window"):
        logger.warning(
            "routine %s has %s (window %r-%r, timezone %r); "
            "treating as in-window",
            routine.get("routine_id"), verdict.get("reason"), start, end,
            routine.get("timezone"))
    return bool(verdict.get("in_window"))


#: 例程定时触发心跳（能力阶段）：最近一次触发作业的落点，供
#: /v1/ready 的例程检查项读取。托管排程器与网关同进程时模块级
#: 共享即够用；非托管进程不写它，探针跳过该项、不臆造状态。
ROUTINE_FIRE_HEARTBEAT: Dict[str, Any] = {
    "last_fire_at": None,
    "last_routine_id": None,
    "last_status": None,
    "fired_count": 0,
}


def record_routine_fire_heartbeat(routine_id: str, status: str,
                                  moment: Optional[float] = None) -> None:
    """记一次例程触发（任何终态：执行/跳过/待审批都算触发已发生）。

    形状判定归 heartbeat_value：垃圾 moment 读墙钟、容器
    id/status 读空串、篡改计数读 0，绝不毒化就绪探针/崩记录。
    """
    ROUTINE_FIRE_HEARTBEAT["last_fire_at"] = now_or_default(moment)
    ROUTINE_FIRE_HEARTBEAT["last_routine_id"] = heartbeat_text(routine_id)
    ROUTINE_FIRE_HEARTBEAT["last_status"] = heartbeat_text(status, limit=64)
    ROUTINE_FIRE_HEARTBEAT["fired_count"] = min(
        heartbeat_count(ROUTINE_FIRE_HEARTBEAT.get("fired_count")) + 1,
        10 ** 12,
    )


PLAN_ROLES = ("captain", "researcher", "organizer", "reminder", "coder")


class RoutineError(CodedError, RuntimeError):
    """带给用户的例程错误（status_code / code / message 三件套）。"""


# ── cron（5 段）──
# croniter（MIT）是 cron 表达式校验 / 匹配 / 到点计算的唯一权威。
# 2026-11 完善第二轮 D-R4 先引入 croniter 算到点（手搓实现三处真
# 分歧：`5/15` 单值带步长语义错、闰日表达式超 366 天扫描上限被误
# 拒、稀疏表达式分钟扫描约 0.76s）；2026-12-19 全球扩展第十九批
# 分片 B 再删手写字段解析器与 matches 逻辑——双权威探针实测分歧：
# 手写面接受 `/5`、`+5`、`1_0`、Unicode 数字（int() 宽容）等
# croniter 拒绝式，例程能创建、matches 能命中，但 next_after 恒
# 抛 422，成永远算不出到点的死例程。校验与匹配全归 croniter 后
# 两面恒一致；croniter 原生回绕范围（fri-sun、10-1）随之接受。
# 产品契约不变，只保留形状门：恰好 5 段、字段字符集、字母串只认
# 月/周三字母名（croniter 的 L/#/?/W 扩展方言与 @daily、6 段式
# 不进产品契约）；非法一律 RoutineError(422, bad_cron)，不可能的
# 日期（2 月 30 日）由 next_after 映射回同一个 bad_cron。

_CRON_FIELD_CHARS = frozenset(
    "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ*,/-"
)
_CRON_NAMES = frozenset({
    "jan", "feb", "mar", "apr", "may", "jun",
    "jul", "aug", "sep", "oct", "nov", "dec",
    "sun", "mon", "tue", "wed", "thu", "fri", "sat",
})


class CronSchedule:
    """5 段 cron：分 时 日 月 周。周日 0 和 7 都算周日。"""

    def __init__(self, expr: str) -> None:
        # 长度界与网关创建口径一致（cron_value）：更新/导入/内部
        # 写面此前无界，超长表达式落盘后每轮 tick 重解析，错误
        # 文案还把整段原样回显。
        bounded = cron_expr_or_none(expr)
        fields = bounded.split() if bounded else []
        if len(fields) != 5:
            raise RoutineError(422, "bad_cron", "cron 表达式必须是 5 段：分 时 日 月 周（例如 0 8 * * *）")
        for field in fields:
            if any(char not in _CRON_FIELD_CHARS for char in field):
                raise RoutineError(422, "bad_cron", f"cron 表达式里有看不懂的字符：{field[:40]!r}")
            letters = ""
            for char in field + " ":
                if char.isalpha():
                    letters += char.lower()
                    continue
                if letters and letters not in _CRON_NAMES:
                    raise RoutineError(422, "bad_cron", f"cron 里的名称看不懂：{letters!r}")
                letters = ""
        self.expr = " ".join(fields)
        from croniter import croniter as _croniter

        if not _croniter.is_valid(self.expr):
            raise RoutineError(422, "bad_cron", f"cron 表达式不合法：{self.expr!r}")

    def matches(self, moment: datetime) -> bool:
        from croniter import croniter as _croniter

        return bool(_croniter.match(self.expr, moment))

    def next_after(self, after: datetime, tz: ZoneInfo) -> datetime:
        """after 之后下一个到点时刻（UTC 返回）。

        D-R4 起由 croniter 计算（见本节开头注释的差分证据）：没有
        366 天扫描上限（闰日表达式不再被误拒），稀疏表达式从约
        0.76s 降到毫秒级。不可能的日期（2 月 30 日）映射回同一个
        bad_cron 报错，调用方契约不变。
        """
        from croniter import CroniterBadDateError
        from croniter import croniter as _croniter

        start_local = after.astimezone(tz)
        try:
            nxt = _croniter(self.expr, start_local).get_next(datetime)
            # 秋季回拨 fold 去重（R3 F-2，R5-6 修正）：croniter 对重复小时给出双解
            # （同一本地墙钟时刻先后以夏令时/标准时各出现一次），标准
            # cron 口径下同一墙钟时刻只触一次。推进起点本身就是刚触发
            # 的到点时，候选若与起点的本地墙钟时刻相同，即 fold 的第二
            # 解——跳过它取其后一解。普通日/春跳日候选墙钟时刻不会与
            # 起点相同，此分支不触发，行为不变。
            #
            # R5-6：比较必须取分钟级——生产 tick 每 60 秒调 run_due()，
            # 推进起点恒为非精确时刻（秒任意），含秒全等比较恒不触发，
            # 回拨日例程两 fold 各执行一次。分钟级比较须同时限定同一
            # 本地日期：否则次日同一分钟（如每天 08:00，起点 08:00:37
            # 与候选次日 08:00:00 分钟相同）会被误判为 fold 第二解而
            # 跳过一整天。fold 第二解与第一解恒为同一本地日期，次日
            # 候选恒为不同日期，该限定不误伤。
            start_wall = start_local.replace(tzinfo=None, second=0, microsecond=0)
            start_date = start_local.date()
            start_utc = start_local.astimezone(timezone.utc)
            while (
                nxt.replace(tzinfo=None, second=0, microsecond=0) == start_wall
                and nxt.date() == start_date
                and nxt.astimezone(timezone.utc) > start_utc
            ):
                nxt = _croniter(self.expr, nxt).get_next(datetime)
        except CroniterBadDateError:
            raise RoutineError(
                422, "bad_cron", "cron 表达式没有下一个到点时刻（例如 2 月 30 日）"
            ) from None
        except Exception:
            raise RoutineError(
                422, "bad_cron", f"cron 表达式算不出到点时刻：{self.expr!r}"
            ) from None
        return nxt.astimezone(timezone.utc)


def resolve_timezone(name: str) -> ZoneInfo:
    cleaned = timezone_name_or_none(name)
    if cleaned is None:
        raise RoutineError(422, "bad_timezone", "时区看不懂（例如 Asia/Shanghai）")
    try:
        return ZoneInfo(cleaned)
    except Exception:
        raise RoutineError(422, "bad_timezone", f"时区看不懂：{cleaned!r}（例如 Asia/Shanghai）") from None


# ── S3-2 触发器配置校验 ──────────────────────────────────────

def validate_trigger_config(trigger_type: str, raw: Any) -> Dict[str, Any]:
    """校验并归一 email / calendar 触发器配置；不合法直接 422。

    email：发件人/主题/正文关键词至少写一个（全空的规则永远不会命中，
    等于画假选项，不许建）。calendar：mode 二选一——``before_start``
    （事件开始前 N 分钟，N>=0 的整数）或 ``on_create``（事件新建，
    即轮询首次见到这个未来事件时）。
    schedule / webhook 不用配置，传了也忽略并归一为空 dict。

    判定在 TS 核心（routine-config trigger）；本适配器只采
    字段在位布尔/模式等值探针/分钟数值作 typed facts，关键
    词原文不进 IPC 本地回填。
    """
    cfg = raw if type(raw) is dict else {}
    # Shadow/secret keys refuse instead of silently reading as
    # no config (routine-check-c); unrelated keys keep the
    # schedule/webhook ignore contract.
    from src.common.routine_value import _secret, _secret_key, _shadow_key
    _known = {"sender_contains", "subject_contains", "body_contains",
              "mode", "minutes_before"}
    for _key in dict.keys(cfg):
        if type(_key) is not str or _secret_key(_key) or (
                _shadow_key(_key) in {_shadow_key(k) for k in _known}
                and _key not in _known):
            raise RoutineError(
                422, "bad_trigger_config", "触发器配置字段不合法")
    errors: dict[tuple, BaseException] = {}
    if trigger_type == TRIGGER_EMAIL:
        local: dict[str, str] = {}
        fields = []
        for index, key in enumerate(
                ("sender_contains", "subject_contains", "body_contains")):
            keyword = keyword_or_none(dict.get(cfg, key))
            if keyword is None or (keyword and _secret(keyword)):
                raise RoutineError(
                    422, "bad_trigger_config",
                    "邮件触发器关键词必须是单行文字（最多 200 字）",
                )
            text = keyword
            local[key] = text
            fields.append({"error": False, "present": bool(text)})
        verdict = _routine_config_judge("trigger", {
            "kind": "email", "fields": fields})
        outcome = verdict.get("outcome")
        if outcome == "ok_email":
            return local
        if outcome == "error":
            _raise_verdict_error(verdict, errors)
        raise RoutineError(
            422, "empty_trigger_config",
            "邮件触发器至少要写一个匹配条件：发件人、主题或正文关键词",
        )
    if trigger_type == TRIGGER_CALENDAR:
        _mode = dict.get(cfg, "mode")
        if _mode is None or _mode == "":
            mode = "before_start"
        else:
            # Shadow spellings read the true word (trigger-check-j);
            # garbage still probes -1 and 422s below.
            mode = calendar_mode_or_none({"mode": _mode}) or ""
        mode_probe = (0 if mode == "before_start"
                      else 1 if mode == "on_create" else -1)
        minutes_kind = "missing"
        minutes_value = ""
        if mode_probe == 0:
            minutes = dict.get(cfg, "minutes_before", 15)
            if type(minutes) is bool:
                minutes_kind = "bool"
            elif type(minutes) is int:
                minutes_kind = "int"
                # Bound before str(): a giant int crashed the
                # conversion instead of reading bad_minutes.
                minutes_value = str(
                    minutes if -100000 <= minutes <= 100000
                    else 10081 if minutes > 0 else -1)
            else:
                minutes_kind = "other"
        verdict = _routine_config_judge("trigger", {
            "kind": "calendar", "mode_error": False,
            "mode_probe": mode_probe,
            "minutes_kind": minutes_kind,
            "minutes_value": minutes_value})
        outcome = verdict.get("outcome")
        if outcome == "ok_calendar_before":
            return {"mode": "before_start",
                    "minutes_before": int(verdict["minutes"])}
        if outcome == "ok_calendar_on_create":
            return {"mode": "on_create"}
        if outcome == "bad_minutes":
            raise RoutineError(
                422, "bad_trigger_config",
                "开始前分钟数必须是 0–10080 的整数",
            )
        raise RoutineError(
            422, "bad_trigger_config",
            "日历触发器只认 before_start（开始前 N 分钟）或 on_create（事件新建）",
        )
    verdict = _routine_config_judge("trigger", {"kind": "other"})
    if verdict.get("outcome") == "ok_other":
        return {}
    raise RuntimeError(f"routine config core verdict drift: {verdict!r}")


# ── 存储 ─────────────────────────────────────────────────────

_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS routines (
    routine_id           TEXT PRIMARY KEY,
    name                 TEXT NOT NULL DEFAULT '',
    owner_account_id     TEXT NOT NULL DEFAULT '',
    created_by           TEXT NOT NULL DEFAULT '',
    trigger_type         TEXT NOT NULL DEFAULT 'schedule',
    schedule             TEXT NOT NULL DEFAULT '',
    timezone             TEXT NOT NULL DEFAULT 'Asia/Shanghai',
    webhook_secret_hash  TEXT NOT NULL DEFAULT '',
    action_kind          TEXT NOT NULL DEFAULT 'chat_message',
    action_text          TEXT NOT NULL DEFAULT '',
    agent_bot            TEXT NOT NULL DEFAULT '',
    trigger_config_json  TEXT NOT NULL DEFAULT '{}',
    plan_title           TEXT NOT NULL DEFAULT '',
    plan_goal            TEXT NOT NULL DEFAULT '',
    plan_steps_json      TEXT NOT NULL DEFAULT '[]',
    enabled              INTEGER NOT NULL DEFAULT 1,
    auto_paused          INTEGER NOT NULL DEFAULT 0,
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    window_start         TEXT NOT NULL DEFAULT '08:00',
    window_end           TEXT NOT NULL DEFAULT '22:00',
    auto_run             INTEGER NOT NULL DEFAULT 1,
    -- v1.0 301：每例程费用上限（NULL = 不限）与结算周期（day/week/month，
    -- 默认 day；与员工预算 budget.PERIODS 同口径）。
    cost_limit           REAL,
    cost_period          TEXT NOT NULL DEFAULT 'day',
    -- E6 501-510: skip_next/condition/chain_to/notify/quiet JSON
    e6_json              TEXT NOT NULL DEFAULT '{}',
    -- 队列生产者接线: 显式 Space 归属(NULL=全局; 网关验 membership 后写入)
    space_id             TEXT,
    last_run_at          REAL,
    next_run_at          REAL,
    created_at           REAL NOT NULL,
    updated_at           REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_routines_owner ON routines(owner_account_id);
CREATE TABLE IF NOT EXISTS routine_runs (
    run_id       TEXT PRIMARY KEY,
    routine_id   TEXT NOT NULL,
    trigger      TEXT NOT NULL DEFAULT '',
    reason       TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'success',
    result_text  TEXT NOT NULL DEFAULT '',
    error        TEXT NOT NULL DEFAULT '',
    artifacts_json TEXT NOT NULL DEFAULT '[]',
    tokens_used  INTEGER NOT NULL DEFAULT 0,
    plan_id      TEXT NOT NULL DEFAULT '',
    started_at   REAL NOT NULL,
    ended_at     REAL,
    duration_ms  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_routine_runs_routine ON routine_runs(routine_id, started_at);
CREATE TABLE IF NOT EXISTS routine_settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
-- S3-2 触发去重记账：同一封邮件 / 同一个日历事件对同一例程只触发一次，
-- 落盘（与例程同库），重启后仍有效，不重复触发。
CREATE TABLE IF NOT EXISTS routine_trigger_fires (
    routine_id TEXT NOT NULL,
    source_key TEXT NOT NULL,
    fired_at   REAL NOT NULL,
    PRIMARY KEY (routine_id, source_key)
);
-- R4 F-9061：开机错过例程汇总去重记账：同一批错过例程（同一 occurrence 键）
-- 只发一次汇总，重启不重发（与 routine_trigger_fires 同款落盘去重）。
CREATE TABLE IF NOT EXISTS routine_missed_digests (
    occurrence TEXT PRIMARY KEY,
    created_at REAL NOT NULL
);
"""


def default_routines_db() -> str:
    from src.tasks._queue_paths import resolve_queue_file

    return resolve_queue_file("routines.db", env_var=ROUTINE_ENV_VAR)


def _judged_label(value: Any, field: str, *, required: bool = False) -> str:
    label = routine_label_or_none(value, field)
    if label is None or (required and not label):
        raise RoutineError(422, f"bad_{field}", f"{field} 不合法")
    return label


def _judged_body(value: Any, field: str, *, required: bool = False) -> str:
    body = routine_body_or_none(value, field)
    if body is None or (required and not body):
        raise RoutineError(422, f"bad_{field}", f"{field} 不合法")
    return body


def _judged_space(value: Any) -> Optional[str]:
    space = space_id_or_none(value)
    if space is None and value is not None and not (
            isinstance(value, str) and not value.strip()):
        raise RoutineError(422, "bad_space_id", "space_id 不合法")
    return space


def _judged_flag(value: Any, field: str) -> bool:
    flag = flag_or_none(value)
    if flag is None:
        raise RoutineError(422, "bad_flag", f"{field} 只能是开或关")
    return flag


def _routine_row_view(row: Any) -> Dict[str, Any]:
    """Stored routine row read clean (routine-check-c).

    Stock bad rows never ride raw: secret name/owner/action
    text reads empty, garbage JSON columns read empty
    containers, giant failure counts cap, inf/negative cost
    reads unset.  Stored rows are not rewritten or deleted.
    """
    item = dict(row)
    item["plan_steps"] = plan_steps_or_none(
        _loads(item.pop("plan_steps_json", "[]"), [])) or []
    item["trigger_config"] = judged_trigger_config(
        _loads(item.pop("trigger_config_json", "{}"), {}))
    item["e6"] = judged_e6_dict(
        _loads(item.pop("e6_json", "{}"), {})) or {}
    for field in ("name", "owner_account_id", "created_by",
                  "agent_bot", "source"):
        item[field] = routine_label_or_none(
            item.get(field), field) or ""
    for field in ("action_text", "plan_goal"):
        item[field] = routine_body_or_none(
            item.get(field), field) or ""
    item["plan_title"] = routine_label_or_none(
        item.get("plan_title"), "plan_title") or ""
    # cron-check-h: stock schedule/timezone/window never ride
    # raw (secret/giant/path/garbage, shadow-whitespace second
    # spellings); canonical judged form or empty, rows not
    # rewritten or deleted.
    item["schedule"] = cron_expr_or_none(item.get("schedule")) or ""
    item["timezone"] = timezone_name_or_none(
        item.get("timezone")) or ""
    item["window_start"] = window_or_none(
        item.get("window_start")) or ""
    item["window_end"] = window_or_none(item.get("window_end")) or ""
    item["space_id"] = space_id_or_none(item.get("space_id"))
    if item.get("trigger_type") not in ALLOWED_TRIGGERS:
        item["trigger_type"] = ""
    if item.get("action_kind") not in ALLOWED_ACTIONS:
        item["action_kind"] = ""
    failures = failures_or_none(item.get("consecutive_failures"))
    item["consecutive_failures"] = (
        failures if failures is not None else 10 ** 12
        if type(item.get("consecutive_failures")) is int
        and item["consecutive_failures"] > 0 else 0)
    cost = item.get("cost_limit")
    item["cost_limit"] = (
        float(cost) + 0.0 if type(cost) in (int, float)
        and cost == cost and abs(cost) != float("inf")
        and 0 <= cost <= 10 ** 12 else None)
    for field in ("last_run_at", "next_run_at",
                  "created_at", "updated_at"):
        item[field] = epoch_or_none(item.get(field))
    item["enabled"] = flag_or_none(item.get("enabled")) is True
    item["auto_paused"] = flag_or_none(item.get("auto_paused")) is True
    item["first_run_pending"] = flag_or_none(
        item.get("first_run_pending")) is True
    item["auto_run"] = flag_or_none(item.get("auto_run", 1)) is True
    if item.get("cost_period") not in COST_PERIODS:
        item["cost_period"] = "day"
    item["routine_id"] = routine_id_or_none(
        item.get("routine_id")) or ""
    item.pop("webhook_secret_hash", None)
    return item


def _run_row_view(row: Any) -> Dict[str, Any]:
    item = dict(row)
    item["artifacts"] = clean_artifacts(
        _loads(item.pop("artifacts_json", "[]"), []))
    if item.get("status") not in RUN_STATUSES:
        item["status"] = ""
    for field in ("reason", "result_text", "error"):
        item[field] = clean_run_text(item.get(field), 20000)
    tokens = tokens_or_none(item.get("tokens_used"))
    item["tokens_used"] = tokens if tokens is not None else 0
    # routine-check-d: stock trigger/plan/times/duration rode
    # raw (secret trigger, inf start, giant duration).
    item["run_id"] = routine_id_or_none(item.get("run_id")) or ""
    item["routine_id"] = routine_id_or_none(
        item.get("routine_id")) or ""
    item["trigger"] = routine_label_or_none(
        item.get("trigger"), "source") or ""
    item["plan_id"] = routine_id_or_none(item.get("plan_id")) or ""
    item["started_at"] = epoch_or_none(item.get("started_at"))
    item["ended_at"] = epoch_or_none(item.get("ended_at"))
    duration = item.get("duration_ms")
    item["duration_ms"] = (
        duration if type(duration) is int
        and 0 <= duration <= 10 ** 12 else 0)
    return item


class RoutineStore(SqliteCloseMixin):
    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = str(db_path or default_routines_db())
        directory = os.path.dirname(os.path.abspath(self._db_path))
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = connect_sqlite(str(self._db_path), timeout=10.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=10000")
        with self._lock:
            self._conn.executescript(_SCHEMA)
            # S3-2 旧库迁移：补列（CREATE TABLE IF NOT EXISTS 不会给
            # 已存在的表加列）。示教：first_run_pending/source；SIG：
            # agent_bot/trigger_config_json。
            cols = {row[1] for row in self._conn.execute("PRAGMA table_info(routines)")}
            if "first_run_pending" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN first_run_pending INTEGER NOT NULL DEFAULT 0"
                )
            if "source" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN source TEXT NOT NULL DEFAULT ''"
                )
            if "agent_bot" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN agent_bot TEXT NOT NULL DEFAULT ''"
                )
            if "trigger_config_json" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN trigger_config_json TEXT NOT NULL DEFAULT '{}'"
                )
            # 能力阶段（宪章决定 ④）：执行窗口 + 手动/自动开关。旧库补列。
            if "window_start" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN window_start TEXT NOT NULL DEFAULT '08:00'"
                )
            if "window_end" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN window_end TEXT NOT NULL DEFAULT '22:00'"
                )
            if "auto_run" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN auto_run INTEGER NOT NULL DEFAULT 1"
                )
            # v1.0 301：每例程费用上限 + 结算周期。旧库补列。
            if "cost_limit" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN cost_limit REAL"
                )
            if "cost_period" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN cost_period TEXT NOT NULL DEFAULT 'day'"
                )
            if "e6_json" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN e6_json TEXT NOT NULL DEFAULT '{}'"
                )
            if "space_id" not in cols:
                self._conn.execute(
                    "ALTER TABLE routines ADD COLUMN space_id TEXT"
                )
            self._conn.commit()

    # ── 例程 ──

    def create_routine(self, *, name: str, owner_account_id: str, created_by: str,
                       trigger_type: str, schedule: str, timezone_name: str,
                       action_kind: str, action_text: str, plan_title: str,
                       plan_goal: str, plan_steps: Sequence[Dict[str, Any]],
                       webhook_secret: str = "",
                       first_run_pending: bool = False,
                       source: str = "",
                       agent_bot: str = "",
                       trigger_config: Optional[Dict[str, Any]] = None,
                       window_start: str = DEFAULT_WINDOW_START,
                       window_end: str = DEFAULT_WINDOW_END,
                       auto_run: bool = True,
                       # v1.0 301：每例程费用上限（None = 不限）与结算周期。
                       cost_limit: Any = None,
                       cost_period: str = "day",
                       space_id: Optional[str] = None) -> Dict[str, Any]:
        if type(trigger_type) is not str or trigger_type not in ALLOWED_TRIGGERS:
            raise RoutineError(422, "bad_trigger", f"没有这种触发器：{trigger_type!r}")
        # 例程本体判定（routine-check）：网关 cap 不是唯一门，
        # 内部写面此前全无判定——空/换行/超长名、无主例程、
        # 未知 action_kind（永不执行永不浮现）、auto_run=
        # "false" 读回开、字符串 plan_steps 存成字符、list
        # space_id 存成 repr 全落盘。
        name = _judged_label(name, "name", required=True)
        owner_account_id = _judged_label(
            owner_account_id, "owner_account_id", required=True)
        created_by = _judged_label(created_by, "created_by", required=True)
        if type(action_kind) is not str or action_kind not in ALLOWED_ACTIONS:
            raise RoutineError(422, "bad_action", f"没有这种动作：{action_kind!r}")
        action_text = _judged_body(
            action_text, "action_text",
            required=action_kind in (
                ACTION_CHAT_MESSAGE, ACTION_WEB_RESEARCH, ACTION_AGENT_GOAL))
        plan_title = _judged_label(
            plan_title, "plan_title",
            required=action_kind == ACTION_CREATE_PLAN)
        plan_goal = _judged_body(plan_goal, "plan_goal")
        judged_steps = plan_steps_or_none(plan_steps)
        if judged_steps is None or (
                action_kind == ACTION_CREATE_PLAN and not judged_steps):
            raise RoutineError(422, "bad_plan_steps", "计划步骤不合法")
        plan_steps = judged_steps
        agent_bot = _judged_label(agent_bot, "agent_bot")
        source = _judged_label(source, "source")
        space_id = _judged_space(space_id)
        first_run_pending = _judged_flag(first_run_pending, "first_run_pending")
        auto_run = _judged_flag(auto_run, "auto_run")
        if webhook_secret is None:
            webhook_secret = ""
        if type(webhook_secret) is not str or len(webhook_secret) > 512 \
                or any(ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF
                       for ch in webhook_secret):
            raise RoutineError(422, "bad_webhook_secret", "webhook 密钥不合法")
        trigger_config = validate_trigger_config(trigger_type, trigger_config or {})
        window_start = validate_window(window_start)
        window_end = validate_window(window_end)
        cost_limit = validate_cost_limit(cost_limit)
        cost_period = validate_cost_period(cost_period)
        routine_id = _new_id("routine")
        now = time.time()
        next_run: Optional[float] = None
        # 时区所有触发类型都判定并存规范名；非定时不存垃圾
        # schedule（此前 webhook 例程把任意 schedule/时区原样落盘，
        # 分享导出再带出去）。
        timezone_name = timezone_name_or_none(timezone_name) or ""
        resolve_timezone(timezone_name)
        if trigger_type == TRIGGER_SCHEDULE:
            cron = CronSchedule(schedule)
            schedule = cron.expr
            tz = resolve_timezone(timezone_name)
            next_run = cron.next_after(
                datetime.fromtimestamp(now, tz=timezone.utc), tz
            ).timestamp()
        else:
            schedule = ""
        secret_hash = (
            hashlib.sha256(webhook_secret.encode("utf-8")).hexdigest()
            if webhook_secret
            else ""
        )
        with self._lock:
            self._conn.execute(
                "INSERT INTO routines(routine_id, name, owner_account_id, created_by,"
                " trigger_type, schedule, timezone, webhook_secret_hash, action_kind,"
                " action_text, agent_bot, trigger_config_json, plan_title, plan_goal,"
                " plan_steps_json, enabled,"
                " auto_paused, consecutive_failures, last_run_at, next_run_at,"
                " created_at, updated_at, first_run_pending, source,"
                " window_start, window_end, auto_run, cost_limit, cost_period,"
                " space_id)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,0,0,NULL,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    routine_id, name, owner_account_id, created_by, trigger_type,
                    schedule, timezone_name, secret_hash, action_kind, action_text,
                    agent_bot, _dumps(trigger_config),
                    plan_title, plan_goal, _dumps(list(plan_steps)), next_run, now, now,
                    1 if first_run_pending else 0, source,
                    window_start, window_end, 1 if auto_run else 0,
                    cost_limit, cost_period,
                    space_id,
                ),
            )
            self._conn.commit()
        return self.get_routine(routine_id) or {}

    def find_routines_by_name(self, name: str, owner_account_id: str) -> List[Dict[str, Any]]:
        """R6 Fix-C (R6-7): 同名例程查找 -- 同一归属账号下名字完全相同
        （去首尾空格后精确匹配）的例程。新建时弹确认框的判定依据；
        不同的账号同名不算冲突。"""
        name = routine_label_or_none(name, "name")
        owner_account_id = routine_label_or_none(
            owner_account_id, "owner_account_id")
        if not name or not owner_account_id:
            return []
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM routines WHERE owner_account_id=? AND name=?"
                " ORDER BY created_at ASC",
                (owner_account_id, name),
            ).fetchall()
        return [_routine_row_view(row) for row in rows]

    def get_routine(self, routine_id: str) -> Optional[Dict[str, Any]]:
        routine_id = routine_id_or_none(routine_id)
        if routine_id is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM routines WHERE routine_id=?", (routine_id,)
            ).fetchone()
        if row is None:
            return None
        # 密钥只存哈希，永不外泄（row view 已摘除）。
        return _routine_row_view(row)

    def list_routines(self, *, owners: Optional[Sequence[str]] = None,
                      limit: int = 100, offset: int = 0,
                      space_id: Optional[str] = None) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if space_id is not None:
            # Space 隔离：只列归属该 Space 的例程，全局/他 Space 不串入。
            # 坏形状 space 读空集，绝不崩绑参、绝不退回全局列表。
            judged_space = space_id_or_none(space_id)
            if judged_space is None:
                return []
            clauses.append("space_id=?")
            params.append(judged_space)
        if owners is not None:
            # 裸字符串不是名单（此前逐字拆成单字符 owner 全读空），
            # 非字符串条目过滤；过滤后为空读空集不退回全表。
            judged_owners = owners_or_none(owners)
            if not judged_owners:
                return []
            placeholders = ", ".join("?" for _ in judged_owners)
            clauses.append(f"owner_account_id IN ({placeholders})")
            params.extend(judged_owners)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend(clamp_page(limit, offset))
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM routines" + where
                + " ORDER BY created_at DESC, routine_id DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        return [_routine_row_view(row) for row in rows]

    # ── S3-2 触发去重记账 ──

    def claim_trigger_fire(self, routine_id: str, source_key: str) -> bool:
        """原子地认领一次触发：首次返回 True，同一 (例程, 来源键)
        再来返回 False。落盘记账，重启不重复触发。"""
        routine_id = routine_id_or_none(routine_id)
        source_key = claim_key_or_none(source_key)
        if routine_id is None or source_key is None:
            return False
        with self._lock:
            cursor = self._conn.execute(
                "INSERT OR IGNORE INTO routine_trigger_fires(routine_id, source_key, fired_at)"
                " VALUES(?,?,?)",
                (routine_id, source_key, time.time()),
            )
            self._conn.commit()
            return cursor.rowcount > 0

    def claim_missed_digest(self, occurrence: str) -> bool:
        """原子地认领一次错过例程汇总：首次返回 True，同一 occurrence
        再来返回 False。落盘记账，重启不重发（R4 F-9061）。"""
        occurrence = claim_key_or_none(occurrence)
        if occurrence is None:
            return False
        with self._lock:
            cursor = self._conn.execute(
                "INSERT OR IGNORE INTO routine_missed_digests(occurrence, created_at)"
                " VALUES(?,?)",
                (occurrence, time.time()),
            )
            self._conn.commit()
            return cursor.rowcount > 0

    def release_missed_digest(self, occurrence: str) -> None:
        """撤回一次错过例程汇总的认领（通知发送失败时调用，下次开机可重试）。"""
        occurrence = claim_key_or_none(occurrence)
        if occurrence is None:
            return
        with self._lock:
            self._conn.execute(
                "DELETE FROM routine_missed_digests WHERE occurrence=?",
                (occurrence,),
            )
            self._conn.commit()

    def update_routine(self, routine_id: str, **fields: Any) -> Dict[str, Any]:
        routine_id = routine_id_or_none(routine_id)
        if routine_id is None:
            raise RoutineError(404, "routine_not_found", "例程不存在")
        allowed = {
            "name", "trigger_type", "schedule", "timezone", "action_kind",
            "action_text", "agent_bot", "plan_title", "plan_goal", "plan_steps_json",
            "enabled", "auto_paused", "consecutive_failures",
            "last_run_at", "next_run_at", "first_run_pending", "source",
            "window_start", "window_end", "auto_run",
            # v1.0 301：费用上限与结算周期可改（cost_limit=None = 清上限）。
            "cost_limit", "cost_period", "e6_json", "space_id",
        }
        # 定时字段写面判定（cron-check）：内部写面此前全无判定，
        # enabled='false'/next_run_at='garbage'/inf/垃圾 schedule
        # 都能落盘，读回 bool() 把关读成开、tick 被坏行崩掉。
        judged: Dict[str, Any] = {}
        for key, value in fields.items():
            if key not in allowed:
                raise RoutineError(
                    422, "bad_field", f"例程没有这个可改字段：{key}")
            if key in ("enabled", "auto_paused", "first_run_pending", "auto_run"):
                flag = flag_or_none(value)
                if flag is None:
                    raise RoutineError(422, "bad_flag", f"{key} 只能是开或关")
                value = 1 if flag else 0
            elif key in ("next_run_at", "last_run_at"):
                if value is not None:
                    epoch = epoch_or_none(value)
                    if epoch is None:
                        raise RoutineError(422, "bad_moment", f"{key} 不是合法时刻")
                    value = epoch
            elif key == "schedule":
                value = CronSchedule(value).expr if value else ""
            elif key == "timezone":
                cleaned = timezone_name_or_none(value)
                if cleaned is None:
                    raise RoutineError(422, "bad_timezone", "时区看不懂（例如 Asia/Shanghai）")
                resolve_timezone(cleaned)
                value = cleaned
            elif key == "trigger_type":
                if type(value) is not str or value not in ALLOWED_TRIGGERS:
                    raise RoutineError(422, "bad_trigger", f"没有这种触发器：{value!r}")
            elif key == "consecutive_failures":
                if failures_or_none(value) is None:
                    raise RoutineError(422, "bad_failures", "连续失败次数必须是非负整数")
            elif key == "name":
                value = _judged_label(value, "name", required=True)
            elif key == "action_kind":
                if type(value) is not str or value not in ALLOWED_ACTIONS:
                    raise RoutineError(422, "bad_action", f"没有这种动作：{value!r}")
            elif key == "action_text":
                value = _judged_body(value, "action_text")
            elif key == "plan_title":
                value = _judged_label(value, "plan_title")
            elif key == "plan_goal":
                value = _judged_body(value, "plan_goal")
            elif key == "agent_bot":
                value = _judged_label(value, "agent_bot")
            elif key == "source":
                value = _judged_label(value, "source")
            elif key == "space_id":
                value = _judged_space(value)
            elif key in ("window_start", "window_end"):
                value = validate_window(value)
            elif key == "cost_limit":
                value = validate_cost_limit(value)
            elif key == "cost_period":
                value = validate_cost_period(value)
            elif key == "plan_steps_json":
                judged_json = plan_steps_json_or_none(value)
                if judged_json is None:
                    raise RoutineError(422, "bad_plan_steps", "计划步骤不合法")
                value = judged_json
            elif key == "e6_json":
                judged_json = e6_json_or_none(value)
                if judged_json is None:
                    raise RoutineError(422, "bad_e6", "e6 配置不合法")
                value = judged_json
            judged[key] = value
        # Cross-field consistency (routine-check-d): create
        # judged the whole body, update judged fields one by
        # one -- a schedule trigger with no schedule (never
        # fires), create_plan with no title/steps and chat
        # with no text all stored enabled.  Judge the merged
        # row the way create does; stock rows already drifted
        # only refuse when this update touches the drifted
        # face, so tick bookkeeping still lands.
        with self._lock:
            current_row = self._conn.execute(
                "SELECT * FROM routines WHERE routine_id=?",
                (routine_id,)).fetchone()
        if current_row is None:
            raise RoutineError(
                404, "routine_not_found", f"例程不存在：{routine_id}")
        current = _routine_row_view(current_row)
        merged = {**current, **judged}
        if "plan_steps_json" in judged:
            merged["plan_steps"] = plan_steps_or_none(
                _loads(judged["plan_steps_json"], [])) or []
        touched = set(judged)
        if touched & {"trigger_type", "schedule"}:
            if merged.get("trigger_type") == TRIGGER_SCHEDULE \
                    and not merged.get("schedule"):
                raise RoutineError(
                    422, "bad_schedule", "定时例程必须有定时表达式")
            if merged.get("trigger_type") != TRIGGER_SCHEDULE \
                    and merged.get("schedule"):
                raise RoutineError(
                    422, "bad_schedule", "非定时例程不能带定时表达式")
        if touched & {"action_kind", "action_text",
                      "plan_title", "plan_steps_json"}:
            kind = merged.get("action_kind")
            if kind in (ACTION_CHAT_MESSAGE, ACTION_WEB_RESEARCH,
                        ACTION_AGENT_GOAL) \
                    and not merged.get("action_text"):
                raise RoutineError(
                    422, "bad_action_text", "这个动作必须有内容")
            if kind == ACTION_CREATE_PLAN and (
                    not merged.get("plan_title")
                    or not merged.get("plan_steps")):
                raise RoutineError(
                    422, "bad_plan_steps", "建计划必须有标题和步骤")
        sets: List[str] = ["updated_at=?"]
        params: List[Any] = [time.time()]
        for key, value in judged.items():
            sets.append(f"{key}=?")
            params.append(value)
        params.append(routine_id)
        with self._lock:
            cursor = self._conn.execute(
                f"UPDATE routines SET {', '.join(sets)} WHERE routine_id=?", params
            )
            if cursor.rowcount == 0:
                raise RoutineError(404, "routine_not_found", f"例程不存在：{routine_id}")
            self._conn.commit()
        return self.get_routine(routine_id) or {}

    def delete_routine(self, routine_id: str) -> None:
        routine_id = routine_id_or_none(routine_id)
        if routine_id is None:
            raise RoutineError(404, "routine_not_found", "例程不存在")
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM routines WHERE routine_id=?", (routine_id,)
            )
            self._conn.execute(
                "DELETE FROM routine_runs WHERE routine_id=?", (routine_id,)
            )
            if cursor.rowcount == 0:
                raise RoutineError(404, "routine_not_found", f"例程不存在：{routine_id}")
            self._conn.commit()

    def update_routine_details(self, routine_id: str, *, name: Optional[str] = None,
                               schedule: Optional[str] = None,
                               timezone_name: Optional[str] = None,
                               window_start: Optional[str] = None,
                               window_end: Optional[str] = None,
                               auto_run: Optional[bool] = None,
                               # v1.0 301：cost_limit 用哨兵区分「未传」与
                               # 「显式传 None = 清上限」；cost_period=None = 未传。
                               cost_limit: Any = _UNSET,
                               cost_period: Optional[str] = None,
                               action_text: Optional[str] = None,
                               agent_bot: Optional[str] = None,
                               space_id: Any = _UNSET) -> Dict[str, Any]:
        """改名 / 改执行时间 / 改窗口 / 改手动自动 / 改费用上限（例程改名、改时间两项）。

        改名只改名字，别的都不动；改时间只对定时例程有效（webhook 例程
        没有定时，改不了时间），新时间要过 cron 校验，下次到点按新时间
        从现在重算。开关、失败计数、自动暂停、运行记录原样不动；错过规则
        （decide_missed_run）照旧按新的 cron 与新的下次到点走。
        窗口与手动/自动开关对所有触发类型有效（窗口只约束定时到点）。
        费用上限：传数值改上限，显式传 None 清上限（回不限），不传不动。
        """
        routine = self.get_routine(routine_id)
        if routine is None:
            raise RoutineError(404, "routine_not_found", f"例程不存在：{routine_id}")
        fields: Dict[str, Any] = {}
        if name is not None:
            fields["name"] = _judged_label(name, "name", required=True)
        if window_start is not None:
            fields["window_start"] = validate_window(window_start)
        if window_end is not None:
            fields["window_end"] = validate_window(window_end)
        if auto_run is not None:
            fields["auto_run"] = 1 if _judged_flag(auto_run, "auto_run") else 0
        if cost_limit is not _UNSET:
            fields["cost_limit"] = validate_cost_limit(cost_limit)
        if cost_period is not None:
            fields["cost_period"] = validate_cost_period(cost_period)
        if action_text is not None:
            fields["action_text"] = _judged_body(
                action_text, "action_text",
                required=routine.get("action_kind") in (
                    ACTION_CHAT_MESSAGE, ACTION_WEB_RESEARCH,
                    ACTION_AGENT_GOAL))
        if agent_bot is not None:
            fields["agent_bot"] = _judged_label(agent_bot, "agent_bot")
        if space_id is not _UNSET:
            # 显式归属：字符串=该 Space（网关已验成员），None=移回全局。
            fields["space_id"] = _judged_space(space_id)
        if schedule is not None or timezone_name is not None:
            if routine.get("trigger_type") != TRIGGER_SCHEDULE:
                raise RoutineError(
                    422, "not_schedule",
                    "webhook 例程没有定时，改不了时间；要改时间先删了重建一个定时例程",
                )
            raw_schedule = (schedule if schedule is not None
                            else routine.get("schedule") or "")
            raw_timezone = (timezone_name if timezone_name is not None
                            else routine.get("timezone") or "Asia/Shanghai")
            if not isinstance(raw_schedule, str) or not isinstance(
                    raw_timezone, str):
                raise RoutineError(422, "bad_schedule", "定时不合法")
            new_schedule = raw_schedule.strip()
            new_timezone = raw_timezone.strip()
            cron = CronSchedule(new_schedule)
            tz = resolve_timezone(new_timezone)
            fields["schedule"] = new_schedule
            fields["timezone"] = new_timezone
            fields["next_run_at"] = cron.next_after(
                datetime.fromtimestamp(time.time(), tz=timezone.utc), tz
            ).timestamp()
        if not fields:
            return routine
        return self.update_routine(routine_id, **fields)

    def verify_webhook_secret(self, routine_id: str, secret: str) -> bool:
        routine_id = routine_id_or_none(routine_id)
        if routine_id is None or type(secret) is not str or not secret \
                or len(secret) > 512:
            return False
        with self._lock:
            row = self._conn.execute(
                "SELECT webhook_secret_hash FROM routines WHERE routine_id=?",
                (routine_id,),
            ).fetchone()
        if row is None or not row["webhook_secret_hash"]:
            return False
        digest = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        return hmac.compare_digest(
            digest.encode("utf-8"),
            str(row["webhook_secret_hash"]).encode("utf-8"))

    def revoke_webhook_secret(self, routine_id: str) -> Dict[str, Any]:
        """吊销 webhook 密钥（P3）：清掉哈希，此后任何 webhook 调用都 401。

        旧密钥立即失效；要再接 webhook 须轮换出一个新密钥。
        """
        routine_id = routine_id_or_none(routine_id)
        if routine_id is None:
            raise RoutineError(404, "routine_not_found", "例程不存在")
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE routines SET webhook_secret_hash='', updated_at=?"
                " WHERE routine_id=?",
                (time.time(), routine_id),
            )
            if cursor.rowcount == 0:
                raise RoutineError(404, "routine_not_found", f"例程不存在：{routine_id}")
            self._conn.commit()
        return self.get_routine(routine_id) or {}

    def rotate_webhook_secret(self, routine_id: str) -> Dict[str, Any]:
        """轮换 webhook 密钥（P3）：生成新密钥，只返回一次明文（不落盘）。

        返回 {"routine": ..., "webhook_secret": "<新密钥，只显示这一次>"}；
        旧密钥立即失效。调用方须把新密钥交给调用方保存，丢了只能再轮换。
        """
        routine_id = routine_id_or_none(routine_id)
        if routine_id is None:
            raise RoutineError(404, "routine_not_found", "例程不存在")
        secret = generate_webhook_secret()
        digest = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE routines SET webhook_secret_hash=?, updated_at=?"
                " WHERE routine_id=?",
                (digest, time.time(), routine_id),
            )
            if cursor.rowcount == 0:
                raise RoutineError(404, "routine_not_found", f"例程不存在：{routine_id}")
            self._conn.commit()
        return {"routine": self.get_routine(routine_id) or {}, "webhook_secret": secret}

    # ── 运行记录 ──

    def record_run(self, *, routine_id: str, trigger: str, reason: str,
                   status: str, result_text: str = "", error: str = "",
                   artifacts: Optional[Sequence[str]] = None,
                   tokens_used: int = 0, plan_id: str = "",
                   started_at: float, ended_at: float) -> Dict[str, Any]:
        # 运行记录判定（routine-check）：未知 status/tokens 垃圾/
        # inf 时刻此前崩 int() 或原样落盘毒化汇总；结果/错误
        # 文本清洗有界（失败记录不能因文本形状记不上）。
        routine_id = routine_id_or_none(routine_id)
        trigger = routine_label_or_none(trigger, "source")
        plan_id = (routine_id_or_none(plan_id)
                   if isinstance(plan_id, str) and plan_id.strip()
                   else "" if plan_id in (None, "") else None)
        judged_tokens = tokens_or_none(tokens_used)
        judged_artifacts = artifacts_or_none(artifacts)
        started = epoch_or_none(started_at)
        ended = epoch_or_none(ended_at)
        if (routine_id is None or not trigger or plan_id is None
                or type(status) is not str
                or status not in RUN_STATUSES or judged_tokens is None
                or judged_artifacts is None or started is None
                or ended is None or ended < started):
            raise RoutineError(422, "bad_run", "运行记录不合法")
        tokens_used = judged_tokens
        artifacts = judged_artifacts
        started_at, ended_at = started, ended
        reason = clean_run_text(reason, 2000)
        result_text = clean_run_text(result_text, 20000)
        error = clean_run_text(error, 20000)
        run_id = _new_id("rrun")
        with self._lock:
            self._conn.execute(
                "INSERT INTO routine_runs(run_id, routine_id, trigger, reason, status,"
                " result_text, error, artifacts_json, tokens_used, plan_id,"
                " started_at, ended_at, duration_ms)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    run_id, routine_id, trigger, reason, status, result_text, error,
                    _dumps(artifacts), tokens_used, plan_id,
                    started_at, ended_at,
                    max(0, int((ended_at - started_at) * 1000)),
                ),
            )
            self._conn.commit()
        record = self.get_run(run_id) or {}
        # 任务合一（2026-12-21）：调度器只管触发，运行记录挂同一
        # 统一台账（source=routine，run_id 作 task_id，幂等键即
        # run_id 不重复建）；同步失败不拖垮例程执行。
        try:
            from src.gateway.task_ledger import get_task_ledger

            routine = self.get_routine(routine_id) or {}
            get_task_ledger().sync_view_task(
                task_id=run_id,
                title=str(routine.get("name") or routine_id),
                description=str(result_text or error or reason or ""),
                owner_account_id=str(routine.get("owner_account_id") or ""),
                space_id=routine.get("space_id"),
                status=status, source="routine",
                created_at=started_at, updated_at=ended_at,
                artifacts=artifacts)
        except Exception:  # noqa: BLE001
            logger.exception("routine run ledger sync failed: %s", run_id)
        return record

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        run_id = routine_id_or_none(run_id)
        if run_id is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM routine_runs WHERE run_id=?", (run_id,)
            ).fetchone()
        if row is None:
            return None
        return _run_row_view(row)

    def list_runs(self, routine_id: str, *, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        routine_id = routine_id_or_none(routine_id)
        if routine_id is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM routine_runs WHERE routine_id=?"
                " ORDER BY started_at DESC, run_id DESC LIMIT ? OFFSET ?",
                (routine_id, *clamp_page(limit, offset)),
            ).fetchall()
        return [_run_row_view(row) for row in rows]

    def recent_failures(self, *, owners: Optional[Sequence[str]] = None,
                        since: Optional[float] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """最近失败的运行（角标与通知用）。"""
        if since is None:
            moment = time.time() - 7 * 24 * 3600
        else:
            judged_since = epoch_or_none(since)
            if judged_since is None:
                return []
            moment = judged_since
        owner_clause = ""
        params: List[Any] = [moment]
        if owners is not None:
            judged_owners = owners_or_none(owners)
            if not judged_owners:
                return []
            # Owner filter in SQL: other owners' failures must
            # not eat the limit hiding this owner's (the old
            # post-limit filter did exactly that).
            placeholders = ", ".join("?" for _ in judged_owners)
            owner_clause = (
                f" AND t.owner_account_id IN ({placeholders})")
            params.extend(judged_owners)
        params.append(clamp_limit(limit))
        with self._lock:
            rows = self._conn.execute(
                "SELECT r.* FROM routine_runs r JOIN routines t ON t.routine_id = r.routine_id"
                " WHERE r.status='failed' AND r.started_at >= ?"
                + owner_clause
                + " ORDER BY r.started_at DESC LIMIT ?",
                params,
            ).fetchall()
        return [_run_row_view(row) for row in rows]

    # ── 全局暂停 ──

    def get_paused_all(self) -> bool:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM routine_settings WHERE key='paused_all'"
            ).fetchone()
        return row is not None and str(row["value"]) == "1"

    def set_paused_all(self, paused: bool) -> bool:
        paused = _judged_flag(paused, "paused_all")
        with self._lock:
            self._conn.execute(
                "INSERT INTO routine_settings(key, value) VALUES('paused_all', ?)"
                " ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                ("1" if paused else "0",),
            )
            self._conn.commit()
        return paused


_routines_lock = threading.Lock()
_routine_store: Optional[RoutineStore] = None


def get_routine_store(path: Optional[str] = None) -> RoutineStore:
    global _routine_store
    if path is not None:
        return RoutineStore(path)
    with _routines_lock:
        if _routine_store is None:
            _routine_store = RoutineStore()
        return _routine_store


def reset_routine_store() -> None:
    global _routine_store
    with _routines_lock:
        if _routine_store is not None:
            try:
                _routine_store.close()
            except Exception:  # noqa: BLE001
                pass
            _routine_store = None


# ── 聊天通知 ─────────────────────────────────────────────────

def _default_session_principal() -> str:
    """Hughes 的默认聊天会话键（与 src/gateway/chat.py 的取法一致：
    有旧数据沿用旧键，否则用新键）。"""
    try:
        from src.kernels.identity import get_identity_manager

        node = get_identity_manager().account_root()
        root = normalize_principal(node.principal) if node is not None else None
    except Exception:  # noqa: BLE001 - 身份未就绪时按无根处理
        root = None
    from src.ai.conversation_store import get_conversation_store

    store = get_conversation_store()
    candidates = []
    if root:
        candidates.append(f"jarvis-{root}-default")
        candidates.append(f"jarvis-{HUMAN_ID_PREFIX}{root}-default")
    candidates.append("jarvis-default")
    for candidate in candidates:
        try:
            if store.has_rows(candidate):
                return candidate
        except Exception:  # noqa: BLE001 - 查不到就当没有
            continue
    return candidates[0]


def notify_chat(text: str) -> bool:
    """往默认聊天会话里追加一句贾维斯的话。失败返回 False（不抛错、不阻断运行记录）。"""
    try:
        from src.ai.conversation_store import get_conversation_store

        store = get_conversation_store()
        principal = _default_session_principal()
        turn = store.get_last_turn(principal) + 1
        store.append(principal, turn, "assistant", text)
        return True
    except Exception:  # noqa: BLE001 - 通知失败不能拖垮例程本身
        logger.warning("routine chat notify failed", exc_info=True)
        return False


def audit_routine_event(action: str, *, principal_id: str, outcome: str,
                        details: Dict[str, Any], correlation_id: str) -> None:
    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        log_event(
            AuditEventType.STATE_CHANGE,
            principal_id or "system",
            AuditScope.L1,
            outcome,
            {"action": action, **details},
            correlation_id=correlation_id,
        )
    except Exception:  # noqa: BLE001 - 审计写不进去不能拖垮例程
        logger.warning("routine audit failed: %s", action)


# 历史名别名：与 audit_routine_event 同一函数对象（backend-five14）。
_audit = audit_routine_event


def validate_plan_steps(raw: Any) -> List[Dict[str, Any]]:
    """计划步骤校验（与 src/gateway/plans.py 同一套规则：队长 + 4 个固定角色）。

    判定在 TS 核心（routine-config plan_steps）；本适配器只采
    条目结构探针/在位布尔/枚举等值探针/转换错误 outcome 作
    typed facts，标题/内容原文不进 IPC 本地回填。
    """
    is_list = type(raw) is list
    length = len(raw) if is_list else 0
    errors: dict[tuple, BaseException] = {}
    items: list[dict[str, Any]] = []
    local_steps: list[dict[str, Any]] = []
    if is_list and 0 < length <= 50:
        for index, item in enumerate(raw):
            fact: dict[str, Any] = {
                "is_dict": type(item) is dict,
                "conv_error_fact": "",
                "title_present": False, "what_present": False,
                "assignee_probe": -1, "risk_probe": -1,
                "targets_ok": False,
            }
            local: dict[str, Any] = {}
            if fact["is_dict"]:
                converted: dict[str, str] = {}
                from src.common.routine_value import (
                    _secret, _secret_key, _shadow_key)
                _step_keys = {
                    "title", "what", "assignee", "risk", "targets",
                    "bot_id", "tool", "expected_impact", "reversible",
                    "rollback_note", "approval_required"}
                for _key in dict.keys(item):
                    if type(_key) is not str or _secret_key(_key) or (
                            _shadow_key(_key) in {
                                _shadow_key(k) for k in _step_keys}
                            and _key not in _step_keys):
                        fact["conv_error_fact"] = "title"
                        errors[("title", index)] = RoutineError(
                            422, "bad_step", "步骤字段不合法")
                        break
                for key, default in (("title", ""), ("what", ""),
                                     ("assignee", ""), ("risk", "low")):
                    if fact["conv_error_fact"]:
                        break
                    try:
                        _value = dict.get(item, key)
                        if _value is not None and type(_value) is not str:
                            raise RoutineError(
                                422, "bad_step", "步骤字段必须是文字")
                        converted[key] = (_value or default).strip()
                        if converted[key] and _secret(converted[key]):
                            raise RoutineError(
                                422, "bad_step", "步骤不能含密钥")
                    except BaseException as err:  # noqa: BLE001
                        fact["conv_error_fact"] = key
                        errors[(key, index)] = err
                        break
                if not fact["conv_error_fact"]:
                    fact["title_present"] = bool(converted["title"])
                    fact["what_present"] = bool(converted["what"])
                    fact["assignee_probe"] = (
                        PLAN_ROLES.index(converted["assignee"])
                        if converted["assignee"] in PLAN_ROLES else -1)
                    fact["risk_probe"] = (
                        ("low", "medium", "high").index(converted["risk"])
                        if converted["risk"] in ("low", "medium", "high")
                        else -1)
                    local.update(converted)
                    checks_pass = (
                        fact["title_present"] and fact["what_present"]
                        and fact["assignee_probe"] >= 0
                        and fact["risk_probe"] >= 0)
                    if checks_pass:
                        try:
                            targets = dict.get(item, "targets") or []
                        except BaseException as err:  # noqa: BLE001
                            fact["conv_error_fact"] = "targets"
                            errors[("targets", index)] = err
                            targets = []
                        if not fact["conv_error_fact"]:
                            fact["targets_ok"] = (
                                type(targets) is list
                                and len(targets) <= 100
                                and all(type(t) is str
                                        and len(t) <= 1000
                                        and not _secret(t)
                                        for t in targets))
                            if fact["targets_ok"]:
                                out: dict[str, Any] = {
                                    "title": converted["title"],
                                    "what": converted["what"],
                                    "assignee": converted["assignee"],
                                }
                                # 可选 bot_id：与 gateway/plans.py 同口径，
                                # 步骤 blocked 归属员工的唯一确证；
                                # assignee 固定角色不猜员工。
                                for key in ("bot_id", "tool"):
                                    try:
                                        _value = dict.get(item, key)
                                        if _value is not None and type(_value) is not str:
                                            raise RoutineError(
                                                422, "bad_step",
                                                "步骤字段必须是文字")
                                        out[key] = (_value or "").strip()
                                        if out[key] and _secret(out[key]):
                                            raise RoutineError(
                                                422, "bad_step",
                                                "步骤不能含密钥")
                                    except BaseException as err:  # noqa: BLE001
                                        fact["conv_error_fact"] = key
                                        errors[(key, index)] = err
                                        break
                                if not fact["conv_error_fact"]:
                                    out["risk"] = converted["risk"]
                                    try:
                                        _value = dict.get(
                                            item, "expected_impact")
                                        if _value is not None and type(_value) is not str:
                                            raise RoutineError(
                                                422, "bad_step",
                                                "步骤字段必须是文字")
                                        out["expected_impact"] = (
                                            _value or "").strip()
                                        if out["expected_impact"] and _secret(
                                                out["expected_impact"]):
                                            raise RoutineError(
                                                422, "bad_step",
                                                "步骤不能含密钥")
                                    except BaseException as err:  # noqa: BLE001
                                        fact["conv_error_fact"] = (
                                            "expected_impact")
                                        errors[("expected_impact",
                                                index)] = err
                                if not fact["conv_error_fact"]:
                                    try:
                                        out["targets"] = list(targets)
                                    except BaseException as err:  # noqa: BLE001
                                        fact["conv_error_fact"] = "targets"
                                        errors[("targets", index)] = err
                                if not fact["conv_error_fact"]:
                                    try:
                                        _flag = dict.get(
                                            item, "reversible", True)
                                        if type(_flag) is bool:
                                            out["reversible"] = _flag
                                        elif type(_flag) is int and _flag in (0, 1):
                                            out["reversible"] = bool(_flag)
                                        else:
                                            raise RoutineError(
                                                422, "bad_step",
                                                "reversible 只能是开或关")
                                    except BaseException as err:  # noqa: BLE001
                                        fact["conv_error_fact"] = "reversible"
                                        errors[("reversible", index)] = err
                                if not fact["conv_error_fact"]:
                                    try:
                                        _value = dict.get(
                                            item, "rollback_note")
                                        if _value is not None and type(_value) is not str:
                                            raise RoutineError(
                                                422, "bad_step",
                                                "步骤字段必须是文字")
                                        out["rollback_note"] = (
                                            _value or "").strip()
                                        if out["rollback_note"] and _secret(
                                                out["rollback_note"]):
                                            raise RoutineError(
                                                422, "bad_step",
                                                "步骤不能含密钥")
                                    except BaseException as err:  # noqa: BLE001
                                        fact["conv_error_fact"] = (
                                            "rollback_note")
                                        errors[("rollback_note",
                                                index)] = err
                                if not fact["conv_error_fact"]:
                                    try:
                                        _flag = dict.get(
                                            item, "approval_required", False)
                                        if type(_flag) is bool:
                                            out["approval_required"] = _flag
                                        elif type(_flag) is int and _flag in (0, 1):
                                            out["approval_required"] = bool(_flag)
                                        else:
                                            raise RoutineError(
                                                422, "bad_step",
                                                "approval_required 只能是开或关")
                                    except BaseException as err:  # noqa: BLE001
                                        fact["conv_error_fact"] = (
                                            "approval_required")
                                        errors[("approval_required",
                                                index)] = err
                                local = out
            items.append(fact)
            local_steps.append(local)
            if (not fact["is_dict"] or fact["conv_error_fact"]
                    or not fact["title_present"]
                    or not fact["what_present"]
                    or fact["assignee_probe"] < 0
                    or fact["risk_probe"] < 0
                    or not fact["targets_ok"]):
                break
    verdict = _routine_config_judge("plan_steps", {
        "is_list": is_list, "length": length, "items": items})
    outcome = verdict.get("outcome")
    if outcome == "ok":
        return local_steps
    if outcome == "error":
        _raise_verdict_error(verdict, errors)
    if outcome == "empty_steps":
        raise RoutineError(422, "empty_steps", "计划至少要有一个步骤")
    if outcome == "too_many_steps":
        raise RoutineError(422, "too_many_steps", "计划最多 50 步，先拆小再派")
    index = int(verdict.get("index", 0))
    kind = str(verdict.get("kind") or "")
    messages = {
        "not_dict": f"第 {index + 1} 步不是一个步骤对象",
        "no_title": f"第 {index + 1} 步没有标题",
        "no_what": f"第 {index + 1} 步没有写要干什么",
        "bad_assignee": f"第 {index + 1} 步的执行人只能是队长或 4 个固定角色",
        "bad_risk": f"第 {index + 1} 步的风险只能是 low/medium/high",
        "bad_targets": f"第 {index + 1} 步的目标清单必须是字符串列表",
    }
    raise RoutineError(422, "bad_step", messages.get(kind, "步骤不合法"))


def resolve_agent_bot_id(agent_bot: Any, owner_account_id: Any) -> str:
    """把派活方写的 agent_bot（员工编号或名字）确证成员工 ID。

    mascot-live 写入方口径：只有在 owner 可见的 workbench 员工里
    id 精确命中、或名字唯一命中，才算确证归属并回员工 ID；空、
    无命中、重名多命中、员工已归档（list_bots 默认隐藏）一律回
    空串——不能确证就不猜，步骤 bot_id 保持空、blocked 不发事件。
    解析失败（存储不可用）同样回空，不拖垮建计划本身。
    """
    wanted = (agent_bot if type(agent_bot) is str else "").strip()
    owner = (owner_account_id
             if type(owner_account_id) is str else "").strip()
    if not wanted or not owner:
        return ""
    try:
        from src.workbench.store import get_workbench_store

        bots = get_workbench_store().list_bots([owner])
    except Exception:  # noqa: BLE001 - 确证不了就不写，不猜
        logger.warning("agent_bot resolve failed", exc_info=True)
        return ""
    rows = [b for b in bots if type(b) is dict] \
        if type(bots) in (list, tuple) else []
    for bot in rows:
        if bot.get("id") == wanted and type(bot.get("id")) is str:
            return wanted
    named = [bot.get("id") for bot in rows
             if type(bot.get("name")) is str
             and bot.get("name").strip() == wanted
             and type(bot.get("id")) is str and bot.get("id")]
    return named[0] if len(named) == 1 else ""


def stamp_plan_steps_bot_id(steps: List[Dict[str, Any]],
                            bot_id: str) -> List[Dict[str, Any]]:
    """把确证的员工 ID 写入步骤 bot_id（只填空，不覆盖显式值）。"""
    clean = str(bot_id or "").strip()
    if clean:
        for step in steps:
            if isinstance(step, dict) and not str(step.get("bot_id") or "").strip():
                step["bot_id"] = clean
    return steps


# ── 执行 ─────────────────────────────────────────────────────

def _cron_interval_seconds(routine: Dict[str, Any]) -> Optional[float]:
    """两次到点之间的秒数（由 cron 表达式算出）；算不出来返回 None。"""
    try:
        cron = CronSchedule(str(routine.get("schedule") or ""))
        tz = resolve_timezone(str(routine.get("timezone") or "Asia/Shanghai"))
        nxt = float(routine.get("next_run_at") or 0)
        start = datetime.fromtimestamp(nxt, tz=timezone.utc)
        following = cron.next_after(start, tz)
        return max(0.0, (following - start).total_seconds())
    except (RoutineError, ValueError, OverflowError, OSError):
        return None


def decide_missed_run(routine: Dict[str, Any], now: float) -> str:
    """定时任务错过规则（第 8 项）：判定唯一权威是双引擎 TS 核心
    （routines-schedule missed_run）——``"due"`` 没错过正常跑；
    ``"catch_up_once"`` 只错过一次（≤1.5 个周期）补做一次；
    ``"skip"`` 过期/连续错过多次跳过，绝不攒一堆补做。周期长度
    仍由 croniter 日历匹配算出作快照输入（日历匹配分工不变）。
    TS 核心不可用时 fail-closed 返回 ``"skip"``（记 skipped，
    不回落 Python 判定）。"""
    from src.dual_engine.routines import default_client, routine_space_id

    if type(routine) is not dict:
        return "skip"
    next_run = routine.get("next_run_at")
    interval = _cron_interval_seconds(routine) if next_run is not None else None
    try:
        return default_client().missed_run(
            routine_space_id(routine),
            next_run_ms=(None if next_run is None
                         else int(round(float(next_run) * 1000))),
            now_ms=int(round(float(now) * 1000)),
            interval_ms=(None if interval is None
                         else int(round(interval * 1000))))
    except Exception as exc:  # noqa: BLE001 - fail closed, no local copy
        logger.warning(
            "routine %s missed-run core unavailable (%s); "
            "skipping (fail closed)", routine.get("routine_id"), exc)
        return "skip"


def _routine_cost_price_per_1k() -> Optional[float]:
    """例程花费换算用的每 1K token 价：模型配置中心默认模型的注册表价。

    无默认模型 / 默认模型未定价 → None（调用方按「成本未知」处理，
    绝不按 0 元入账；与 budget.py 的 cost_complete 口径一致）。
    """
    try:
        from src.ai.model_config import get_model_config_store
        from src.models.registry import get_model_registry

        store = get_model_config_store()
        records = store.list_models()
        default = next((r for r in records if r.get("is_default")), None)
        if default is None:
            return None
        name = str(default.get("model") or "").strip()
        if not name:
            return None
        metadata = get_model_registry().get_model(name)
        if metadata is None:
            return None
        return float(metadata.estimated_cost_per_1k)
    except Exception:  # noqa: BLE001 - 定价读不到按未知处理，不拖垮例程触发
        logger.warning("routine spend: default model price unavailable", exc_info=True)
        return None


def routine_spend(store: "RoutineStore", routine: Dict[str, Any],
                  *, now: Optional[float] = None) -> Dict[str, Any]:
    """本期例程花费视图（v1.0 301）。

    token 口径 = 本周期内运行记录的 tokens_used 之和（唯一例程级实测
    口径；仅 agent_goal 动作回填 token，其余动作为 0，视图如实写出）；
    成本 = token / 1000 × 默认模型价；无价时 cost=None、cost_complete=False，
    上限不可比（exceeded=False，note 明说），绝不按 0 元判「未超」。
    """
    # 周期起止复用员工预算的同一口径（day/week/month，本地时区）。
    from src.ai.budget import _period_bounds as _budget_period_bounds
    from src.ai.budget import _window_key as _budget_window_key

    period = str(routine.get("cost_period") or "day").strip().lower()
    if period not in COST_PERIODS:
        period = "day"
    moment = float(now if now is not None else time.time())
    start, end = _budget_period_bounds(period, datetime.fromtimestamp(moment))
    start_ts = start.timestamp()
    with store._lock:
        row = store._conn.execute(
            "SELECT COALESCE(SUM(tokens_used), 0) FROM routine_runs"
            " WHERE routine_id=? AND started_at >= ?",
            (str(routine.get("routine_id") or ""), start_ts),
        ).fetchone()
    tokens = int(row[0] or 0) if row is not None else 0
    price = _routine_cost_price_per_1k()
    cost = round(tokens / 1000.0 * price, 6) if price is not None else None
    limit = routine.get("cost_limit")
    from src.common.money_amount import finite_nonnegative
    limit_value = None if limit is None else finite_nonnegative(limit)
    # Stored invalid limit (inf/negative/garbage/bool, hand-edited
    # or legacy) fails closed as exceeded: float(limit) used to
    # crash the scheduler tick on garbage and inf never triggered
    # (limit-check 2026-12-26). Unset (None) stays unlimited.
    limit_invalid = limit is not None and limit_value is None
    exceeded = bool(
        limit_invalid
        or (limit_value is not None and cost is not None
            and cost >= limit_value)
    )
    note = ""
    if limit_invalid:
        note = (
            "费用上限存的值不合法，已按超上限跳过本次执行："
            "去例程页重新设一个有限非负上限，或取消上限。"
        )
    elif limit_value is not None and cost is None:
        note = (
            "费用上限无法完全核算：默认模型暂无价格，"
            "本期 token 未换算成费用，上限本次未强制。"
        )
    return {
        "routine_id": str(routine.get("routine_id") or ""),
        "period": period,
        "period_label": COST_PERIOD_LABELS.get(period, period),
        "window": _budget_window_key(period, datetime.fromtimestamp(moment)),
        "period_start": start.isoformat(timespec="seconds"),
        "next_reset_at": end.isoformat(timespec="seconds"),
        "tokens_used": tokens,
        "estimated_cost_usd": cost,
        "cost_complete": price is not None,
        "price_per_1k_tokens": price,
        "cost_limit": limit_value,
        "limit_invalid": limit_invalid,
        "exceeded": exceeded,
        "note": note,
    }


#: 每天早上 8 点待办汇总例程的名字（按名字＋账号去重，只建一条）。
DIGEST_ROUTINE_NAME = "每天早上 8 点待办汇总"
DIGEST_ROUTINE_SCHEDULE = "0 8 * * *"
DIGEST_ROUTINE_TIMEZONE = "America/Tijuana"


def _digest_date(epoch: float):
    """epoch 在 digest 时区（例程自身时区）的日历日。

    digest 例程按 America/Tijuana 排程，「今天/明天」就必须按同一
    时区切日；按 UTC 切会在晚间把今天算成明天、漏掉今晚到点的
    例程与白天办完的任务。
    """
    judged = digest_epoch_or_none(epoch)
    if judged is None:
        return datetime.fromtimestamp(
            0, tz=resolve_timezone(DIGEST_ROUTINE_TIMEZONE)).date()
    return datetime.fromtimestamp(
        judged, tz=resolve_timezone(DIGEST_ROUTINE_TIMEZONE)).date()


def _digest_today():
    return _digest_date(time.time())


def build_daily_digest_text(store: "RoutineStore", owner_account_id: str) -> str:
    """今天待办的结果汇总（只报结果，不推过程）。

    内容来自真实记录：今天到点的例程＋最近失败/跳过的运行；没有就是
    老实的“今天没有待办”，不编。
    """
    lines = ["今天的待办汇总："]
    today = _digest_today()
    try:
        routines = store.list_routines(owners=[str(owner_account_id)], limit=100)
    except Exception:  # noqa: BLE001 - 例程库读不到时汇总里如实说
        return "今天的待办汇总：例程列表读不出来，汇总没算成，请稍后再看。"
    routines = [r for r in digest_rows(routines)
                if digest_owner_ok(r, str(owner_account_id))]
    due = []
    for routine in routines:
        if digest_word(routine.get("action_kind"),
                       (ACTION_DAILY_DIGEST,)) == ACTION_DAILY_DIGEST:
            continue
        nxt = digest_epoch_or_none(routine.get("next_run_at"))
        if nxt is not None and _digest_date(nxt) == today:
            due.append(digest_text(routine.get("name"),
                                   digest_text(routine.get("routine_id"))))
    if due:
        lines.append("今天要跑的例程：" + "、".join(due))
    failed: List[str] = []
    for routine in routines:
        if digest_word(routine.get("action_kind"),
                       (ACTION_DAILY_DIGEST,)) == ACTION_DAILY_DIGEST:
            continue
        try:
            runs = store.list_runs(str(routine.get("routine_id")), limit=5)
        except Exception:  # noqa: BLE001
            continue
        for run in digest_rows(runs):
            if digest_word(run.get("status"),
                           ("failed", "skipped")) is not None:
                failed.append(
                    f"· {digest_text(routine.get('name'), digest_text(routine.get('routine_id')))}："
                    f"{digest_text(run.get('result_text')) or digest_text(run.get('error')) or digest_text(run.get('status'))}"
                )
                break
    if failed:
        lines.append("最近没跑成的：")
        lines.extend(failed[:5])
    if len(lines) == 1:
        lines.append("今天没有待办。")
    return "\n".join(lines)


def _missed_time_text(routine: Dict[str, Any], ts: Any) -> str:
    """错过到点的可读时间（例程自身时区，失败回 UTC）。"""
    judged = digest_epoch_or_none(ts)
    if judged is None:
        return "时间未知"
    try:
        tz = resolve_timezone(digest_text(routine.get("timezone"),
                                          "Asia/Shanghai"))
        return datetime.fromtimestamp(judged, tz=tz).strftime("%m-%d %H:%M")
    except Exception:  # noqa: BLE001 - 时区坏了也不让汇总发不出去
        return datetime.fromtimestamp(judged, tz=timezone.utc).strftime(
            "%m-%d %H:%M UTC"
        )


def send_missed_routines_digest(
    store: Optional["RoutineStore"] = None,
    *,
    now: Optional[float] = None,
    notify: Any = None,
) -> Dict[str, Any]:
    """开机错过例程汇总（R4 F-9061）：把停机期间错过的定时例程合并成一次通知。

    与提醒汇总（``jarvis.reminder.digest``，见 ``src/tasks/reminders.py``）
    同形：恰好一条、只报"有 N 条错过 + 最近一条 + 去哪看明细"，不逐条
    弹、不洪水。只通知、不执行：一次性例程的单次补做、每日/每周的等
    下一到点，仍由 ``RoutineRunner.run_due`` 的错过规则决定。

    去重：occurrence 键 = 同一批（例程 id + 错过到点）的哈希，落盘认领；
    同一批重启不重发；run_due 推进 next_run_at 后，下一批是新的键。
    通知发送失败时撤回认领（下次开机重试），绝不"记了已发、用户没收到"。
    无错过例程时返回 skipped，不发空汇总。
    """
    store = store or get_routine_store()
    moment = digest_epoch_or_none(now) if now is not None else time.time()
    if moment is None:
        return {"status": "skipped", "reason": "invalid clock"}
    missed: List[Dict[str, Any]] = []
    seen_missed = set()
    for routine in digest_rows(store.list_routines(limit=500)):
        if digest_word(routine.get("trigger_type"),
                       (TRIGGER_SCHEDULE,)) != TRIGGER_SCHEDULE:
            continue
        if routine.get("enabled") is not True and not (type(routine.get("enabled")) is int and routine.get("enabled") == 1):
            continue
        nxt = digest_epoch_or_none(routine.get("next_run_at"))
        if nxt is None or nxt >= moment:
            continue
        identity = (digest_text(routine.get("routine_id")).casefold(),
                    nxt)
        if identity in seen_missed:
            continue
        seen_missed.add(identity)
        missed.append(routine)
    if not missed:
        return {"status": "skipped", "reason": "nothing missed"}
    missed.sort(key=lambda r: digest_epoch_or_none(r.get("next_run_at")) or 0)
    fingerprint = "|".join(
        f"{digest_text(r.get('routine_id'))}@{(digest_epoch_or_none(r.get('next_run_at')) or 0):.0f}"
        for r in missed
    )
    # 非安全用途：只作同批错过例程的去重指纹，不作认证/完整性校验；
    # usedforsecurity=False 保摘要不变、已认领的 occurrence 键不漂移。
    occurrence = (
        "missed:"
        + hashlib.sha1(fingerprint.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]
    )
    if not store.claim_missed_digest(occurrence):
        return {"status": "skipped", "reason": "duplicate digest"}

    count = len(missed)
    latest = missed[-1]
    latest_name = digest_text(latest.get("name"), digest_text(latest.get("routine_id")))
    latest_time = _missed_time_text(latest, latest.get("next_run_at"))
    lines = [
        "贾维斯提醒：错过的例程",
        f"你有 {count} 条错过的例程。最近一条：{latest_name}"
        f"（{latest_time}）。明细可在例程页的运行记录里查看。",
    ]
    for routine in missed[:5]:
        name = digest_text(routine.get("name"), digest_text(routine.get("routine_id")))
        lines.append(
            f"· {name}（错过 {_missed_time_text(routine, routine.get('next_run_at'))}）"
        )
    if count > 5:
        lines.append(f"· 等共 {count} 条。")
    text = "\n".join(lines)

    sender = notify if notify is not None else notify_chat
    try:
        ok = bool(sender(text))
    except Exception:  # noqa: BLE001 - 通知异常按发送失败处理
        ok = False
    if not ok:
        store.release_missed_digest(occurrence)
        logger.warning("开机错过例程汇总发送失败（%d 条），下次开机重试", count)
        return {"status": "failed", "reason": "notify failed", "count": count}
    _audit(
        "routine.missed_digest",
        principal_id="system",
        outcome="success",
        details={"count": count, "occurrence": occurrence},
        correlation_id=occurrence,
    )
    return {"status": "digested", "count": count, "occurrence": occurrence}


def _ensure_digest_routine(
    store: Optional["RoutineStore"],
    *,
    owner_account_id: str,
    created_by: str,
    name: str,
    schedule: str,
    timezone_name: str,
    action_kind: str,
) -> Dict[str, Any]:
    """digest 例程 ensure 唯一实现（backend-five21 早/晚两份收一）。

    走现有例程机制，不新造定时系统；已存在就直接返回那条，不重复建。
    默认开；设置里关就是把这条例程停用（``enabled=0``）。
    """
    store = store or get_routine_store()
    for routine in store.list_routines(owners=[str(owner_account_id)], limit=500):
        if (
            str(routine.get("action_kind") or "") == action_kind
            and routine.get("trigger_type") == TRIGGER_SCHEDULE
        ):
            return routine
    return store.create_routine(
        name=name,
        owner_account_id=str(owner_account_id),
        created_by=str(created_by),
        trigger_type=TRIGGER_SCHEDULE,
        schedule=schedule,
        timezone_name=timezone_name,
        action_kind=action_kind,
        action_text="",
        plan_title="",
        plan_goal="",
        plan_steps=[],
    )


def ensure_morning_digest_routine(
    store: Optional["RoutineStore"] = None,
    *,
    owner_account_id: str,
    created_by: str,
) -> Dict[str, Any]:
    """确保“每天早上 8 点待办汇总”例程存在（第 19 项）。

    走现有例程机制，不新造定时系统；已存在就直接返回那条，不重复建。
    默认开；设置里关就是把这条例程停用（``enabled=0``）。
    """
    return _ensure_digest_routine(
        store,
        owner_account_id=owner_account_id,
        created_by=created_by,
        name=DIGEST_ROUTINE_NAME,
        schedule=DIGEST_ROUTINE_SCHEDULE,
        timezone_name=DIGEST_ROUTINE_TIMEZONE,
        action_kind=ACTION_DAILY_DIGEST,
    )


#: 每天晚上 9 点今日小结例程的名字（按名字＋账号去重，只建一条）。
EVENING_DIGEST_ROUTINE_NAME = "每天晚上 9 点今日小结"
EVENING_DIGEST_ROUTINE_SCHEDULE = "0 21 * * *"
EVENING_DIGEST_ROUTINE_TIMEZONE = "America/Tijuana"

#: 到点提醒休息的两条例程（按名字＋账号去重，各只建一条；默认开）。
REST_REMINDER_ROUTINES = (
    ("午饭提醒", "0 12 * * *"),
    ("熬夜提醒", "0 23 * * *"),
)
REST_REMINDER_TIMEZONE = "America/Tijuana"


def build_evening_digest_text(store: "RoutineStore", owner_account_id: str) -> str:
    """晚上今日小结：办了几件、卡住哪件、明天有什么。

    数字只从真实台账出：今天完成的任务数、卡住（失败/等人）的任务、
    明天到点的例程。没办的就是 0，不编。
    """
    lines = ["今天的小结："]
    done_today = 0
    stuck: List[str] = []
    try:
        from src.gateway.task_ledger import TaskLedger

        from src.gateway.space_guard import (
            viewer_visible_space_ids_for_principal)

        page = TaskLedger().list_tasks(
            owners=[str(owner_account_id)], limit=500,
            visible_space_ids=viewer_visible_space_ids_for_principal(
                str(owner_account_id)))
        items = digest_rows(page.get("items", [])) \
            if type(page) is dict else []
        today = _digest_today()
        for task in items:
            completed = task.get("completed_at")
            if type(completed) is str and completed:
                from src.common.iso_time import iso_epoch_or_none

                epoch = iso_epoch_or_none(completed)
                if epoch is not None and _digest_date(epoch) == today:
                    done_today += 1
            if digest_word(task.get("status"), ("failed",)) == "failed" or task.get("human_hold") is True:
                stuck.append(digest_text(task.get("title"),
                                         digest_text(task.get("task_id"))))
    except Exception:  # noqa: BLE001 - 台账读不到时如实说，不编数字
        return "今天的小结：任务台账读不出来，小结没算成，请稍后再看。"
    lines.append(f"今天办完了 {done_today} 件。")
    if stuck:
        lines.append("卡住的：")
        lines.extend(f"· {title}" for title in stuck[:5])
    else:
        lines.append("没有卡住的。")
    try:
        routines = store.list_routines(owners=[str(owner_account_id)], limit=100)
        tomorrow = _digest_today() + timedelta(days=1)
        due = []
        for routine in digest_rows(routines):
            if not digest_owner_ok(routine, str(owner_account_id)):
                continue
            if digest_word(routine.get("action_kind"),
                           (ACTION_DAILY_DIGEST,
                            ACTION_EVENING_DIGEST)) is not None:
                continue
            nxt = digest_epoch_or_none(routine.get("next_run_at"))
            if nxt is not None and _digest_date(nxt) == tomorrow:
                due.append(digest_text(routine.get("name"),
                                       digest_text(routine.get("routine_id"))))
        if due:
            lines.append("明天要跑的：" + "、".join(due))
        else:
            lines.append("明天暂时没有到点的例程。")
    except Exception:  # noqa: BLE001 - 例程读不到不影响前面的小结
        lines.append("明天的例程没读出来，请明天早上看待办汇总。")
    return "\n".join(lines)


def ensure_evening_digest_routine(
    store: Optional["RoutineStore"] = None,
    *,
    owner_account_id: str,
    created_by: str,
) -> Dict[str, Any]:
    """确保“每天晚上 9 点今日小结”例程存在（A2b 第 14 项）。

    走现有例程机制，不新造定时系统；已存在就直接返回那条，不重复建。
    默认开；设置里关就是把这条例程停用（``enabled=0``）。
    """
    return _ensure_digest_routine(
        store,
        owner_account_id=owner_account_id,
        created_by=created_by,
        name=EVENING_DIGEST_ROUTINE_NAME,
        schedule=EVENING_DIGEST_ROUTINE_SCHEDULE,
        timezone_name=EVENING_DIGEST_ROUTINE_TIMEZONE,
        action_kind=ACTION_EVENING_DIGEST,
    )


def ensure_rest_reminder_routines(
    store: Optional["RoutineStore"] = None,
    *,
    owner_account_id: str,
    created_by: str,
) -> List[Dict[str, Any]]:
    """确保“到点提醒休息”两条例程存在（A2b 第 12 项）：午饭 12:00、
    熬夜 23:00。已存在就直接返回，不重复建；默认开，设置里能关。
    """
    store = store or get_routine_store()
    rest = [
        r
        for r in store.list_routines(owners=[str(owner_account_id)], limit=500)
        if str(r.get("action_kind") or "") == ACTION_REST_REMINDER
    ]
    routines: List[Dict[str, Any]] = []
    for name, schedule in REST_REMINDER_ROUTINES:
        # 名字或时间任一对上就算同一条：改名、改时间都不再造重复。
        found = next(
            (
                r
                for r in rest
                if str(r.get("name") or "") == name
                or str(r.get("schedule") or "") == schedule
            ),
            None,
        )
        if found is not None:
            routines.append(found)
            continue
        routines.append(store.create_routine(
            name=name,
            owner_account_id=str(owner_account_id),
            created_by=str(created_by),
            trigger_type=TRIGGER_SCHEDULE,
            schedule=schedule,
            timezone_name=REST_REMINDER_TIMEZONE,
            action_kind=ACTION_REST_REMINDER,
            action_text="",
            plan_title="",
            plan_goal="",
            plan_steps=[],
        ))
    return routines


E6_CONDITIONS = ("", "weekday", "weekend")


def validate_e6(raw):
    """E6 501-510 settings validation; returns clean dict.

    判定在 TS 核心（routine-config e6）；本适配器只采键在位/
    condition 等值探针/转换错误 outcome 作 typed facts，
    chain_to 原文不进 IPC 本地回填。
    """
    is_none = raw is None
    is_dict = type(raw) is dict
    if is_dict and judged_e6_dict(raw, strict_condition=False) is None:
        raise RoutineError(422, "bad_e6", "e6 settings must be an object")
    errors: dict[tuple, BaseException] = {}
    keys: dict[str, Any] = {}
    local: dict[str, Any] = {}
    if is_dict:
        for key in ("skip_next", "condition", "chain_to",
                    "notify", "quiet"):
            fact: dict[str, Any] = {
                "present": False, "error": False, "probe": -1}
            try:
                present = key in raw
            except BaseException as err:  # noqa: BLE001
                fact["present"] = True
                fact["error"] = True
                errors[(key, -1)] = err
                keys[key] = fact
                break
            fact["present"] = bool(present)
            if fact["present"]:
                try:
                    if key == "condition":
                        cond = (raw[key] or "").strip().lower()
                        fact["probe"] = (
                            E6_CONDITIONS.index(cond)
                            if cond in E6_CONDITIONS else -1)
                        local[key] = cond
                    elif key == "chain_to":
                        local[key] = (raw[key] or "").strip()
                    else:
                        local[key] = bool(raw[key])
                except BaseException as err:  # noqa: BLE001
                    fact["error"] = True
                    errors[(key, -1)] = err
                    keys[key] = fact
                    break
                if key == "condition" and fact["probe"] < 0:
                    keys[key] = fact
                    break
            keys[key] = fact
    verdict = _routine_config_judge("e6", {
        "is_none": is_none, "is_dict": is_dict, "keys": keys})
    outcome = verdict.get("outcome")
    if outcome == "ok":
        return local
    if outcome == "error":
        _raise_verdict_error(verdict, errors)
    if outcome == "bad_condition":
        raise RoutineError(422, "bad_condition", "condition must be weekday/weekend/empty")
    raise RoutineError(422, "bad_e6", "e6 settings must be an object")


def e6_of(routine):
    e6 = routine.get("e6") if type(routine) is dict else None
    return e6 if type(e6) is dict else {}


def condition_allows(routine, moment):
    """Weekday/weekend condition: TS core is the single authority
    (routines-schedule condition_allows); unavailable = fail-closed
    False (recorded skipped, no Python fallback decision)."""
    from src.dual_engine.routines import default_client, routine_space_id

    if type(routine) is not dict:
        return False
    try:
        return default_client().condition_allows(
            routine_space_id(routine),
            condition=str(e6_of(routine).get("condition") or ""),
            timezone_name=str(routine.get("timezone") or "Asia/Shanghai"),
            moment_ms=int(round(float(moment) * 1000)))
    except Exception as exc:  # noqa: BLE001 - fail closed, no local copy
        logger.warning(
            "routine %s condition core unavailable (%s); "
            "treating as not allowed (fail closed)",
            routine.get("routine_id"), exc)
        return False


class RoutineRunner:
    """到点/触发时执行例程。一次 tick 里每个例程最多跑一次，不补跑一堆。"""

    def __init__(self, store: Optional[RoutineStore] = None, *,
                 agent_goal_runner: Any = None) -> None:
        self.store = store or get_routine_store()
        # agent_goal 动作的成员执行器（测试注入假 runner；生产为 None，
        # 走 agent_goal 模块的网关聊天默认路径）。
        self.agent_goal_runner = agent_goal_runner

    def run_due(self, *, now: Optional[float] = None) -> List[Dict[str, Any]]:
        """跑所有到点的定时例程，返回本次的运行记录。

        错过规则（见模块头）：只错过一次的补做一次并注明“补做”；
        过期或连续错过多次的记跳过、不补做。窗口外到点与手动模式
        同样记一条、不执行（见 ``_fire_one``）。
        """
        moment = epoch_or_none(now) if now is not None else time.time()
        if moment is None:
            return []
        results: List[Dict[str, Any]] = []
        for routine in self.store.list_routines(limit=500):
            if routine["trigger_type"] != TRIGGER_SCHEDULE:
                continue
            # 存量坏 next_run_at 只跳过本条，不崩整轮 tick 饿死其余例程。
            next_run = epoch_or_none(routine.get("next_run_at"))
            if next_run is None or next_run > moment:
                continue
            record = self._fire_one(routine, moment)
            if record is not None:
                results.append(record)
                self._advance_next_run(routine, moment)
        return results

    def _fire_one(self, routine: Dict[str, Any], moment: float) -> Optional[Dict[str, Any]]:
        """一条到点例程的触发判定 + 执行（能力阶段，轮询扫与调度器
        作业共用同一入口，口径不再分叉）。

        返回运行记录；停用（enabled=0）的返回 None（不推进下次到点，
        保持旧口径）。窗口用**执行时刻**（moment）判定：窗口约束的是
        “例程在几点可以跑”，不是“到点本身几点”——晚触发 1 分钟刚好
        跨进窗口时应当跑（8 点简报到点 07:59、执行 08:00 即此例）；
        错过多久能补做仍由错过规则单独决定。
        """
        if not routine.get("enabled"):
            return None
        if self.store.get_paused_all():
            record = self._record_skipped(routine, moment, "全局暂停")
            record_routine_fire_heartbeat(str(routine["routine_id"]), "skipped", moment)
            return record
        _e6 = e6_of(routine)
        if _e6.get("skip_next"):
            merged = dict(_e6)
            merged["skip_next"] = False
            self.store.update_routine(str(routine["routine_id"]), e6_json=_dumps(merged))
            record = self._record_skipped(routine, moment, "已设跳过下一次")
            record_routine_fire_heartbeat(str(routine["routine_id"]), "skipped", moment)
            return record
        if not condition_allows(routine, moment):
            record = self._record_skipped(routine, moment, "条件不满足（" + str(_e6.get("condition")) + "）")
            record_routine_fire_heartbeat(str(routine["routine_id"]), "skipped", moment)
            return record
        decision = decide_missed_run(routine, moment)
        if decision == "skip":
            record = self._record_skipped(routine, moment, "连续错过多次，已跳过，不补做")
            record_routine_fire_heartbeat(str(routine["routine_id"]), "skipped", moment)
            return record
        if not in_execution_window(routine, moment):
            start = str(routine.get("window_start") or DEFAULT_WINDOW_START)
            end = str(routine.get("window_end") or DEFAULT_WINDOW_END)
            record = self._record_skipped(
                routine, moment, f"不在执行窗口内（{start}–{end}）"
            )
            record_routine_fire_heartbeat(str(routine["routine_id"]), "skipped", moment)
            return record
        if not routine.get("auto_run", True):
            record = self.store.record_run(
                routine_id=str(routine["routine_id"]),
                trigger="schedule",
                reason="定时到点（手动模式，等批准）",
                status="awaiting_approval",
                result_text="到点了，手动模式不自动执行：去例程页点「手动跑一次」批准执行。",
                started_at=moment,
                ended_at=moment,
            )
            name = routine.get("name") or str(routine["routine_id"])
            notify_chat(
                f"例程「{name}」到点了（手动模式），去例程页点「手动跑一次」批准执行。"
            )
            record_routine_fire_heartbeat(
                str(routine["routine_id"]), "awaiting_approval", moment
            )
            return record
        # v1.0 301：费用上限——超限本次跳过，不执行、不补跑，记一条
        # skipped 运行记录（reason/result 写明已用/上限，runs 列表可见）；
        # 成本算不出（默认模型未定价）时不拦，只记日志（spend 视图会明说）。
        spend = routine_spend(self.store, routine, now=moment)
        if spend["exceeded"]:
            limit = spend["cost_limit"]
            used = spend["estimated_cost_usd"]
            why = spend.get("note") if spend.get("limit_invalid") else (
                f"费用已超上限（本期已用约 {used} / 上限 {limit}，"
                f"{spend['period_label']}）"
            )
            logger.info(
                "routine %s skipped: cost cap exceeded (%s/%s %s)",
                routine["routine_id"], used, limit, spend["period"],
            )
            record = self._record_skipped(routine, moment, why)
            record_routine_fire_heartbeat(str(routine["routine_id"]), "skipped", moment)
            return record
        if spend["cost_limit"] is not None and not spend["cost_complete"]:
            logger.info(
                "routine %s cost cap set but cost unmeasurable "
                "(default model unpriced); firing anyway",
                routine["routine_id"],
            )
        reason = "补做（上次到点错过了）" if decision == "catch_up_once" else ""
        record = self.run_once(routine, trigger="schedule", now=moment, reason=reason)
        record_routine_fire_heartbeat(
            str(routine["routine_id"]), str(record.get("status") or ""), moment
        )
        return record

    def _advance_next_run(self, routine: Dict[str, Any], moment: float) -> None:
        """把下一次到点推到未来。停机久了不补跑：直接跳到下一次。

        不均匀间隔（``*/45`` 分钟、``0 */15`` 小时、``0 0 */30`` 天）
        按上次到点相位推进，判定唯一权威是双引擎 TS 核心
        （Rakazo schedule，见 src/dual_engine/routines.py）；均匀/
        日历型仍走 croniter 日历匹配。TS 核心不可用时 fail-closed：
        不推进、不回落 croniter 算错相位，下一轮 tick 重试。
        """
        schedule = str(routine.get("schedule") or "")
        # 结构预筛：只有间隔步长形状才可能是不均匀间隔，其余直接
        # 日历匹配免 spawn；是否不均匀仍由 TS 核心判定。
        fields = schedule.split()
        interval_shaped = len(fields) == 5 and (
            (fields[0].startswith("*/") and fields[1:] == ["*", "*", "*", "*"])
            or (fields[0] == "0" and fields[1].startswith("*/")
                and fields[2:] == ["*", "*", "*"])
            or (fields[0] == "0" and fields[1] == "0"
                and fields[2].startswith("*/") and fields[3:] == ["*", "*"])
        )
        if interval_shaped:
            from src.dual_engine.computer import SidecarUnavailableError
            from src.dual_engine.routines import (
                default_client,
                routine_space_id,
            )

            anchor_s = epoch_or_none(routine.get("next_run_at"))
            if anchor_s is None:
                anchor_s = moment
            try:
                next_ms = default_client().next_uneven_run_ms(
                    routine_space_id(routine),
                    schedule,
                    int(round(anchor_s * 1000)),
                    int(round(moment * 1000)),
                    str(routine.get("timezone") or "Asia/Shanghai"),
                    routine_space_id_value=routine_space_id(routine),
                )
            except SidecarUnavailableError:
                logger.warning(
                    "routine next_run advance refused (schedule core "
                    "unavailable, fail-closed): %s", routine["routine_id"])
                return
            if next_ms is not None:
                self.store.update_routine(
                    str(routine["routine_id"]), next_run_at=next_ms / 1000.0)
                return
        try:
            cron = CronSchedule(schedule)
            tz = resolve_timezone(str(routine.get("timezone") or "Asia/Shanghai"))
            nxt = cron.next_after(
                datetime.fromtimestamp(moment, tz=timezone.utc), tz
            ).timestamp()
            self.store.update_routine(str(routine["routine_id"]), next_run_at=nxt)
        except RoutineError:
            logger.warning("routine next_run advance failed: %s", routine["routine_id"])

    def _record_skipped(self, routine: Dict[str, Any], moment: float, why: str) -> Dict[str, Any]:
        return self.store.record_run(
            routine_id=str(routine["routine_id"]),
            trigger="schedule",
            reason=f"定时到点（已跳过：{why}）",
            status="skipped",
            result_text=f"到点但{why}，没执行，不补跑。",
            started_at=moment,
            ended_at=moment,
        )

    def run_once(self, routine: Dict[str, Any], *, trigger: str,
                 now: Optional[float] = None, reason: str = "",
                 first_run_approved: bool = False) -> Dict[str, Any]:
        """执行一次例程（定时到点 / webhook / 手动），记运行记录并处理失败计数。

        首跑必审（S3-2 示教）：带 first_run_pending 标记的例程，未获机主
        首跑批准（first_run_approved=True）时不执行、只记一条待审记录，
        不计失败、不清标记；获批执行成功后清标记，后续按常规口径。
        """
        moment = float(now if now is not None else time.time())
        routine_id = str(routine["routine_id"])
        # S3-4 GOV: 正式暂停/总急停在执行前必查（与 paused_all 同级口径）。
        # 治理状态读不到时回退基线行为，可读到的暂停/急停一律拦停。
        try:
            from src.ai.governance_control import execution_blocked as _gov_blocked

            _verdict = _gov_blocked()
        except Exception:  # noqa: BLE001 - 治理检查异常不拖垮例程
            _verdict = None
        if _verdict is not None:
            record = self.store.record_run(
                routine_id=routine_id,
                trigger=trigger,
                reason=reason or f"治理拦停（{_verdict.get('blocked_by')}）",
                status="skipped",
                result_text=f"治理暂停/急停中（{_verdict.get('reason') or _verdict.get('blocked_by')}），没执行，不自动恢复。",
                started_at=moment,
                ended_at=moment,
            )
            return record
        if routine.get("first_run_pending") and not first_run_approved:
            record = self.store.record_run(
                routine_id=routine_id,
                trigger=trigger,
                reason=reason or "首跑必审：等机主批准",
                status="awaiting_first_run_approval",
                result_text="这是示教例程的第一次运行，按「首跑必审」先等机主批准，没执行。",
                started_at=moment,
                ended_at=moment,
            )
            _audit(
                "routine.first_run_pending",
                principal_id="system",
                outcome="deny",
                details={"routine_id": routine_id, "trigger": trigger},
                correlation_id=str(record["run_id"]),
            )
            return record
        started = time.time()
        default_reason = {
            "schedule": f"定时到点（{routine.get('schedule', '')}）",
            "webhook": "webhook 调用",
            "manual": "手动运行",
            "email": "新邮件命中触发条件",
            "calendar": "日历事件满足触发条件",
        }.get(trigger, trigger)
        run_reason = reason or default_reason
        try:
            # 在途登记：例程执行段不可取消，急停期间触发时显示
            # 「停止请求中」直到本段结束（新例程已被上方闸拦下）。
            from src.ai.governance_control import track_inflight as _track_inflight

            with _track_inflight("routines", routine_id, cancellable=False):
                outcome = self._execute(routine)
            result_text, plan_id, artifacts = outcome[0], outcome[1], outcome[2]
            tokens_used = int(outcome[3]) if len(outcome) > 3 else 0
            record = self.store.record_run(
                routine_id=routine_id,
                trigger=trigger,
                reason=run_reason,
                status="success",
                result_text=result_text,
                artifacts=artifacts,
                tokens_used=tokens_used,
                plan_id=plan_id,
                started_at=started,
                ended_at=time.time(),
            )
            success_updates: Dict[str, Any] = {
                "consecutive_failures": 0, "last_run_at": time.time(),
            }
            if routine.get("first_run_pending") and first_run_approved:
                success_updates["first_run_pending"] = 0
            self.store.update_routine(routine_id, **success_updates)
            _e6 = e6_of(routine)
            if _e6.get("notify") and not _e6.get("quiet"):
                notify_chat("例程「" + str(routine.get("name") or routine_id) + "」已跑完。")
            _chain = str(_e6.get("chain_to") or "")
            if _chain and _chain != routine_id and not reason.startswith("chain:"):
                _target = self.store.get_routine(_chain)
                if _target is not None and _target.get("enabled"):
                    self.run_once(_target, trigger="chain", now=time.time(), reason="chain:" + routine_id)
            _audit(
                "routine.run",
                principal_id="system",
                outcome="success",
                details={"routine_id": routine_id, "trigger": trigger},
                correlation_id=str(record["run_id"]),
            )
            return record
        except Exception as exc:  # noqa: BLE001 - 失败也要记记录、记数、报信
            ended = time.time()
            error_text = str(exc) or type(exc).__name__
            record = self.store.record_run(
                routine_id=routine_id,
                trigger=trigger,
                reason=run_reason,
                status="failed",
                error=error_text,
                started_at=started,
                ended_at=ended,
            )
            failures = int(routine.get("consecutive_failures") or 0) + 1
            updates: Dict[str, Any] = {
                "consecutive_failures": failures,
                "last_run_at": ended,
            }
            auto_paused = False
            if failures >= AUTO_PAUSE_AFTER_FAILURES:
                updates["enabled"] = 0
                updates["auto_paused"] = 1
                auto_paused = True
            self.store.update_routine(routine_id, **updates)
            name = routine.get("name") or routine_id
            if auto_paused:
                notify_chat(
                    f"例程「{name}」连着失败 {AUTO_PAUSE_AFTER_FAILURES} 次，我先帮你停了，"
                    "你看一下再开。失败原因写在例程页的运行记录里。"
                )
            elif e6_of(routine).get("quiet"):
                pass  # E6 506 quiet: suppress failure chat notice
            else:
                notify_chat(
                    f"例程「{name}」没跑成，原因是：{error_text}。"
                    f"这是连续第 {failures} 次失败，连续失败 {AUTO_PAUSE_AFTER_FAILURES} 次我会先帮你停了。"
                )
            _audit(
                "routine.run",
                principal_id="system",
                outcome="deny",
                details={
                    "routine_id": routine_id,
                    "trigger": trigger,
                    "error": error_text,
                    "consecutive_failures": failures,
                    "auto_paused": auto_paused,
                },
                correlation_id=str(record["run_id"]),
            )
            return record

    def _execute(self, routine: Dict[str, Any]) -> tuple:
        """执行动作。返回 (result_text, plan_id, artifacts)。"""
        kind = str(routine.get("action_kind") or "")
        if kind == "morning_briefing":
            # 大升级 U4 晨间简报：跨源汇总（昨日结果/今日例程/提醒/日程/
            # 待审批），生成逻辑在 briefing.py（懒导入避免循环）。
            from src.tasks.briefing import build_morning_briefing

            text = build_morning_briefing(str(routine.get("owner_account_id") or ""))
            if not notify_chat(text):
                raise RoutineError(500, "chat_notify_failed", "消息没能写进聊天（聊天记录不可用）")
            try:
                from src.gateway.a2b import emit_digest_event

                emit_digest_event("briefing", text)
            except Exception:  # noqa: BLE001 - 推送失败不影响简报已发
                pass
            try:
                # V2(c)：简报推送只发通用文案（不带正文），默认关。
                from src.tasks import webpush

                webpush.send_push(
                    webpush.BRIEFING_PUSH,
                    account=str(routine.get("owner_account_id") or ""),
                )
            except Exception:  # noqa: BLE001 - 推送失败不影响简报已发
                pass
            return f"已发到聊天：{text}", "", []
        if kind == ACTION_DAILY_DIGEST:
            # 每天早上 8 点推今天待办：执行时现算汇总，只报结果，不推过程。
            text = build_daily_digest_text(self.store, str(routine.get("owner_account_id") or ""))
            if not notify_chat(text):
                raise RoutineError(500, "chat_notify_failed", "消息没能写进聊天（聊天记录不可用）")
            try:
                from src.gateway.a2b import emit_digest_event

                emit_digest_event("morning", text)
            except Exception:  # noqa: BLE001 - 推送失败不影响汇总已发
                pass
            return f"已发到聊天：{text}", "", []
        if kind == ACTION_EVENING_DIGEST:
            # 每天晚上 9 点推今日小结：数字只从真实台账出，没办的就是 0。
            text = build_evening_digest_text(self.store, str(routine.get("owner_account_id") or ""))
            if not notify_chat(text):
                raise RoutineError(500, "chat_notify_failed", "消息没能写进聊天（聊天记录不可用）")
            try:
                from src.gateway.a2b import emit_digest_event

                emit_digest_event("evening", text)
            except Exception:  # noqa: BLE001 - 推送失败不影响汇总已发
                pass
            return f"已发到聊天：{text}", "", []
        if kind == ACTION_REST_REMINDER:
            # 到点提醒休息：轻声提醒一句，不推过程、不重复催。
            name = str(routine.get("name") or "")
            if "熬夜" in name:
                text = "很晚了，该休息了——剩下的事明天再干，我帮你记着，不会丢。"
                reminder_kind = "late_night"
            else:
                text = "到饭点了，先吃口饭、歇一会儿再干，身体要紧。"
                reminder_kind = "lunch"
            if not notify_chat(text):
                raise RoutineError(500, "chat_notify_failed", "消息没能写进聊天（聊天记录不可用）")
            try:
                from src.gateway.a2b import emit_reminder_event

                emit_reminder_event(reminder_kind, text)
            except Exception:  # noqa: BLE001 - 推送失败不影响提醒已发
                pass
            return f"已发到聊天：{text}", "", []
        if kind == ACTION_CHAT_MESSAGE:
            text = str(routine.get("action_text") or "").strip()
            if not text:
                raise RoutineError(422, "empty_action", "例程的消息内容是空的")
            if not notify_chat(text):
                raise RoutineError(500, "chat_notify_failed", "消息没能写进聊天（聊天记录不可用）")
            return f"已发到聊天：{text}", "", []
        if kind == ACTION_CREATE_PLAN:
            from src.workflow.store import get_workflow_store

            steps = validate_plan_steps(routine.get("plan_steps") or [])
            # mascot-live 写入方：例程 agent_bot 是派活方指定员工，
            # 能确证成员工 ID 才写入步骤 bot_id（存量例程到点亦覆盖；
            # 不能确证保持空，blocked 不发、不猜）。
            stamp_plan_steps_bot_id(steps, resolve_agent_bot_id(
                routine.get("agent_bot"),
                routine.get("owner_account_id")))
            plan = get_workflow_store().create_plan(
                title=str(routine.get("plan_title") or routine.get("name") or ""),
                goal=str(routine.get("plan_goal") or ""),
                created_by="routine:" + str(routine["routine_id"]),
                owner_account_id=str(routine.get("owner_account_id") or ""),
                steps=steps,
            )
            return (
                f"已建草稿计划「{plan['title']}」，等你批了再执行。",
                str(plan["plan_id"]),
                [f"plan:{plan['plan_id']}"],
            )
        if kind == ACTION_WEB_RESEARCH:
            # 定时联网查询（C-额外）：查询词复用 action_text，不另加字段。
            # 开关没开 / 查不到时都老实说，不编结果；结果只推送真实来源。
            from src.ai import web_research

            query = str(routine.get("action_text") or "").strip()
            if not query:
                raise RoutineError(422, "empty_action", "定时查询的例程要先写查询词")
            if not web_research.enabled():
                raise RoutineError(
                    422,
                    "research_disabled",
                    "联网检索没开：先在设置里打开「联网检索」，再开这条例程",
                )
            report = web_research.search(query, limit=6)
            if not report.ok or not report.sources:
                reason = (report.error or "检索没有返回任何来源").strip()
                text = f"定时查「{query}」：没查到结果（{reason}）。没编内容，等下次再查。"
                if not notify_chat(text):
                    raise RoutineError(500, "chat_notify_failed", "消息没能写进聊天（聊天记录不可用）")
                return text, "", []
            lines = [f"定时查「{query}」的结果（{len(report.sources)} 条，都有出处）："]
            artifacts: List[str] = []
            for item in report.sources[:6]:
                title = (item.title or item.url).strip()
                lines.append(f"· {title}（{item.site}）：{item.url}")
                artifacts.append(item.url)
            text = "\n".join(lines)
            if not notify_chat(text):
                raise RoutineError(500, "chat_notify_failed", "消息没能写进聊天（聊天记录不可用）")
            return text, "", artifacts
        if kind == ACTION_AGENT_GOAL:
            # S3-2：按目标描述 + 指定 Bot 生成目标并派活执行，走既有
            # GoalTaskGraph/TeamOrchestrator 与 DispatchQueue（实现在
            # src/tasks/agent_goal.py，本处不另造编排）。部分完成/失败
            # 如实记为失败运行（连带连续失败计数与自动暂停纪律）。
            from src.tasks.agent_goal import AgentGoalError, execute_agent_goal

            goal_text = str(routine.get("action_text") or "").strip()
            if not goal_text:
                raise RoutineError(422, "empty_action", "agent_goal 例程要先写目标描述")
            try:
                out = execute_agent_goal(
                    goal_text,
                    bot_id=str(routine.get("agent_bot") or ""),
                    owner_account_id=str(routine.get("owner_account_id") or ""),
                    runner=self.agent_goal_runner,
                )
            except AgentGoalError as exc:
                raise RoutineError(exc.status_code, exc.code, exc.message) from exc
            if out.get("status") != "completed":
                raise RoutineError(
                    500, "agent_goal_incomplete",
                    str(out.get("result_text") or "目标没有完成"),
                )
            return (
                str(out.get("result_text") or ""),
                "",
                list(out.get("artifacts") or []),
                int(out.get("tokens_used") or 0),
            )
        raise RoutineError(422, "bad_action", f"不认识的例程动作：{kind!r}")


def next_routine_fire(routine: Dict[str, Any], *, after: Optional[float] = None) -> Optional[float]:
    """下一次到点（UTC 秒）；表达式/时区非法时返回 None（不抛错）。"""
    if type(routine) is not dict:
        return None
    start = epoch_or_none(after) if after is not None else time.time()
    if start is None:
        return None
    try:
        cron = CronSchedule(str(routine.get("schedule") or ""))
        tz = resolve_timezone(str(routine.get("timezone") or "Asia/Shanghai"))
        moment = datetime.fromtimestamp(start, tz=timezone.utc)
        return cron.next_after(moment, tz).timestamp()
    except RoutineError:
        return None


def fire_scheduled_routine(store: "RoutineStore", routine_id: str, occurrence: float,
                           *, now: Optional[float] = None,
                           runner: Optional["RoutineRunner"] = None) -> Dict[str, Any]:
    """LocalScheduler 作业 ``jarvis.routine.fire`` 的执行体（能力阶段）。

    一条作业只对一个到点负责：先核对例程当前的 ``next_run_at`` 是否
    仍等于作业携带的到点——改时间/改名后旧作业即过期（``stale``），
    不执行；再用 ``claim_trigger_fire`` 认领本次到点，同一 (例程, 到点)
    只触发一次，崩溃重试不重发（重试时若下次到点还没推进，由本次
    补推进，不重跑动作）；最后走 ``RoutineRunner._fire_one``（窗口/
    手动/错过口径与轮询扫同一份），并推进下次到点。

    动作本身的异常由 ``run_once`` 内部记失败运行；这里只在存储层
    出错时抛错，交给 LocalScheduler 重试/死信。
    """
    moment = epoch_or_none(now) if now is not None else time.time()
    judged_occurrence = epoch_or_none(occurrence)
    if moment is None or judged_occurrence is None:
        return {"status": "bad_occurrence", "routine_id": routine_id}
    occurrence = judged_occurrence
    routine = store.get_routine(routine_id)
    if routine is None:
        return {"status": "gone", "routine_id": routine_id}
    if routine.get("trigger_type") != TRIGGER_SCHEDULE:
        return {"status": "not_schedule", "routine_id": routine_id}
    expected = epoch_or_none(routine.get("next_run_at"))
    if expected is None or abs(expected - occurrence) > 1.0:
        return {
            "status": "stale",
            "routine_id": routine_id,
            "occurrence": occurrence,
            "next_run_at": expected,
        }
    runner = runner or RoutineRunner(store)
    if not store.claim_trigger_fire(routine_id, f"schedule:{occurrence:.0f}"):
        current = store.get_routine(routine_id)
        current_next = epoch_or_none(
            current.get("next_run_at")) if current is not None else None
        if current_next is not None and abs(current_next - occurrence) <= 1.0:
            runner._advance_next_run(current, moment)
            return {"status": "already_fired", "routine_id": routine_id, "advanced": True}
        return {"status": "already_fired", "routine_id": routine_id, "advanced": False}
    record = runner._fire_one(routine, moment)
    # 停用也推进：否则下次到点仍是这次，作业链会原地空转。下次到点
    # 必须晚于本次到点——用 occurrence 作下限，防调度器时钟与墙钟有
    # 偏差时 next_after(now) 算回本次到点、续排撞上正在跑的作业行
    # （作业键含到点时间戳，撞键会被幂等去重吃掉、断链）。
    runner._advance_next_run(routine, max(moment, occurrence))
    return {
        "status": str(record.get("status")) if record else "skipped_disabled",
        "routine_id": routine_id,
        "occurrence": occurrence,
        "run": record,
    }


#: LocalScheduler 作业名（注册见 ``src/tasks/local_handlers.py``）。
ROUTINE_FIRE_JOB = "jarvis.routine.fire"
ROUTINE_FIRE_KEY_PREFIX = "jarvis.routine.fire"


def routine_fire_job_key(routine_id: str, occurrence: float) -> str:
    """触发作业的幂等键：同一 (例程, 到点) 只有一个活动作业。

    判定归 queue_value 唯一权威（queue-check c）：容器 id
    绝不 repr（含 secret）成键，NaN/inf/bool/天文到点绝不
    铸永不触发的键、容器到点绝不崩；合法键逐字不变。
    """
    from src.common.queue_value import judged_queue_identity

    moment = epoch_or_none(occurrence)
    stamp = f"{moment:.0f}" if moment is not None else "invalid"
    return (f"{ROUTINE_FIRE_KEY_PREFIX}:"
            f"{judged_queue_identity(routine_id)}:{stamp}")


def routine_queue_space_id(routine: Dict[str, Any]) -> Optional[str]:
    """例程触发作业的 Space 归属（队列生产者接线）。

    优先级：agent_bot 当前绑定 Space（resolve_bot_space，bot_bindings
    权威，jarvis 本体/未绑=None）> 创建时显式写入的 space_id（网关已验
    membership）> None 全局。owner 恰属一 Space 不推断——不猜归属，
    歧义/未显式留全局。
    """
    # 非 dict 行/容器身份判定（queue-check c）：容器 agent_bot/
    # space_id 绝不 str() repr 成 Space 身份，十万字归属绝不
    # 骑行队列；垃圾读全局，不崩生产者。
    from src.common.queue_value import judged_queue_identity

    if type(routine) is not dict:
        return None
    agent_bot = judged_queue_identity(routine.get("agent_bot"))
    if agent_bot:
        try:
            from src.company_space import resolve_bot_space

            bound = resolve_bot_space(agent_bot)
        except Exception:  # noqa: BLE001 - 解析失败留全局，不阻断排队
            bound = None
        bound_id = judged_queue_identity(bound)
        if bound_id:
            return bound_id
    return judged_queue_identity(routine.get("space_id")) or None


def enqueue_routine_fire(scheduler: Any, routine: Dict[str, Any], *,
                         run_at: Optional[float] = None) -> Optional[int]:
    """为一条定时例程排下一次触发作业，返回 job id；排不上返回 None。

    ``scheduler`` 只需有 ``enqueue`` 方法（LocalScheduler 或测试替身，
    不在此导入 local_scheduler，避免循环依赖）。``run_at`` 不传时按
    例程当前的 ``next_run_at`` 排（建例程/改时间后的首次排队）。
    """
    # 垃圾行 fail-closed（queue-check c）：非 dict 行绝不崩
    # 生产者，容器/缺失 routine_id 绝不 repr 进 job_key 与
    # payload 落盘，篡改的 scheduler 返回绝不 int() 强转
    # 冒充真 job id（bool 读 1、天文数照收曾假成功）。
    from src.common.queue_value import (
        judged_queue_identity, judged_queue_job_id)

    if not isinstance(routine, dict):
        return None
    if routine.get("trigger_type") != TRIGGER_SCHEDULE:
        return None
    routine_id = judged_queue_identity(routine.get("routine_id"))
    if not routine_id:
        return None
    target = epoch_or_none(
        run_at if run_at is not None else routine.get("next_run_at"))
    if target is None:
        target = next_routine_fire(routine)
    if target is None:
        return None
    space_id = routine_queue_space_id(routine)
    kwargs: Dict[str, Any] = {"space_id": space_id} if space_id else {}
    try:
        return judged_queue_job_id(scheduler.enqueue(
            ROUTINE_FIRE_JOB,
            run_at=datetime.fromtimestamp(target, tz=timezone.utc),
            job_key=routine_fire_job_key(routine_id, target),
            payload={
                "routine_id": routine_id,
                "occurrence": target,
            },
            **kwargs,
        ))
    except Exception:  # noqa: BLE001 - 排不上不阻断建例程，启动播种会补排
        logger.warning(
            "routine fire job enqueue failed: %s", routine_id,
            exc_info=True,
        )
        return None


def generate_webhook_secret() -> str:
    return secrets.token_urlsafe(32)


# ── S3-2 邮件 / 日历触发轮询 ─────────────────────────────────
# 由本地排程器周期调用（src/tasks/local_handlers.py 的
# jarvis.routines.triggers 作业），不新造调度器。两个轮询都先认领
# 去重记账（claim_trigger_fire）再执行，同一封邮件/同一个事件只
# 触发一次，重启不重复。

def email_trigger_status() -> Dict[str, Any]:
    """邮件触发器的接通状态：直接转述 email_rules 的真实状态面，
    未接通/开关没开都如实说，绝不假装在监听。"""
    from src.ai.email_rules import mailbox_status

    status = mailbox_status()
    return {
        "trigger": TRIGGER_EMAIL,
        "listening": bool(status.get("connected")) and bool(status.get("rules_enabled")),
        "connected": bool(status.get("connected")),
        "rules_enabled": bool(status.get("rules_enabled")),
        "note": status.get("note", ""),
    }


def poll_email_triggers(
    store: Optional[RoutineStore] = None,
    runner: Optional["RoutineRunner"] = None,
    *,
    messages: Optional[Sequence[Dict[str, Any]]] = None,
    max_results: int = 10,
) -> Dict[str, Any]:
    """轮询一次邮件触发器：命中条件的例程各触发一次。

    两道既有开关缺一不动（与 poll_gmail_once 同口径）：
    ``JARVIS_EMAIL_RULES_ENABLED`` 没开 -> reason="disabled"；
    Google 没接通 -> reason="not_configured"。消息来源默认走
    GmailClient（与 email_rules 轮询同一条链）；测试可注入
    ``messages``（GmailClient.list_recent_unread 的返回形状）。
    注意：本轮询与 email_rules 的草稿计划轮询各有各的去重账
    （那边 seen 文件、这边 routine_trigger_fires 表），互不冒充。
    """
    from src.ai.email_rules import (
        EmailMessage,
        EmailRule,
        email_rules_enabled,
        match_rule,
    )

    store = store or get_routine_store()
    runner = runner or RoutineRunner(store)
    if not email_rules_enabled():
        return {"ran": False, "reason": "disabled",
                "note": "自动处理开关没开（JARVIS_EMAIL_RULES_ENABLED），邮件触发器本轮跳过。",
                "status": email_trigger_status()}
    if messages is None:
        from src.integrations.google_workspace import GmailClient, is_google_configured

        if not is_google_configured():
            return {"ran": False, "reason": "not_configured",
                    "note": "Google 账号还没接通（没有 OAuth token），邮件触发器没在监听。",
                    "status": email_trigger_status()}
        bounded = max_results if isinstance(max_results, int) \
            and not isinstance(max_results, bool) else 10
        messages = GmailClient().list_recent_unread(
            max_results=min(50, max(1, bounded)))
    routines = [
        r for r in store.list_routines(limit=500)
        if r.get("trigger_type") == TRIGGER_EMAIL and r.get("enabled")
        and not r.get("auto_paused")
    ]
    fired: List[Dict[str, Any]] = []
    paused_all = store.get_paused_all()
    if not isinstance(messages, (list, tuple)):
        messages = []
    # Cheap garbage does not eat the judged-row budget
    # (trigger-check-j): 500 junk rows used to hide the true
    # message behind the scan slice.
    for fields in message_rows_or_empty(messages):
        message_id = fields["message_id"]
        email = EmailMessage(
            message_id=message_id,
            sender=fields["sender"],
            subject=fields["subject"],
            snippet=fields["snippet"],
            body=fields["body"],
            received_at=fields["received_at"],
        )
        for routine in routines:
            keywords = email_rule_keywords(
                routine.get("trigger_config"))
            if keywords is None:
                continue
            rule = EmailRule(
                id=str(routine.get("routine_id")),
                sender_contains=keywords["sender_contains"],
                subject_contains=keywords["subject_contains"],
                body_contains=keywords["body_contains"],
            )
            if not match_rule(email, rule):
                continue
            source_key = f"email:{message_id}"
            if paused_all:
                continue
            if not store.claim_trigger_fire(str(routine["routine_id"]), source_key):
                continue
            record = runner.run_once(
                routine, trigger="email",
                reason=f"新邮件命中（发件人 {email.sender}，主题「{email.subject}」）",
            )
            fired.append({"routine_id": routine["routine_id"],
                          "source_key": source_key, "run": record})
    return {"ran": True, "fetched": len(messages), "fired": fired,
            "note": f"本轮检查 {len(messages)} 封未读，触发 {len(fired)} 次。"}


def poll_calendar_triggers(
    store: Optional[RoutineStore] = None,
    runner: Optional["RoutineRunner"] = None,
    *,
    calendar_store: Any = None,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """轮询一次日历触发器：满足条件的事件各触发一次。

    before_start：事件开始前 N 分钟内（用 CalendarStore.due_events
    取 [now, now+N] 窗口）触发，来源键含事件 id 与开始时刻，改期后
    的新开始时刻算新的一次。on_create：轮询首次见到某个未来事件
    即触发（去重表保证只此一次；已开始/已过去的事件不补触发）。
    """
    store = store or get_routine_store()
    runner = runner or RoutineRunner(store)
    if calendar_store is None:
        from src.calendar_ledger.calendar_store import CalendarStore

        calendar_store = CalendarStore()
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    routines = [
        r for r in store.list_routines(limit=500)
        if r.get("trigger_type") == TRIGGER_CALENDAR and r.get("enabled")
        and not r.get("auto_paused")
    ]
    fired: List[Dict[str, Any]] = []
    if store.get_paused_all():
        return {"ran": True, "fired": fired, "note": "全局暂停中，日历触发本轮跳过。"}
    for routine in routines:
        cfg = routine.get("trigger_config")
        mode = calendar_mode_or_none(cfg)
        if mode is None:
            continue
        if mode == "before_start":
            minutes = minutes_before_or_none(cfg)
            if minutes is None:
                continue
            events = calendar_store.due_events(now=moment, within_minutes=minutes)
            for event in event_rows_or_empty(events):
                source_key = f"calendar:{event['id']}:before:{event['start'].isoformat()}"
                if not store.claim_trigger_fire(str(routine["routine_id"]), source_key):
                    continue
                record = runner.run_once(
                    routine, trigger="calendar",
                    reason=f"日历事件「{event['title']}」将在 {minutes} 分钟内开始（{event['start'].isoformat()}）",
                )
                fired.append({"routine_id": routine["routine_id"],
                              "source_key": source_key, "run": record})
        else:  # on_create
            for event in event_rows_or_empty(
                    calendar_store.list(start=moment)):
                source_key = f"calendar:{event['id']}:created"
                if not store.claim_trigger_fire(str(routine["routine_id"]), source_key):
                    continue
                record = runner.run_once(
                    routine, trigger="calendar",
                    reason=f"日历新事件「{event['title']}」（{event['start'].isoformat()}）",
                )
                fired.append({"routine_id": routine["routine_id"],
                              "source_key": source_key, "run": record})
    return {"ran": True, "fired": fired,
            "note": f"本轮日历触发 {len(fired)} 次。"}
