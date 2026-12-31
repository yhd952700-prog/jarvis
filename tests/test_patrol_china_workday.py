"""Patrol takeover100: chinese-calendar China workday single-exit guard."""
import datetime

from src.common.china_workday import china_workday_detail, is_china_workday


def test_holiday_and_adjusted_workday():
    # 2026-01-01 元旦假; 2026-02-14 周六调休上班 (春节前)
    assert is_china_workday(datetime.date(2026, 1, 1)) is False
    assert is_china_workday(datetime.date(2026, 2, 14)) is True
    assert is_china_workday(datetime.date(2026, 12, 30)) is True
    detail = china_workday_detail(datetime.date(2026, 10, 1))
    assert detail == {"workday": False, "holiday": True,
                      "holiday_name": "National Day", "in_lieu": False}


def test_iso_string_and_datetime():
    assert is_china_workday("2026-02-14") is True
    assert is_china_workday(datetime.datetime(2026, 1, 1, 9, 0)) is False


def test_garbage_and_out_of_range_fail_closed():
    assert is_china_workday(None) is None
    assert is_china_workday(20260101) is None
    assert is_china_workday(True) is None
    assert is_china_workday("not-a-date") is None
    assert is_china_workday(datetime.date(2003, 1, 1)) is None
    assert is_china_workday(datetime.date(2028, 6, 1)) is None
    assert china_workday_detail(None) is None
    assert china_workday_detail(datetime.date(2028, 6, 1)) is None
