"""自然语言时间 → cron 表达式（TS 唯一权威适配）。

判定唯一权威是双引擎 TS 核心
``sidecar/src/natural-schedule.ts``（Rakazo schedule 判定形态，
Apache-2.0 @1cf4ae3；preset cron 构造复用
``sidecar/src/routines-schedule.ts`` 的 ``cronFromPreset``）：
中英型别、时段词、周几列表、每月/周末/每小时 X 分等语法判定
与 preset 表示不了型别的字段 cron 构造都在 TS 核心，本模块
不再自带任何判定（原 Python 语法判定与 ``_fields_cron`` 绕过
TS 自拼 cron 已删）。认不出的老实报错，绝不猜一个 cron。

中文：
- 每分钟 / 每 N 分钟
- 每小时 / 每小时 X 分
- 每天 HH:MM、每天早上/上午/下午/晚上/中午 H 点（半）
- 每周 X HH:MM（X 可多值，如 一三五 / 一、三、五）
- 工作日 HH:MM、周末 HH:MM
- 每月 X 号 HH:MM
英文（同义）：
- every minute / every N minutes / every hour
- every day at 9am / daily at 9:30
- every Monday at 9am / every mon,wed,fri at 9:30
- every weekday at 8:30 / every weekend at 10am
- monthly on the 1st at 9am / every month on day 15 at 9:00

一次性时间（明天/下周一/某月某日）不在此列：cron 表重复，
一次性的请用提醒，不用例程。输出统一是 5 段 cron
（分 时 日 月 周），由 ``src.tasks.routines.CronSchedule``
再校验一次（日历匹配仍 croniter，见 routines 核心登记）。

Space：创建传已校验 space_id、更新传例程现 space_id；未绑
（暂存创建草稿/服务调用）走 global_legacy 桶（不授予任何
权限），payload 跨 Space 认领由 TS 核心拒绝。核心不可用
fail-closed 503，绝不回落本地判定、不伪造 cron。
"""

from __future__ import annotations

from typing import Any


class NaturalScheduleUnavailable(RuntimeError):
    """TS 自然语言时间核心不可用（fail-closed 503，不伪造 cron）。"""

    status_code = 503
    code = "natural_schedule_unavailable"


def parse_natural_schedule(
    text: str,
    *,
    space_id: Any = None,
    client: Any = None,
) -> dict[str, str]:
    """自然语言时间 → {"cron": ..., "description": ...}（判定在 TS 核心）。

    认不出抛 ValueError（网关 422 语义不变）；核心不可用抛
    :class:`NaturalScheduleUnavailable`（503，fail-closed）。
    """
    from src.dual_engine.computer import ComputerContractError
    from src.dual_engine.natural_schedule import (
        NaturalScheduleRefusalError,
        default_client,
        envelope_space_id,
    )

    if client is not None:
        from src.common.scheduler_value import callable_attr_or_none

        if callable_attr_or_none(client, "call") is None:
            raise NaturalScheduleUnavailable(
                "例程时间核心不可用，无法构造 cron（fail-closed）")
    core = client if client is not None else default_client()
    try:
        outcome = core.call(
            "parse_natural_schedule",
            envelope_space_id(space_id),
            {"text": text[:500] if type(text) is str else ""},
        )
    except NaturalScheduleRefusalError as exc:
        if exc.reason == "bad_schedule_text":
            raise ValueError(str(exc)) from exc
        raise NaturalScheduleUnavailable(
            f"例程时间核心拒绝（fail-closed）：{exc.reason}: {exc}"
        ) from exc
    except ComputerContractError as exc:
        raise NaturalScheduleUnavailable(
            f"例程时间核心不可用，无法构造 cron（fail-closed）：{exc}"
        ) from exc
    if (
        not isinstance(outcome, dict)
        or not isinstance(outcome.get("cron"), str)
        or not outcome["cron"]
        or len(outcome["cron"]) > 100
        or not isinstance(outcome.get("description"), str)
        or len(outcome["description"]) > 500
    ):
        raise NaturalScheduleUnavailable(
            "例程时间核心返回了无效结果（fail-closed）"
        )
    return {"cron": outcome["cron"], "description": outcome["description"]}


__all__ = ["NaturalScheduleUnavailable", "parse_natural_schedule"]
