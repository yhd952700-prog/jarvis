"""CSV 表格形状判定唯一权威（csv-check 20261227）。

管线 sink/source、报表、成本导出残留面：公式格/表头绝不
原样进 CSV（公式判定委托 csv_guard TS 核心，不另立副本）、
容器绝不 repr 骑行（敏感键清洗委托 export_value）、分隔符
垃圾绝不裸崩/造畸形表、无表头首行绝不被吞、重复表头绝不
静默覆盖、参差行绝不产 None 键、后批新列绝不半批落盘。
存量坏行不回写不删。
"""
from __future__ import annotations
from src.common.policy_value import RAISE_VERDICT_KEYS

import json
import math
from typing import Any, Dict, List, Optional, Sequence
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_csv_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_csv_method = _failure_method_or_none

__all__ = [
    "csv_cell",
    "csv_error_parts",
    "csv_verdict_or_none",
    "judged_csv_method",
    "judged_csv_params",
    "judged_csv_space",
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
    if type(value) in (dict, list, tuple):
        cleaned = clean_export_value(value)
        return csv_safe_cell(json.dumps(
            cleaned, ensure_ascii=False, separators=(", ", ": ")))
    return ""


def csv_fieldnames_or_none(
        records: Sequence[Any]) -> Optional[List[str]]:
    """首批列名并集（保序）；非 dict 行/非文本键读 None。"""
    # Exact containers only: an evil list/dict subclass iter
    # hook crashed the judgement (guard-value cluster10).
    if type(records) not in (list, tuple):
        return None
    names: List[str] = []
    for record in records:
        if type(record) is not dict:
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
    if type(raw) not in (list, tuple):
        return []
    names: List[str] = []
    used = set()
    for index, value in enumerate(raw, start=1):
        base = value.strip() if type(value) is str else ""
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
    if type(names) not in (list, tuple):
        return {}
    if type(cells) not in (list, tuple):
        cells = ()
    row: Dict[str, Any] = {
        name: (cells[i] if i < len(cells) else "")
        for i, name in enumerate(names) if type(name) is str
    }
    if len(cells) > len(names):
        key, suffix = "_extra", 2
        while key in row:
            key = f"_extra_{suffix}"
            suffix += 1
        row[key] = list(cells[len(names):])
    return row


def judged_csv_params(value: Any) -> Optional[Dict[str, Any]]:
    """Plain mapping params, secret keys dropped; evil dict
    subclass hooks never run (csv-check 续批 b)."""
    from types import MappingProxyType

    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    return failure_params_or_none(value)


def csv_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'csv guard core refused')


def csv_verdict_or_none(value: Any, facts: Any) -> Optional[Dict[str, Any]]:
    """TS csv-guard verdict: only the emitted shape, consistent
    with the probe facts. Unknown action never passes a cell."""
    if type(value) is not dict or type(facts) is not dict:
        return None
    action = value.get("action")
    if action == "raise":
        if set(value) != RAISE_VERDICT_KEYS:
            return None
        source = value["source"]
        return value if type(source) is str and source \
            and facts.get("error_source") == source else None
    if action not in ("passthrough", "prefix_quote") \
            or set(value) != {"action"}:
        return None
    if facts.get("error_source"):
        return None
    if action == "prefix_quote":
        head = facts.get("head_code")
        if facts.get("value_kind") != "str" or type(head) is not int:
            return None
    return value
