"""R3 F-2 回归：DST 秋季回拨重复小时内例程只触一次。

根因：CronSchedule.next_after 直接采用 croniter 对 fold 小时的双解，
纽约 `30 1 * * *` 在 2026-11-01 先后算出 05:30 UTC（01:30 EDT）与
06:30 UTC（01:30 EST）两个到点，同一本地墙钟时刻被执行两次。
口径：同一墙钟时刻在 fold 日只触一次；春跳顺延、普通日、月度/年度
锚点行为不变。
"""
from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from src.tasks.routines import CronSchedule

NY = ZoneInfo("America/New_York")


def _next_utc(expr: str, after_utc: str) -> datetime:
    after = datetime.fromisoformat(after_utc).replace(tzinfo=timezone.utc)
    return CronSchedule(expr).next_after(after, NY)


def test_fall_back_repeated_hour_fires_once():
    # 回拨日（2026-11-01）01:30 首次到点：05:30 UTC（EDT）。
    first = _next_utc("30 1 * * *", "2026-11-01T04:00:00")
    assert first == datetime(2026, 11, 1, 5, 30, tzinfo=timezone.utc)
    assert first.astimezone(NY).strftime("%H:%M") == "01:30"
    # 从刚触发的到点推进：不得再给出 06:30 UTC 的第二解（同一墙钟
    # 时刻 01:30 EST），直接跳到次日 01:30 EST（06:30 UTC 次日）。
    second = _next_utc("30 1 * * *", first.isoformat())
    assert second == datetime(2026, 11, 2, 6, 30, tzinfo=timezone.utc)
    assert second.astimezone(NY).strftime("%Y-%m-%d %H:%M") == "2026-11-02 01:30"


def test_fall_back_day_other_times_unaffected():
    # 回拨日非重复小时的例程照常：02:30 当天只出现一次（EST）。
    nxt = _next_utc("30 2 * * *", "2026-11-01T04:00:00")
    assert nxt == datetime(2026, 11, 1, 7, 30, tzinfo=timezone.utc)
    # 重复小时内每小时例程：01:00 EDT 之后是 02:00 EST（墙钟不同，不去重）。
    nxt = _next_utc("0 * * * *", "2026-11-01T05:00:00")
    assert nxt == datetime(2026, 11, 1, 7, 0, tzinfo=timezone.utc)


def test_spring_forward_gap_still_shifts():
    # 春跳日（2026-03-08）02:30 不存在：顺延口径不变（croniter 既有行为）。
    before = _next_utc("30 2 * * *", "2026-03-08T06:00:00")
    after = _next_utc("30 2 * * *", before.isoformat())
    assert after > before
    assert after.astimezone(NY).day == 9  # 次日恢复 02:30，不重复不丢失


def test_ordinary_day_unchanged():
    nxt = _next_utc("30 1 * * *", "2026-11-17T04:00:00")
    assert nxt == datetime(2026, 11, 17, 6, 30, tzinfo=timezone.utc)
    nxt2 = _next_utc("30 1 * * *", nxt.isoformat())
    assert nxt2 == datetime(2026, 11, 18, 6, 30, tzinfo=timezone.utc)


def test_monthly_and_yearly_anchors_unchanged():
    monthly = _next_utc("0 9 1 * *", "2026-11-15T00:00:00")
    assert monthly.astimezone(NY).strftime("%Y-%m-%d %H:%M") == "2026-12-01 09:00"
    yearly = _next_utc("0 9 29 2 *", "2026-03-01T00:00:00")
    assert yearly.astimezone(NY).strftime("%Y-%m-%d %H:%M") == "2028-02-29 09:00"
