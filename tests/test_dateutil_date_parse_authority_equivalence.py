"""python-dateutil 日期串解析唯一权威等价/负测（全球扩展第十二批分片 B）。

旧面：ai/tools/builtin.DateTimeTool._parse_date 手写 7 格式 strptime
轮询（%Y-%m-%d %H:%M:%S / %Y-%m-%d / %Y/%m/%d / %d/%m/%Y /
%m/%d/%Y / %Y-%m-%dT%H:%M:%S / %Y%m%d）。
探针实测旧契约：斜杠 d/m/Y 优先（01/02/2026 = 2 月 1 日，
12/31/2026 回落 m/d）、ISO/YMD/紧凑 YYYYMMDD 接受；
带首尾空白、HH:MM、ISO 时区/小数秒、月份名日期全误拒。
裸换 dateutil 的分歧（探针实测）：dayfirst 误读 ISO
（2026-01-02 -> 2 月 1 日）、残缺日期填今天（2026 -> 今日月日）、
两位年误读（01/02/26 -> 2001-02-26）。

新契约（src/common/date_parse.parse_date_string 单出口，dateutil 委托）：
- 旧 7 格式逐字等价，含斜杠日优先与 m/d 回落；
- 首尾空白、HH:MM、小数秒、ISO 时区（aware 转 UTC naive，
  保下游 add_days/diff 的 naive 算术契约）、月份名日期由误拒转接受；
- 残缺日期（年/年-月）、两位年、相对词、尾随垃圾、非法月日时
  fail-closed 抛 ValueError，文案保 "Could not parse date: <原文>"。
"""

from __future__ import annotations

from datetime import datetime

import pytest

from src.ai.tools.builtin import DateTimeTool
from src.common.date_parse import parse_date_string


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("2026-01-02 03:04:05", datetime(2026, 1, 2, 3, 4, 5)),
        ("2026-01-02", datetime(2026, 1, 2)),
        ("2026/01/02", datetime(2026, 1, 2)),
        ("01/02/2026", datetime(2026, 2, 1)),  # 斜杠日优先（旧契约）
        ("12/31/2026", datetime(2026, 12, 31)),  # d/m 不成立回落 m/d
        ("31/12/2026", datetime(2026, 12, 31)),
        ("02/13/2026", datetime(2026, 2, 13)),
        ("2026-01-02T03:04:05", datetime(2026, 1, 2, 3, 4, 5)),
        ("20260102", datetime(2026, 1, 2)),
        ("2026-1-2", datetime(2026, 1, 2)),
        ("0001-01-01", datetime(1, 1, 1)),
        ("9999-12-31", datetime(9999, 12, 31)),
        ("2024-02-29", datetime(2024, 2, 29)),
    ],
)
def test_legacy_formats_equivalent(raw, expected):
    assert parse_date_string(raw) == expected
    assert DateTimeTool._parse_date(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        (" 2026-01-02 ", datetime(2026, 1, 2)),
        ("2026-01-02 03:04", datetime(2026, 1, 2, 3, 4)),
        ("2026-01-02T03:04:05.123456", datetime(2026, 1, 2, 3, 4, 5, 123456)),
        # aware 转 UTC naive：03:04:05+08:00 = 前日 19:04:05 UTC
        ("2026-01-02T03:04:05+08:00", datetime(2026, 1, 1, 19, 4, 5)),
        ("2026-01-02T03:04:05Z", datetime(2026, 1, 2, 3, 4, 5)),
        ("Jan 2, 2026", datetime(2026, 1, 2)),
        ("2 Jan 2026", datetime(2026, 1, 2)),
        ("2 January 2026 03:04:05", datetime(2026, 1, 2, 3, 4, 5)),
    ],
)
def test_previously_rejected_now_accepted(raw, expected):
    result = parse_date_string(raw)
    assert result == expected
    assert result.tzinfo is None


@pytest.mark.parametrize(
    "raw",
    [
        "2026",  # 残缺：裸 dateutil 会填今天月日
        "2026-01",  # 残缺：裸 dateutil 会填今天日
        "01/02/26",  # 两位年：裸 dateutil 误读 2001-02-26
        "tomorrow",
        "next Friday",
        "2026-13-01",
        "2026-02-30",
        "2023-02-29",
        "20260230",
        "13/13/2026",
        "2026-01-02junk",
        "2026-01-02 25:00:00",
        "2026-01-02 03:60:00",
        "",
        "   ",
        "not a date",
        "2026/13/01",
    ],
)
def test_invalid_fail_closed(raw):
    with pytest.raises(ValueError) as exc:
        parse_date_string(raw)
    assert str(exc.value) == f"Could not parse date: {raw}"


def test_tool_operations_keep_contract():
    tool = DateTimeTool()
    parsed = tool._execute(operation="parse", date_str="01/02/2026")
    assert parsed["parsed"] == "2026-02-01T00:00:00"
    assert parsed["month"] == 2 and parsed["day"] == 1
    added = tool._execute(operation="add_days", date_str="2026-01-31", days=1)
    assert added["result"] == "2026-02-01"
    # aware 与 naive 混排 diff 不崩（统一 UTC naive）
    diff = tool._execute(
        operation="diff",
        date_str="2026-01-02T03:04:05+08:00",
        date_str2="2026-01-02",
    )
    assert diff["days_diff"] == 0
    assert diff["seconds_diff"] == pytest.approx(4 * 3600 + 55 * 60 + 55)
    with pytest.raises(ValueError, match="Could not parse date"):
        tool._execute(operation="parse", date_str="2026")
