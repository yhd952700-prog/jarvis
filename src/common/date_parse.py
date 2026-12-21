"""日期串解析唯一权威（python-dateutil，全球扩展第十二批分片 B）。

旧面是 ai/tools/builtin.DateTimeTool._parse_date 手写 7 格式
strptime 轮询。带首尾空白、HH:MM、ISO 时区/小数秒、月份名
日期全被误拒；每加一种格式就要再改一处手写表。

裸换 ``dateutil.parser.parse`` 有三处实测分歧，本模块单出口收紧：

1. ``dayfirst=True`` 会误读 ISO（2026-01-02 -> 2 月 1 日），
   ``dayfirst=False`` 又改掉旧契约的斜杠日优先
   （01/02/2026 旧 = 2 月 1 日）。按形状分流：年优先形状走
   ``yearfirst=True``，斜杠 d/m/Y 形状走 ``dayfirst=True``
   （12/31 这类 d/m 不成立时 dateutil 自动回落 m/d，与旧面一致）。
2. 残缺日期裸 dateutil 会拿今天补齐（2026 -> 今日月日、
   2026-01 -> 今日日），两位年会被误读（01/02/26 ->
   2001-02-26）。形状门只放行完整年月日（四位年），其余
   fail-closed，绝不猜测补齐。
3. 带时区输入转 UTC naive 返回，保调用方 add_days/diff 的
   naive 算术契约（aware 与 naive 混排不崩）。

非法输入抛 ``ValueError("Could not parse date: <原文>")``，
与旧面文案逐字一致。账本摄入面（tasks/content_patrol 的
Excel 序列日期 + 内嵌日期搜索）语义不同，不经此出口。
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from dateutil import parser as _parser

_TIME = (
    r"(?:[T ]\d{1,2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?"
    r"(?:\s*(?:Z|UTC|GMT|[+-]\d{2}:?\d{2}))?)?"
)
# 年优先形状：ISO / Y/M/D / 紧凑 YYYYMMDD / 月份名
_YEARFIRST = re.compile(
    r"^(?:"
    r"\d{4}[-/]\d{1,2}[-/]\d{1,2}" + _TIME
    + r"|\d{8}"
    r"|[A-Za-z]{3,9}\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}" + _TIME
    + r"|\d{1,2}(?:st|nd|rd|th)?[- ][A-Za-z]{3,9}[- ,]+\d{4}" + _TIME
    + r")$"
)
# 斜杠日优先形状（旧契约 d/m/Y 优先、m/d 回落）
_DAYFIRST = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}" + _TIME + r"$")


def parse_date_string(date_str: str) -> datetime:
    """解析完整日期串为 naive datetime；非法抛 ValueError。

    只接受完整年月日（四位年）：年优先形状（ISO/YMD/紧凑/
    月份名）与斜杠 d/m/Y 形状，可带 HH:MM[:SS[.ffffff]] 与
    时区（aware 转 UTC naive）。残缺日期、两位年、相对词、
    尾随垃圾一律拒绝，不补齐不猜测。
    """
    text = date_str.strip() if isinstance(date_str, str) else ""
    if _DAYFIRST.match(text):
        kwargs = {"dayfirst": True}
    elif _YEARFIRST.match(text):
        kwargs = {"yearfirst": True}
    else:
        raise ValueError(f"Could not parse date: {date_str}")
    try:
        parsed = _parser.parse(text, **kwargs)
    except (ValueError, OverflowError):
        raise ValueError(f"Could not parse date: {date_str}") from None
    if parsed.tzinfo is not None:
        try:
            parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
        except (ValueError, OverflowError):
            raise ValueError(f"Could not parse date: {date_str}") from None
    return parsed
