"""进程监管形状判定唯一权威（supervisor-check 2026-12-27）。

process_supervisor 共用：程序名（状态文件单段名）、命令 argv、计数、
时长、RSS 上限、路径、kind、存量状态恢复字段、env 数值。垃圾一律
读 None，调用方决定 raise 还是回默认，绝不 repr 骑行、绝不把裸串
逐字拆成 argv、绝不让 NaN/Inf 时长进退避与停机判定。
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

MAX_NAME_LEN = 128
MAX_ARGV_ITEMS = 256
MAX_ARG_LEN = 8192
MAX_FAILURES = 10_000
MAX_SECONDS = 86_400.0
MAX_MULTIPLIER = 1000.0
MAX_RSS_LIMIT_KB = 10**15
MAX_TEXT_LEN = 512
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def clean_name(value: Any) -> str | None:
    """状态文件单段名：拒穿越/分隔符/点开头/容器/控制字符。"""
    if not isinstance(value, str) or not value or len(value) > MAX_NAME_LEN:
        return None
    if ".." in value or not _NAME.match(value):
        return None
    return value


def clean_command(value: Any) -> list[str] | None:
    """argv 只认 list/tuple 真文本；裸串不逐字拆，容器不 repr。"""
    if not isinstance(value, (list, tuple)) or not value:
        return None
    if len(value) > MAX_ARGV_ITEMS:
        return None
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or len(item) > MAX_ARG_LEN:
            return None
        if "\x00" in item:
            return None
        try:
            item.encode("utf-8")
        except UnicodeEncodeError:
            return None
        out.append(item)
    if not out[0]:
        return None
    return out


def clean_count(value: Any, *, minimum: int = 1,
                maximum: int = MAX_FAILURES) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if minimum <= value <= maximum else None


def clean_seconds(value: Any, *, minimum: float = 0.0,
                  exclusive_minimum: bool = False,
                  maximum: float | None = MAX_SECONDS) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or (maximum is not None and out > maximum):
        return None
    if exclusive_minimum:
        return out if out > minimum else None
    return out if out >= minimum else None


def clean_multiplier(value: Any, *, capped: bool = True) -> float | None:
    return clean_seconds(
        value, minimum=1.0,
        maximum=MAX_MULTIPLIER if capped else None)


def clean_rss_limit_kb(value: Any) -> int | None:
    """None 合法（无上限）；其余只认真正 int。"""
    if value is None:
        return None
    return clean_count(value, minimum=1, maximum=MAX_RSS_LIMIT_KB)


def clean_path(value: Any) -> Path | None:
    if isinstance(value, Path):
        value = str(value)
    if not isinstance(value, str) or not value.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return Path(value)


def clean_kind(value: Any, allowed: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return value if value in tuple(allowed) else None


def judged_count_or_zero(value: Any) -> int:
    """存量计数读面：垃圾读 0，不崩不骑行。"""
    out = clean_count(value, minimum=0)
    return out if out is not None else 0


def judged_seconds_or_none(value: Any) -> float | None:
    return clean_seconds(value)


def clean_text_or_none(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    text = " ".join(value.split())[:MAX_TEXT_LEN]
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text or None


def clean_exit_code(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if -1024 <= value <= 65535 else None


def parse_env_float(raw: Any) -> float | None:
    """env 数值：垃圾/NaN/Inf 读 None，调用方回默认不崩启动。"""
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        out = float(raw)
    except ValueError:
        return None
    return out if math.isfinite(out) else None


def parse_env_int(raw: Any) -> int | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        return int(raw, 10)
    except ValueError:
        return None
