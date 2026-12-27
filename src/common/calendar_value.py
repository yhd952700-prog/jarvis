"""日历形状判定唯一权威（calendar-check 20261227）。

残留面：本机日历 store 的入参/存量行/账号集/提醒窗与
.ics/CalDAV 入口形状。标题倒置、UID upsert、空账号集、
写闸与 UTC 窗口排序归既有 TS 判定/前批，本模块只判形状：
容器/垃圾/无界文本不进 sqlite、不进 IPC 信封、不回吐；
裸串账号集是一个 principal 不是逐字拆；一坏存量行跳过
不毒化整表；提醒分钟有界。存量坏行只跳过不回写不删。
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, List, Optional

TITLE_MAX = 1000
LOCATION_MAX = 1000
DESCRIPTION_MAX = 10000
ID_MAX = 256
ACCOUNT_MAX = 256
UID_MAX = 256
SOURCE_MAX = 64
DUE_MINUTES_DEFAULT = 60
DUE_MINUTES_MAX = 1440

__all__ = [
    "account_ids_or_none", "account_or_none", "calendar_error_parts",
    "datetime_or_none", "due_minutes", "event_id_or_none",
    "judged_calendar_method", "judged_calendar_params",
    "judged_calendar_space", "path_or_none", "text_or_none",
]


def text_or_none(value: Any, max_len: int, *,
                 allow_empty: bool = False) -> Optional[str]:
    """有界真文本（strip 后）；容器/超界/空（不许空时）读 None。"""
    if not isinstance(value, str) or len(value) > max_len:
        return None
    text = value.strip()
    if not text:
        return "" if allow_empty else None
    if any(ord(ch) < 32 and ch not in "\n\t" for ch in text):
        return None
    return text


def account_or_none(value: Any) -> Optional[str]:
    """账号 principal：空串是分账前旧数据合法值，容器读 None。"""
    return text_or_none(value, ACCOUNT_MAX, allow_empty=True)


def event_id_or_none(value: Any) -> Optional[str]:
    return text_or_none(value, ID_MAX)


def account_ids_or_none(value: Any) -> Optional[List[str]]:
    """账号集：None 不过滤；裸串一个 principal；垃圾元素丢弃
    （全垃圾读空集 fail-closed），去重保序。"""
    if value is None:
        return None
    if isinstance(value, str):
        account = account_or_none(value)
        return [account] if account is not None else []
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    ids: List[str] = []
    for item in value:
        account = account_or_none(item)
        if account is not None and account not in ids:
            ids.append(account)
    return ids


def datetime_or_none(value: Any) -> Optional[datetime]:
    """真 datetime，或 date 按当天 00:00 UTC（全天日程）；其余 None。"""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day,
                        tzinfo=timezone.utc)
    return None


def due_minutes(value: Any) -> int:
    """提醒窗分钟：真 int 钳 [1,1440]，垃圾读默认 60。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return DUE_MINUTES_DEFAULT
    return max(1, min(DUE_MINUTES_MAX, value))


def path_or_none(value: Any) -> Optional[Path]:
    if isinstance(value, Path):
        return value
    if isinstance(value, str) and value.strip() and len(value) <= 4096:
        return Path(value)
    return None


def judged_calendar_space(value: Any) -> Optional[str]:
    """双引擎 calendar.store 信封 Space（账号 envelope）：
    有界账号文本，容器/超界/空读 None，不 repr 骑行。"""
    account = account_or_none(value)
    return account or None


def judged_calendar_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_calendar_params(value: Any) -> Optional[dict]:
    """真映射 params，secret 键丢弃；裸串/容器读 None。"""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def calendar_error_parts(error: Any, label: str) -> dict:
    """判定错误部件；中性标签，容器不 repr 骑行。"""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = label
    return parts
