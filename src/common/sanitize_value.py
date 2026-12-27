"""清洗面形状判定唯一权威（sanitize-check 20261226）。

清洗函数收容器/bytes/bool 时绝不 str() repr 骑行：文本只认 str
（safe_name 另认 int 数字名，既有契约），None 读空，其余判坏。
旗标只有真 True。Windows 保留名首段判定供文件名清洗共用。
"""
from __future__ import annotations

from typing import Any, Optional

_WINDOWS_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)


def judged_text(value: Any, *, allow_int: bool = False) -> Optional[str]:
    """str 原样；None 读 ""；allow_int 时 int（非 bool）转文本；其余 None=坏形状。"""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if allow_int and isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return None


def only_true(value: Any) -> bool:
    return value is True


def windows_reserved(name: str) -> bool:
    stem = name.split(".", 1)[0].strip().upper()
    return stem in _WINDOWS_RESERVED
