"""ISO8601 时间解析唯一权威（python-dateutil，全球扩展第十二批分片 A）。

旧面是 src 内 24 处手写 ``replace("Z", "+00:00")`` +
``datetime.fromisoformat``（19 个文件各写一份）。实测旧面两类缺陷：

- 拒绝合法 ISO8601：小写 ``z`` 后缀、序数日（``2026-353``）均抛
  ValueError，外部系统（Google Calendar、webhook、技能包）给出的
  合法时间戳会被误判为解析失败、按过期/无效 fail-closed 处理。
- ``replace`` 是全串替换而非后缀限定，口径靠每处手写自觉，
  24 份拷贝无单一判定点。

本模块是全仓唯一的「ISO8601 字符串 -> datetime」出口，判定写死：

1. 去首尾空白后走 ``dateutil.parser.isoparse``（python-dateutil
   已直接声明 >=2.9.0,<3.0.0、锁 2.9.0.post0、BSD-3-Clause，
   此前 src 零 import、只作 croniter/calendar 链传递依赖）。
2. naive 输入仍返回 naive——无时区按 UTC 还是本地归调用方既有
   逻辑，本出口不擅自盖时区。
3. 非法输入 fail-closed 抛 ValueError（dateutil ParserError 本就是
   ValueError 子类），绝不猜测修补：``2026/12/19``、
   ``Dec 19 2026`` 等非 ISO 串一律拒绝。

调用方保留各自错误契约：None 回落、过期 fail-closed、中文报错
均在调用方原处，不随本出口改变。内部存储的 ``isoformat()``
往返读回不在本面（那是自产自销的确定格式，非外部 ISO 输入）。
"""

from __future__ import annotations

from datetime import datetime

from dateutil.parser import isoparse


def parse_iso_datetime(value: str) -> datetime:
    """解析 ISO8601 时间字符串；非法抛 ValueError，空串同样拒绝。

    非字符串抛 TypeError（与旧 ``datetime.fromisoformat`` 一致）；
    需要空值/None 语义的调用方先自行判空。
    """
    if not isinstance(value, str):
        raise TypeError(
            f"parse_iso_datetime() argument must be str, not {type(value).__name__}"
        )
    text = value.strip()
    if not text:
        raise ValueError("ISO datetime string is empty")
    return isoparse(text)
