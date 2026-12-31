"""Sole authority for tally/inventory shapes (tally-check 20261227)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def judged_busy_timeout_ms(value: Any, default: int = 5000) -> int:
    if type(value) is not int:
        return default
    return max(0, min(value, 60000))


def judged_paths(value: Any) -> list[Path]:
    if isinstance(value, (str, bytes, os.PathLike)) or value is None:
        return [Path(value)] if isinstance(value, os.PathLike) else []
    if type(value) not in (list, tuple, set, frozenset):
        return []
    try:
        items = list(value)
    except TypeError:
        return []
    out: list[Path] = []
    for item in items[:10000]:
        if isinstance(item, os.PathLike):
            out.append(Path(item))
        elif type(item) is str and item and "\x00" not in item:
            out.append(Path(item))
    return out


def judged_table_names(value: Any) -> list[str] | None:
    """None = garbage shape (fail-closed); list = judged names only."""
    if type(value) not in (list, tuple, set, frozenset):
        return None
    try:
        items = list(value)
    except TypeError:
        return None
    out: list[str] = []
    for item in items[:10000]:
        if type(item) is str and item and len(item) <= 512 and "\x00" not in item:
            if item not in out:
                out.append(item)
    return out


def judged_expected(value: Any) -> dict[str, list[str] | None] | None:
    if not isinstance(value, dict):
        return None
    out: dict[str, list[str] | None] = {}
    for key, tables in list(dict.items(value))[:10000]:
        if isinstance(key, str) and key and len(key) <= 4096 and "\x00" not in key:
            out[key] = judged_table_names(tables)
        else:
            out[""] = None
    return out


def judged_positive_id(value: Any) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError("invalid inventory id")
    return value


def judged_id_list(value: Any) -> list[int] | None:
    if value is None:
        return None
    if type(value) not in (list, tuple):
        raise ValueError("invalid inventory id list")
    try:
        items = list(value)
    except TypeError:
        raise ValueError("invalid inventory id list") from None
    if len(items) > 1000:
        raise ValueError("invalid inventory id list")
    return [judged_positive_id(i) for i in items]


def judged_limit(value: Any, default: int = 50, maximum: int = 250) -> int:
    if type(value) is not int or type(maximum) is not int:
        raise ValueError("invalid inventory limit")
    return max(1, min(value, maximum))


def judged_available(value: Any) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("invalid inventory available")
    return value


def judged_adjustment(value: Any) -> int:
    if type(value) is not int:
        raise ValueError("invalid inventory adjustment")
    return value


def judged_flag(value: Any) -> bool:
    if not isinstance(value, bool):
        raise ValueError("invalid inventory flag")
    return value
