"""CSV 表格形状判定唯一权威（csv-check 20261227）。

管线 sink/source、报表、成本导出残留面：公式格/表头绝不
原样进 CSV（公式判定委托 csv_guard TS 核心，不另立副本）、
容器绝不 repr 骑行（敏感键清洗委托 export_value）、分隔符
垃圾绝不裸崩/造畸形表、无表头首行绝不被吞、重复表头绝不
静默覆盖、参差行绝不产 None 键、后批新列绝不半批落盘。
存量坏行不回写不删。
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Optional, Sequence

__all__ = [
    "csv_cell",
    "csv_delimiter_or_none",
    "csv_fieldnames_or_none",
    "csv_header_names",
    "csv_row_dict",
]

_BAD_DELIMITERS = frozenset({"\r", "\n", '"', "\x00"})


def csv_delimiter_or_none(value: Any) -> Optional[str]:
    """分隔符只认单字符文本；引号/换行/NUL 造畸形表，拒。"""
    if not isinstance(value, str):
        return None
    text = str.__str__(value)
    if len(text) != 1 or text in _BAD_DELIMITERS:
        return None
    return text


def csv_cell(value: Any) -> Any:
    """单元格判定：文本走 csv_guard 公式中和；标量原样；
    容器清洗敏感键后 JSON 文本；其余读空，绝不 repr。"""
    from src.common.csv_guard import csv_safe_cell
    from src.common.export_value import clean_export_value

    if value is None:
        return ""
    if isinstance(value, str):
        return csv_safe_cell(value)
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else ""
    if isinstance(value, (dict, list, tuple)):
        cleaned = clean_export_value(value)
        return csv_safe_cell(json.dumps(
            cleaned, ensure_ascii=False, separators=(", ", ": ")))
    return ""


def csv_fieldnames_or_none(
        records: Sequence[Any]) -> Optional[List[str]]:
    """首批列名并集（保序）；非 dict 行/非文本键读 None。"""
    names: List[str] = []
    for record in records:
        if not isinstance(record, dict):
            return None
        for key in record:
            if not isinstance(key, str):
                return None
            name = str.__str__(key)
            if name not in names:
                names.append(name)
    return names


def csv_header_names(raw: Sequence[Any]) -> List[str]:
    """读面表头：空名补 col_N、重复名后缀 _2/_3 不覆盖。"""
    names: List[str] = []
    used = set()
    for index, value in enumerate(raw, start=1):
        base = value.strip() if isinstance(value, str) else ""
        if not base:
            base = f"col_{index}"
        name, suffix = base, 2
        while name in used:
            name = f"{base}_{suffix}"
            suffix += 1
        used.add(name)
        names.append(name)
    return names


def csv_row_dict(names: Sequence[str],
                 cells: Sequence[Any]) -> Dict[str, Any]:
    """参差行：缺格读空、多格入 _extra（撞名后缀），无 None 键。"""
    row: Dict[str, Any] = {
        name: (cells[i] if i < len(cells) else "")
        for i, name in enumerate(names)
    }
    if len(cells) > len(names):
        key, suffix = "_extra", 2
        while key in row:
            key = f"_extra_{suffix}"
            suffix += 1
        row[key] = list(cells[len(names):])
    return row
