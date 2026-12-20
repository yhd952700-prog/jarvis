"""croniter 为 cron 表达式校验/匹配/到点唯一权威（全球扩展第十九批分片 B）。

旧面双权威：CronSchedule 手写 _parse_cron_field 校验+matches，
next_after 却委托 croniter。探针实测分歧——手写面接受 ``/5``、
``+5``、``1_0``、Unicode 数字（int() 宽容）等 croniter 拒绝式：
例程能创建、matches 能命中，但 next_after 恒抛 422，成死例程。
本批删手写字段解析/名称表/matches 逻辑，校验与匹配全归 croniter；
产品契约不变：恰好 5 段、非法一律 RoutineError(422, bad_cron)、
不可能日期仍 bad_cron、dom/dow 任一满足即触发、周日 0/7 等价。
croniter 原生回绕范围（fri-sun、10-1）随唯一权威一并接受，
matches 与 next_after 由同一库判定、恒一致。
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from src.tasks.routines import CronSchedule, RoutineError

UTC = ZoneInfo("UTC")
ROUTINES = Path(__file__).resolve().parents[1] / "src" / "tasks" / "routines.py"


def test_hand_field_parser_deleted():
    text = ROUTINES.read_text(encoding="utf-8")
    assert "_parse_cron_field" not in text
    assert "_cron_number" not in text
    assert "_MONTH_NAMES" not in text
    assert "_DOW_NAMES" not in text
    assert "croniter" in text


@pytest.mark.parametrize("expr", [
    "0 8 * * *", "5/15 * * * *", "*/15 * * * *", "30 8 * * mon-fri",
    "0 9 1 * mon", "0 0 29 2 *", "0 0 * * 7", "0 0 * * sun",
    "0 0 * * SUN", "0 0 * jan *", "0 0 * jan-mar *", "05 * * * *",
    "0 0 * * 0-7", "0 0 * * 5-7", "1-10/3 * * * *",
    "0 0 * * mon,wed,fri", "0 0 */2 * *", "0 0 1/2 * *",
    "  0   8  *  *  *  ",
])
def test_standard_expressions_accepted(expr):
    sched = CronSchedule(expr)
    assert sched.expr == " ".join(expr.split())


@pytest.mark.parametrize("bad", [
    "61 * * * *", "* 25 * * *", "* * 32 * *", "* * * 13 *",
    "* * * * 8", "x * * * *", "0 9 * *", "* * * * * *", "@daily",
    "*/0 * * * *", "1,2, * * * *", ",1 * * * *", "1,,2 * * * *",
    "1- * * * *", "-5 * * * *", "5/ * * * *", "5//2 * * * *",
    "5/2/3 * * * *", "5.0 * * * *", "", "   ",
    # 旧手写面接受、croniter 拒绝的死例程式：必须在创建期 fail-closed
    "/5 * * * *", "+5 * * * *", "1_0 * * * *", "٥ * * * *",
    "５ * * * *", "0 0 * * +1", "0 0 */+2 * *",
    # croniter 扩展方言不进产品 5 段契约
    "0 0 L * *", "0 0 * * 5#3", "0 0 ? * *", "0 0 15W * *",
    "0 0 * * mon#2",
])
def test_invalid_expressions_fail_closed_at_construction(bad):
    with pytest.raises(RoutineError) as excinfo:
        CronSchedule(bad)
    assert excinfo.value.status_code == 422
    assert excinfo.value.code == "bad_cron"


def test_matches_dom_dow_or_rule_and_sunday_equivalence():
    sched = CronSchedule("0 9 1 * mon")
    assert sched.matches(datetime(2026, 11, 1, 9, 0)) is True
    assert sched.matches(datetime(2026, 11, 2, 9, 0)) is True
    assert sched.matches(datetime(2026, 11, 3, 9, 0)) is False
    sunday7 = CronSchedule("0 9 * * 7")
    sunday0 = CronSchedule("0 9 * * 0")
    moment = datetime(2026, 11, 1, 9, 0)  # 周日
    assert sunday7.matches(moment) is True
    assert sunday0.matches(moment) is True
    assert sunday7.matches(datetime(2026, 11, 2, 9, 0)) is False


def test_matches_minute_granularity_and_step_semantics():
    sched = CronSchedule("5/15 * * * *")
    assert sched.matches(datetime(2026, 11, 17, 10, 20, 45)) is True
    assert sched.matches(datetime(2026, 11, 17, 10, 7)) is False


def test_wrap_range_matches_and_next_after_agree():
    # croniter 原生回绕范围：旧手写面拒绝；唯一权威下接受且两面一致
    sched = CronSchedule("0 9 * * fri-sun")
    assert sched.matches(datetime(2026, 11, 1, 9, 0)) is True   # 周日
    assert sched.matches(datetime(2026, 11, 2, 9, 0)) is False  # 周一
    nxt = sched.next_after(datetime(2026, 11, 1, 9, 0, tzinfo=timezone.utc), UTC)
    assert (nxt.day, nxt.hour) == (6, 9)  # 下个周五


def test_next_after_contract_unchanged():
    sched = CronSchedule("0 8 * * *")
    nxt = sched.next_after(datetime(2026, 11, 17, 8, 0, tzinfo=timezone.utc), UTC)
    assert (nxt.day, nxt.hour, nxt.minute) == (18, 8, 0)
    leap = CronSchedule("0 0 29 2 *")
    nxt = leap.next_after(datetime(2025, 3, 1, tzinfo=timezone.utc), UTC)
    assert (nxt.year, nxt.month, nxt.day) == (2028, 2, 29)


def test_impossible_date_still_bad_cron():
    sched = CronSchedule("0 0 30 2 *")
    with pytest.raises(RoutineError) as excinfo:
        sched.next_after(datetime(2026, 1, 1, tzinfo=timezone.utc), UTC)
    assert excinfo.value.code == "bad_cron"
