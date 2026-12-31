"""表格读面形状判定唯一权威（spreadsheet-check 20261227）。

xlsx 工具读面此前无界：5000 列、32767 字单元格、任意多
工作表名全回调用方；垃圾 max_rows 裸崩/负数假空；容器
sheet 的 KeyError repr 骑行 secret；无 zip 炸弹声明体积
守卫（提取面 _zip_is_safe 有，工具读面没有）；evil str
子类被工具包装照收。判定只在本模块，限额与既有面
对齐：列 100（ExtractionLimits.max_spreadsheet_cols）、
单元格文本 5000（生成面 sheet_cell 上限）、解压声明
150MB（max_uncompressed_bytes）。截断如实标 truncated，
绝不静默冒充完整。
"""
from __future__ import annotations

from src.common.policy_value import EMPTY_DOT_SEGMENTS

import math
import zipfile
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Tuple

__all__ = [
    "MAX_SHEET_COLS",
    "MAX_SHEET_CELL_TEXT",
    "MAX_SHEET_NAMES",
    "MAX_LEDGER_SHEETS",
    "MAX_LEDGER_ROWS",
    "MAX_LEDGER_SHARED_STRINGS",
    "judged_xlsx_path",
    "judged_sheet_name",
    "judged_max_rows",
    "judged_cell_value",
    "judged_ledger_number",
    "judged_workbook_sheet_target",
    "check_xlsx_zip_declared_size",
    "check_xlsx_no_duplicate_entries",
]

MAX_SHEET_COLS = 100
MAX_SHEET_CELL_TEXT = 5000
MAX_SHEET_NAMES = 100
# 台账 xlsx 解析器（xlsx-check 20261227）：表数与表名面同口径，
# 总行数与快照清洗 entries 封顶同口径，超限 fail-closed
# 绝不静默截断冒充巡检完整。
MAX_LEDGER_SHEETS = MAX_SHEET_NAMES
MAX_LEDGER_ROWS = 100_000
MAX_LEDGER_SHARED_STRINGS = 1_000_000
_MAX_PATH = 4096
_MAX_SHEET_NAME = 100
_MAX_UNCOMPRESSED = 150 * 1024 * 1024


def judged_xlsx_path(value: Any) -> str:
    """路径只认 exact str/Path 有界无控制字符，绝不 str() 容器。"""
    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    if type(value) is not str or not value.strip() \
            or len(value) > _MAX_PATH \
            or any(ord(c) < 32 for c in value):
        raise ValueError("表格路径不合法。")
    return value


def judged_sheet_name(value: Any) -> str:
    """sheet 名只认 exact str 有界；空读默认表。"""
    if value is None:
        return ""
    if type(value) is not str or len(value) > _MAX_SHEET_NAME \
            or any(ord(c) < 32 for c in value):
        raise ValueError("sheet 名不合法。")
    return value


def judged_max_rows(value: Any) -> int:
    """max_rows 只认 exact int 1..1000，假值串/负数绝不假空。"""
    if type(value) is not int or not 1 <= value <= 1000:
        raise ValueError("max_rows 只支持 1 到 1000。")
    return value


def judged_cell_value(value: Any) -> Tuple[Any, bool]:
    """一格读值 -> (值, 是否截断)。文本封顶，非有限数读
    文本标记，日期等其它类型有界文本，绝不原样骑行。"""
    if value is None or type(value) is bool or type(value) is int:
        return value, False
    if type(value) is float:
        if math.isfinite(value):
            return value, False
        return str(value), False
    if type(value) is str:
        if len(value) > MAX_SHEET_CELL_TEXT:
            return value[:MAX_SHEET_CELL_TEXT], True
        return value, False
    try:
        text = str(value)
    except Exception:  # evil __str__ reads as its type name
        text = type(value).__name__
    return text[:200], len(text) > 200


def judged_ledger_number(raw: Any):
    """台账数字格原文 -> 有限 int/float 或 None。

    inf/NaN（1e999 等）绝不 int() 裸崩、绝不冒充计数；
    非数字文本原样返回交下游文本判定（旧口径）。"""
    if type(raw) is not str or len(raw) > 64:
        return None
    try:
        number = float(raw)
    except ValueError:
        return raw[:MAX_SHEET_CELL_TEXT]
    if not math.isfinite(number):
        return None
    if number == int(number) and abs(number) <= 10**15:
        return int(number)
    return number


def judged_workbook_sheet_target(target: Any):
    """workbook rels Target -> 包内 worksheet 路径或 None。

    只认 xl/worksheets/*.xml，穿越/外链/绝对异路径拒绝。"""
    if type(target) is not str or not target or len(target) > 512 \
            or any(ord(c) < 32 for c in target) or "\\" in target:
        return None
    path = target[1:] if target.startswith("/") else target
    if not path.startswith("xl/"):
        path = "xl/" + path
    parts = path.split("/")
    if any(part in EMPTY_DOT_SEGMENTS for part in parts):
        return None
    if not path.startswith("xl/worksheets/") \
            or not path.endswith(".xml") or len(parts) != 3:
        return None
    return path


def check_xlsx_no_duplicate_entries(names) -> None:
    """相关 zip 条目重复即拒绝：后者胜会静默换表内容。"""
    if type(names) not in (list, tuple):
        raise ValueError("表格文件条目形状无效。")
    seen = set()
    for name in names:
        if type(name) is not str:
            continue
        if name in ("xl/sharedStrings.xml", "xl/workbook.xml",
                    "xl/_rels/workbook.xml.rels") \
                or (name.startswith("xl/worksheets/")
                    and name.endswith(".xml")):
            if name in seen:
                raise ValueError("表格文件条目重复。")
            seen.add(name)


def check_xlsx_zip_declared_size(path: str) -> None:
    """zip 炸弹守卫：声明解压体积超限在解析前拒绝，
    与提取面 _zip_is_safe 同口径。非 zip 中性拒绝。"""
    try:
        with zipfile.ZipFile(path) as archive:
            total = sum(info.file_size for info in archive.infolist())
    except (zipfile.BadZipFile, OSError):
        raise ValueError("表格文件损坏或格式不合法。") from None
    if total > _MAX_UNCOMPRESSED:
        raise ValueError("表格解压后体积过大。")
