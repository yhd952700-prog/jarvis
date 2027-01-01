"""S3-4 试点 Bot「内容巡检」：只读巡检内容生产台账与进度，异常即报。

定版第八节试点 Bot 口径：盯内容生产台账与进度。此为 Jarvis 侧的
只读巡检用途，与贸易生产线互不隶属、互不指挥。

铁律（全模块有效）：

* **对贸易侧只读**：内容生产台账是外部数据源——适配器只以只读方式
  打开文件（zipfile 读 / ``Path.read_text``），绝不写台账、绝不写
  贸易工作区任何文件、绝不向贸易生产线发任何指令。投递只写机主
  默认聊天会话（``routines.notify_chat`` 既有链路）与本 Bot 自己的
  存档目录。
* **不编数字**：台账读不到、版式对不上时如实报「读不到」，进度与
  异常只来自真实读数；无异常时如实报平安，绝不凑数。
* **不新造调度器**：每日作业走既有 ``LocalScheduler``
  （``jarvis.content_patrol.daily``），处理器跑完按日自续排。

## 台账数据源接口与真台账接驳口径（配置项，如实标注）

数据源统一为 :class:`LedgerSource` 协议：``load()`` 返回
:class:`LedgerSnapshot`（条目行 + 台账自报总数）。已落地适配器：

* :class:`FileLedgerSource` —— 按扩展名分发：``.json`` / ``.csv``
  走结构化字段；``.xlsx`` 走 :class:`ExcelLedgerSource`。
* :class:`ExcelLedgerSource` —— 贸易侧台账为 Excel：用 zipfile + ``src.common.xml_parse``（lxml 唯一 XML 权威）只读解析
  （与 ``src.ai.knowledge.text`` 的
  XLSX 口径一致，本仓不引入 openpyxl 依赖）。在每个工作表前 10 行
  内找表头行（至少命中 2 个已知列名），按列名关键词映射字段；
  找不到可映射表头的工作表跳过并在快照 ``notes`` 里留痕。

真台账（``~/workspace/goals/`` 下的发布台账类 Excel）版式各异
（标题行在前、列名随表而变），**接驳为配置项**：把台账路径写进
环境变量 ``JARVIS_CONTENT_PATROL_LEDGER``（或构造时传 ``path``）
即可巡检；某张表列名不在关键词表内时，本 Bot 会如实报「版式未
映射」而不是猜数字——扩关键词表即可接驳，不改引擎。

## 异常判据（成文，引擎与本节逐条对应）

1. **停摆 stalled**：条目未完成（已完成数 < 计划数，或状态不是
   完成类），且最后活动时间距巡检时刻超过 ``stall_days`` 天
   （默认 2 天，``JARVIS_CONTENT_PATROL_STALL_DAYS`` 可调）。
   证据 = 最后活动日期 + 已停摆天数 + 该条目完成/计划数。
   没有最后活动时间的条目不判停摆（无证据不判）。
2. **计数不符 count_mismatch**，三条子判据任一命中即报：
   a. 条目级：已完成数 > 计划数（超额本身即对不上）；
   b. 汇总级：台账自报总数（``declared_*``）与条目逐行加总不一致；
   c. 编号级：同一条目编号出现 2 次以上（重复登记）。
   证据 = 两个对不上的数字原文并列。
3. **逾期未动 overdue**：条目带截止日期、截止已过、且未完成。
   证据 = 截止日期 + 逾期天数 + 完成/计划数。

「完成类」状态口径：状态文本含「完成 / 已发布 / done / published /
complete」之一，或已完成数 >= 计划数（计划数 > 0 时）即视为完成。

留痕：每次巡检写一条运行记录（数据源状态 / 进度总数 / 异常计数 /
耗时 / 成功失败）到存档目录 ``runs.jsonl``；报告正文按日存
``YYYY-MM-DD.md`` 可回看；巡检失败不静默——记失败记录，并往聊天
留一句人话说明。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file, read_bounded_text

import csv
import io
import json
import logging
import os
import re
import time
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Protocol
from zoneinfo import ZoneInfo

from src.common.engines import data_dir
from src.common.env_parse import env_hour
from src.tasks.job_blocking import run_job_blocking
from src.tasks.reminder_time import daily_job_key, register_daily_job, seed_daily_job
from src.common.content_value import (
    CONTENT_MAX_COLUMN,
    content_count_or_none,
    content_date_or_none,
    content_notes,
    content_path_or_none,
    content_reason_text,
    content_rows,
    content_text_or_empty,
    content_threshold,
)
from src.common import spreadsheet_value
from src.common.xml_parse import XmlParseError, parse_xml
from src.tasks.briefing import BRIEFING_TIMEZONE
from src.tasks.dated_archive import DatedArchive

logger = logging.getLogger("jarvis.tasks.content_patrol")

#: 本地排程器作业名（local_handlers 注册；与晨间简报同一命名先例）。
CONTENT_PATROL_JOB = "jarvis.content_patrol.daily"
CONTENT_PATROL_KEY_PREFIX = "jarvis.content_patrol.daily"

#: 台账路径覆盖变量（配置项：真台账接驳只改这一处）。
LEDGER_PATH_ENV = "JARVIS_CONTENT_PATROL_LEDGER"
#: 存档目录覆盖变量；默认 data/content_patrols。
ARCHIVE_DIR_ENV = "JARVIS_CONTENT_PATROL_DIR"
#: 每日巡检时刻（本地时区整点）覆盖变量；默认上午 9 点（晨间简报之后）。
PATROL_HOUR_ENV = "JARVIS_CONTENT_PATROL_HOUR"
DEFAULT_PATROL_HOUR = 9
#: 停摆判据阈值（天）覆盖变量；默认 2 天。
STALL_DAYS_ENV = "JARVIS_CONTENT_PATROL_STALL_DAYS"
DEFAULT_STALL_DAYS = 2

STATUS_OK = "ok"
STATUS_DEGRADED = "degraded"
STATUS_ERROR = "error"

ANOMALY_STALLED = "stalled"
ANOMALY_COUNT_MISMATCH = "count_mismatch"
ANOMALY_OVERDUE = "overdue"

#: 异常判据成文（与模块 docstring 同口径，报告与测试共同引用）。
ANOMALY_CRITERIA: Dict[str, str] = {
    ANOMALY_STALLED: (
        "未完成的条目，最后活动时间距巡检时刻超过停摆阈值（默认 2 天）"
        "即判停摆；无最后活动时间的条目不判（无证据不判）。"
    ),
    ANOMALY_COUNT_MISMATCH: (
        "三条子判据任一命中：条目已完成数大于计划数；台账自报总数与"
        "逐行加总不一致；同一条目编号重复出现。"
    ),
    ANOMALY_OVERDUE: (
        "条目带截止日期、截止已过且未完成即判逾期未动。"
    ),
}

_DONE_MARKERS = ("完成", "已发布", "done", "published", "complete", "已完成")


def _clean_entry(entry: Any) -> "LedgerEntry":
    """Tampered entry shapes judged (content_value sole authority)."""
    if not isinstance(entry, LedgerEntry):
        return LedgerEntry()
    return LedgerEntry(
        item=content_text_or_empty(entry.item, 128),
        group=content_text_or_empty(entry.group, 128),
        title=content_text_or_empty(entry.title, 500),
        planned=content_count_or_none(entry.planned),
        done=content_count_or_none(entry.done),
        status=content_text_or_empty(entry.status, 128),
        last_activity=content_date_or_none(entry.last_activity),
        due=content_date_or_none(entry.due),
    )


def _clean_snapshot(snapshot: Any) -> "LedgerSnapshot":
    if not isinstance(snapshot, LedgerSnapshot):
        return LedgerSnapshot()
    entries = snapshot.entries
    if not isinstance(entries, (list, tuple)):
        entries = []
    return LedgerSnapshot(
        source=content_text_or_empty(snapshot.source, 2000),
        entries=[_clean_entry(e) for e in entries[:100000]],
        declared_planned=content_count_or_none(snapshot.declared_planned),
        declared_done=content_count_or_none(snapshot.declared_done),
        notes=content_notes(snapshot.notes),
    )


# ==================== 台账快照模型 ====================


@dataclass
class LedgerEntry:
    """台账的一行：巡检只认这些字段，其余列一概不猜。"""

    item: str = ""
    group: str = ""
    title: str = ""
    planned: Optional[int] = None
    done: Optional[int] = None
    status: str = ""
    last_activity: Optional[date] = None
    due: Optional[date] = None

    @property
    def is_complete(self) -> bool:
        """完成判定唯一权威 TS 核心（content-patrol-
        judgement.ts，IPC content.patrol）；状态标记
        命中布尔本地提取，核心不可用 fail-closed
        上抛，绝不本地猜完成结论。"""
        outcome, _items, _groups = _judge_patrol(
            LedgerSnapshot(entries=[self]), today=None,
            threshold=DEFAULT_STALL_DAYS)
        return bool(outcome["complete"][0])

    def as_dict(self, _complete: bool | None = None) -> dict[str, Any]:
        clean = _clean_entry(self)
        return {
            "item": clean.item,
            "group": clean.group,
            "title": clean.title,
            "planned": clean.planned,
            "done": clean.done,
            "status": clean.status,
            "last_activity": clean.last_activity.isoformat() if clean.last_activity else None,
            "due": clean.due.isoformat() if clean.due else None,
            "complete": self.is_complete if _complete is None else _complete,
        }


@dataclass
class LedgerSnapshot:
    """一次只读加载的台账快照：条目 + 自报总数 + 来源留痕。"""

    source: str = ""
    entries: List[LedgerEntry] = field(default_factory=list)
    declared_planned: Optional[int] = None
    declared_done: Optional[int] = None
    notes: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        clean = _clean_snapshot(self)
        outcome, _items, _groups = _judge_patrol(
            clean, today=None, threshold=DEFAULT_STALL_DAYS)
        return {
            "source": clean.source,
            "entries": [
                entry.as_dict(_complete=bool(flag))
                for entry, flag in zip(clean.entries, outcome["complete"], strict=True)
            ],
            "declared_planned": clean.declared_planned,
            "declared_done": clean.declared_done,
            "notes": list(clean.notes),
        }


def _judge_patrol(
    snapshot: LedgerSnapshot,
    *,
    today: date | None,
    threshold: int,
) -> Any:
    """巡检判定唯一权威 TS 核心（content-patrol-
    judgement.ts，IPC content.patrol，global_legacy
    信封）；typed facts（planned/done/declared/
    threshold 数字、状态完成标记命中布尔、条目/
    分组不透明索引与排序 rank、截止/最后活动相对
    今日天数偏移）进 IPC，条目编号/标题/分组/状态
    原文不进、本地按索引回填；核心不可用
    fail-closed 上抛，绝不本地猜巡检结论。"""
    from src.dual_engine import content_patrol as contract

    snapshot = _clean_snapshot(snapshot)
    threshold = content_threshold(threshold, DEFAULT_STALL_DAYS)
    if today is not None and not isinstance(today, date):
        today = None
    items = list(dict.fromkeys(
        entry.item for entry in snapshot.entries if entry.item))
    item_key = {name: index for index, name in enumerate(items)}
    item_rank = {name: rank for rank, name in enumerate(sorted(items))}
    groups = list(dict.fromkeys(
        entry.group or "（未分组）" for entry in snapshot.entries))
    group_key = {name: index for index, name in enumerate(groups)}
    group_rank = {name: rank for rank, name in enumerate(sorted(groups))}
    facts = []
    for entry in snapshot.entries:
        status = (entry.status or "").strip().lower()
        group = entry.group or "（未分组）"
        facts.append({
            "item_key": item_key.get(entry.item, -1),
            "item_rank": item_rank.get(entry.item, -1),
            "group_key": group_key[group],
            "group_rank": group_rank[group],
            "planned": entry.planned,
            "done": entry.done,
            "status_done": any(
                marker in status for marker in _DONE_MARKERS),
            "due_offset": (
                (today - entry.due).days
                if today is not None and entry.due is not None else None),
            "activity_offset": (
                (today - entry.last_activity).days
                if today is not None and entry.last_activity is not None
                else None),
        })
    outcome = contract.judge("judge_patrol", contract.GLOBAL_SPACE, {
        "threshold": threshold,
        "declared_planned": snapshot.declared_planned,
        "declared_done": snapshot.declared_done,
        "entries": facts,
    })
    return outcome, items, groups


class LedgerSource(Protocol):
    """台账数据源接口：任何实现只需 ``load()`` 出一份快照（只读）。"""

    def load(self) -> LedgerSnapshot:  # pragma: no cover - 协议声明
        ...


class LedgerLoadError(RuntimeError):
    """台账读不到 / 版式无法解析：巡检如实报错，不猜数字。"""


# ==================== 字段解析小工具 ====================


def _parse_int(value: Any) -> Optional[int]:
    return content_count_or_none(value)


def _parse_date(value: Any) -> Optional[date]:
    return content_date_or_none(value)


def _entry_from_mapping(row: Dict[str, Any]) -> LedgerEntry:
    if not isinstance(row, dict):
        return LedgerEntry()

    def pick(*keys: str) -> Any:
        for key in keys:
            if key in row and row[key] not in (None, ""):
                return row[key]
        return None

    return LedgerEntry(
        item=content_text_or_empty(pick("item", "id", "编号", "序号"), 128),
        group=content_text_or_empty(pick("group", "组", "分组", "线", "类别"), 128),
        title=content_text_or_empty(pick("title", "name", "标题", "名称", "产品"), 500),
        planned=_parse_int(pick("planned", "plan", "计划", "目标", "计划数")),
        done=_parse_int(pick("done", "completed", "完成", "已完成", "完成数")),
        status=content_text_or_empty(pick("status", "状态"), 128),
        last_activity=_parse_date(
            pick("last_activity", "updated", "最后活动", "更新日期", "更新时间", "日期")
        ),
        due=_parse_date(pick("due", "deadline", "截止", "截止日期", "到期日")),
    )


def snapshot_from_rows(
    rows: List[Dict[str, Any]],
    *,
    source: str,
    declared_planned: Optional[int] = None,
    declared_done: Optional[int] = None,
    notes: Optional[List[str]] = None,
) -> LedgerSnapshot:
    """把结构化行（dict 列表）收成快照；空行（无编号无标题无计数）跳过。"""
    entries: List[LedgerEntry] = []
    for row in content_rows(rows) or []:
        entry = _entry_from_mapping(dict(row))
        if not entry.item and not entry.title and entry.planned is None and entry.done is None:
            continue
        entries.append(entry)
    return LedgerSnapshot(
        source=content_text_or_empty(source, 2000),
        entries=entries,
        declared_planned=content_count_or_none(declared_planned),
        declared_done=content_count_or_none(declared_done),
        notes=content_notes(notes),
    )


class DictLedgerSource:
    """内存行数据源（夹具 / 测试 / 程序化接驳用）。"""

    def __init__(
        self,
        rows: List[Dict[str, Any]],
        *,
        declared_planned: Optional[int] = None,
        declared_done: Optional[int] = None,
        source: str = "dict-fixture",
    ) -> None:
        self._rows = rows
        self._declared_planned = declared_planned
        self._declared_done = declared_done
        self._source = source

    def load(self) -> LedgerSnapshot:
        return snapshot_from_rows(
            self._rows,
            source=self._source,
            declared_planned=self._declared_planned,
            declared_done=self._declared_done,
        )


# ==================== 文件适配器（只读） ====================


def _read_json_snapshot(path: Path) -> LedgerSnapshot:
    try:
        payload = load_json_file(path)
    except (OSError, json.JSONDecodeError) as exc:
        raise LedgerLoadError(f"台账 JSON 读不到：{exc}") from exc
    if isinstance(payload, dict):
        rows = payload.get("entries")
        if rows is None:
            rows = payload.get("rows")
        if rows is None:
            rows = []
        if content_rows(rows) is None:
            raise LedgerLoadError("台账 JSON 条目不是数组，版式无法解析")
        return snapshot_from_rows(
            list(rows),
            source=str(path),
            declared_planned=_parse_int(payload.get("declared_planned")),
            declared_done=_parse_int(payload.get("declared_done")),
        )
    if isinstance(payload, list):
        return snapshot_from_rows(list(payload), source=str(path))
    raise LedgerLoadError("台账 JSON 顶层既不是对象也不是数组，版式无法解析")


def _read_csv_snapshot(path: Path) -> LedgerSnapshot:
    try:
        text = read_bounded_text(path, encoding="utf-8-sig")
    except OSError as exc:
        raise LedgerLoadError(f"台账 CSV 读不到：{exc}") from exc
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise LedgerLoadError("台账 CSV 没有表头行，版式无法解析")
    return snapshot_from_rows([dict(row) for row in reader], source=str(path))


# ---- Excel（.xlsx）只读解析：zipfile + xml_parse 单出口 ----

_COLUMN_KEYWORDS: Dict[str, tuple] = {
    "item": ("编号", "序号", "item", "id"),
    "group": ("分组", "组别", "所属线", "线别", "组", "线", "group"),
    "title": ("标题", "名称", "产品", "内容", "title", "name"),
    "planned": ("计划数", "计划量", "计划", "目标", "planned", "target"),
    "done": ("完成数", "已完成", "完成量", "完成", "done", "completed"),
    "status": ("状态", "status"),
    "last_activity": ("最后活动", "更新日期", "更新时间", "活动日期", "日期", "date", "updated"),
    "due": ("截止日期", "截止", "到期日", "due", "deadline"),
}


def _xml_local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _xlsx_shared_strings(archive: zipfile.ZipFile) -> List[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = parse_xml(archive.read("xl/sharedStrings.xml"))
    values: List[str] = []
    cap = spreadsheet_value.MAX_SHEET_CELL_TEXT
    for item in root:
        if _xml_local(item.tag) != "si":
            continue
        if len(values) >= spreadsheet_value.MAX_LEDGER_SHARED_STRINGS:
            raise LedgerLoadError("台账 Excel 共享字符串过多，版式无法解析")
        parts = [
            node.text or "" for node in item.iter() if _xml_local(node.tag) == "t"
        ]
        values.append("".join(parts)[:cap])
    return values


def _xlsx_sheets(archive: zipfile.ZipFile) -> List[tuple]:
    """可见工作表 [(包内路径, 显示名)]，workbook 顺序为准。

    workbook.xml 在场时按其 sheets+rels 映射，hidden/
    veryHidden 表不计台账行、孤儿 worksheet 不计；无
    workbook 的最小夹具回退 sorted sheet*.xml。表数超限
    fail-closed，绝不静默跳表冒充巡检完整。"""
    names = set(archive.namelist())
    sheets: List[tuple] = []
    if "xl/workbook.xml" in names:
        if "xl/_rels/workbook.xml.rels" not in names:
            raise LedgerLoadError("台账 Excel 工作簿关系缺失，版式无法解析")
        rels_root = parse_xml(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {}
        for rel in rels_root.iter():
            if _xml_local(rel.tag) == "Relationship":
                targets[rel.attrib.get("Id", "")] = rel.attrib.get("Target", "")
        book = parse_xml(archive.read("xl/workbook.xml"))
        seen_paths = set()
        for node in book.iter():
            if _xml_local(node.tag) != "sheet":
                continue
            if node.attrib.get("state", "visible") in ("hidden", "veryHidden"):
                continue
            rid = next(
                (v for k, v in node.attrib.items()
                 if _xml_local(k) == "id"), "")
            target = spreadsheet_value.judged_workbook_sheet_target(
                targets.get(rid, ""))
            if target is None or target not in names \
                    or target in seen_paths:
                raise LedgerLoadError(
                    "台账 Excel 工作表映射不合法，版式无法解析")
            seen_paths.add(target)
            display = spreadsheet_value.judged_cell_value(
                node.attrib.get("name", ""))[0] or Path(target).stem
            sheets.append((target, str(display)[:100]))
    else:
        sheets = [
            (name, Path(name).stem)
            for name in sorted(names)
            if name.startswith("xl/worksheets/sheet")
            and name.endswith(".xml")
        ]
    if not sheets:
        raise LedgerLoadError("台账 Excel 里没有工作表，版式无法解析")
    if len(sheets) > spreadsheet_value.MAX_LEDGER_SHEETS:
        raise LedgerLoadError("台账 Excel 工作表过多，版式无法解析")
    return sheets


def _xlsx_cell_value(cell: Any, shared: List[str]) -> Any:
    cell_type = cell.attrib.get("t", "")
    value_node = None
    inline_parts: List[str] = []
    for child in cell:
        name = _xml_local(child.tag)
        if name == "v":
            value_node = child
        elif name == "is":
            inline_parts = [
                node.text or "" for node in child.iter() if _xml_local(node.tag) == "t"
            ]
    if cell_type == "inlineStr":
        return "".join(inline_parts)[:spreadsheet_value.MAX_SHEET_CELL_TEXT]
    if value_node is None or value_node.text is None:
        return None
    raw = value_node.text
    if cell_type in ("b", "e"):
        # 布尔/错误格绝不冒充计数（1 读计划数、#DIV/0! 刮成 0）。
        return None
    if cell_type == "s":
        if len(raw) > 10:
            return None
        try:
            index = int(raw)
        except ValueError:
            return None
        return shared[index] if 0 <= index < len(shared) else None
    if cell_type == "str":
        return raw[:spreadsheet_value.MAX_SHEET_CELL_TEXT]
    return spreadsheet_value.judged_ledger_number(raw)


def _xlsx_rows(archive: zipfile.ZipFile, sheet_path: str, shared: List[str]) -> List[List[Any]]:
    root = parse_xml(archive.read(sheet_path))
    rows: List[List[Any]] = []
    for node in root.iter():
        if _xml_local(node.tag) != "row":
            continue
        if len(rows) >= spreadsheet_value.MAX_LEDGER_ROWS:
            raise LedgerLoadError("台账 Excel 行数过多，版式无法解析")
        cells: Dict[int, Any] = {}
        max_col = -1
        position = 0
        for cell in node:
            if _xml_local(cell.tag) != "c":
                continue
            ref = cell.attrib.get("r", "")
            letters = re.match(r"([A-Za-z]+)", ref or "")
            if letters:
                value = 0
                for char in letters.group(1).upper():
                    value = value * 26 + (ord(char) - 64)
                col = max(0, value - 1)
            else:
                # 无单元格引用时按出现顺序定位（健壮性兜底）。
                col = position
            position += 1
            if col >= CONTENT_MAX_COLUMN:
                continue
            cells[col] = _xlsx_cell_value(cell, shared)
            max_col = max(max_col, col)
        if max_col < 0:
            rows.append([])
        else:
            rows.append([cells.get(i) for i in range(max_col + 1)])
    return rows


def _match_header(row: List[Any]) -> Optional[Dict[str, int]]:
    """把一行单元格按列名关键词映射成 {字段: 列号}；命中 <2 个字段返回 None。"""
    mapping: Dict[str, int] = {}
    for col, cell in enumerate(row):
        if cell is None:
            continue
        text = str(cell).strip().lower()
        if not text:
            continue
        for field_name, keywords in _COLUMN_KEYWORDS.items():
            if field_name in mapping:
                continue
            if any(keyword.lower() in text for keyword in keywords):
                mapping[field_name] = col
    return mapping if len(mapping) >= 2 else None


def _read_xlsx_snapshot(path: Path) -> LedgerSnapshot:
    try:
        spreadsheet_value.check_xlsx_zip_declared_size(str(path))
        archive = zipfile.ZipFile(path)
        spreadsheet_value.check_xlsx_no_duplicate_entries(
            archive.namelist())
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        raise LedgerLoadError(f"台账 Excel 读不到：{exc}") from exc
    entries: List[LedgerEntry] = []
    notes: List[str] = []
    total_rows = 0
    with archive:
        try:
            shared = _xlsx_shared_strings(archive)
            sheets = _xlsx_sheets(archive)
        except XmlParseError as exc:
            raise LedgerLoadError(f"台账 Excel 读不到：{exc}") from exc
        for sheet_path, sheet_name in sheets:
            try:
                rows = _xlsx_rows(archive, sheet_path, shared)
            except XmlParseError as exc:
                raise LedgerLoadError(f"台账 Excel 读不到：{exc}") from exc
            total_rows += len(rows)
            if total_rows > spreadsheet_value.MAX_LEDGER_ROWS:
                raise LedgerLoadError("台账 Excel 行数过多，版式无法解析")
            header_at: Optional[int] = None
            mapping: Optional[Dict[str, int]] = None
            for idx, row in enumerate(rows[:10]):
                mapping = _match_header(row)
                if mapping is not None:
                    header_at = idx
                    break
            if mapping is None or header_at is None:
                notes.append(
                    f"工作表 {sheet_name}：前 10 行未找到可映射表头，已跳过（版式未映射）"
                )
                continue
            for row in rows[header_at + 1:]:
                record: Dict[str, Any] = {}
                for field_name, col in mapping.items():
                    if col < len(row):
                        record[field_name] = row[col]
                entry = _entry_from_mapping(record)
                if not entry.item and not entry.title and entry.planned is None and entry.done is None:
                    continue
                entries.append(entry)
    if not entries and notes:
        raise LedgerLoadError("台账 Excel 没有一张工作表能映射出台账行：" + "；".join(notes))
    return LedgerSnapshot(source=str(path), entries=entries, notes=notes)


class FileLedgerSource:
    """文件台账适配器（只读）：按扩展名分发 .json / .csv / .xlsx。"""

    def __init__(self, path: Any) -> None:
        self.path = content_path_or_none(path)

    def load(self) -> LedgerSnapshot:
        if self.path is None:
            raise LedgerLoadError("台账文件位置无效，版式无法解析")
        if not self.path.exists():
            raise LedgerLoadError(f"台账文件不存在：{self.path}")
        suffix = self.path.suffix.lower()
        if suffix == ".json":
            return _read_json_snapshot(self.path)
        if suffix == ".csv":
            return _read_csv_snapshot(self.path)
        if suffix == ".xlsx":
            return _read_xlsx_snapshot(self.path)
        raise LedgerLoadError(
            f"台账文件格式不支持：{self.path.suffix}（只支持 .json / .csv / .xlsx）"
        )


#: Excel 适配器别名（任务书口径：台账为 Excel 时走此只读解析路径）。
ExcelLedgerSource = FileLedgerSource


def default_ledger_path() -> Optional[Path]:
    """台账路径配置项：``JARVIS_CONTENT_PATROL_LEDGER``；未配置返回 None。"""
    raw = (os.environ.get(LEDGER_PATH_ENV) or "").strip()
    return Path(raw).expanduser() if raw else None


def default_ledger_source() -> Optional[LedgerSource]:
    path = default_ledger_path()
    return FileLedgerSource(path) if path is not None else None


# ==================== 巡检引擎 ====================


@dataclass
class Anomaly:
    """一条异常：类别 + 对象 + 人话说明 + 证据数字（原文并列，不加工）。"""

    kind: str
    subject: str
    message: str
    evidence: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "subject": self.subject,
            "message": self.message,
            "evidence": dict(self.evidence),
        }


@dataclass
class PatrolReport:
    """一次巡检的结构化结果：进度 + 异常清单 + 报告正文。"""

    date: str
    generated_at: str
    source: str
    source_status: str
    total_entries: int
    total_planned: int
    total_done: int
    progress_pct: Optional[float]
    group_progress: List[Dict[str, Any]]
    anomalies: List[Anomaly]
    text: str
    elapsed_ms: int
    notes: List[str] = field(default_factory=list)

    def sources_status(self) -> Dict[str, Dict[str, Any]]:
        return {
            "ledger": {
                "source": self.source,
                "status": self.source_status,
                "entries": self.total_entries,
                "anomalies": len(self.anomalies),
            }
        }

    def as_dict(self) -> Dict[str, Any]:
        return {
            "date": self.date,
            "generated_at": self.generated_at,
            "source": self.source,
            "source_status": self.source_status,
            "total_entries": self.total_entries,
            "total_planned": self.total_planned,
            "total_done": self.total_done,
            "progress_pct": self.progress_pct,
            "group_progress": list(self.group_progress),
            "anomalies": [a.as_dict() for a in self.anomalies],
            "notes": list(self.notes),
            "elapsed_ms": self.elapsed_ms,
        }


def stall_days() -> int:
    raw = (os.environ.get(STALL_DAYS_ENV) or "").strip()
    if raw:
        try:
            return content_threshold(int(raw), DEFAULT_STALL_DAYS)
        except ValueError:
            return DEFAULT_STALL_DAYS
    return DEFAULT_STALL_DAYS


def _judged_tz(tz_name: Any) -> ZoneInfo:
    name = content_text_or_empty(tz_name, 128)
    try:
        return ZoneInfo(name) if name else ZoneInfo(BRIEFING_TIMEZONE)
    except Exception:
        return ZoneInfo(BRIEFING_TIMEZONE)


def _subject(entry: LedgerEntry) -> str:
    label = entry.item or entry.title or "（无编号条目）"
    if entry.group:
        return f"{entry.group} · {label}"
    return label


def _anomalies_from_outcome(
    snapshot: LedgerSnapshot,
    outcome: dict[str, Any],
    items: list[str],
    threshold: int,
) -> list[Anomaly]:
    """TS 异常判定回填本地 subject/message/evidence
    原文（文案组装是数据面，判定种类与顺序归 TS）。"""
    anomalies: List[Anomaly] = []
    for raw in outcome["anomalies"]:
        kind = raw["kind"]
        if kind == "duplicate":
            item = items[raw["item_key"]]
            count = raw["occurrences"]
            anomalies.append(Anomaly(
                kind=ANOMALY_COUNT_MISMATCH,
                subject=item,
                message=f"条目编号 {item} 在台账里出现了 {count} 次，编号应当唯一——请核对是不是重复登记。",
                evidence={"item": item, "occurrences": count},
            ))
        elif kind == "over":
            entry = snapshot.entries[raw["entry_index"]]
            subject = _subject(entry)
            anomalies.append(Anomaly(
                kind=ANOMALY_COUNT_MISMATCH,
                subject=subject,
                message=(
                    f"{subject}：已完成 {entry.done} 比计划 {entry.planned} 还多，"
                    "计数对不上——请核对计划数或完成数。"
                ),
                evidence={"planned": entry.planned, "done": entry.done},
            ))
        elif kind == "overdue":
            entry = snapshot.entries[raw["entry_index"]]
            subject = _subject(entry)
            overdue_days = raw["overdue_days"]
            anomalies.append(Anomaly(
                kind=ANOMALY_OVERDUE,
                subject=subject,
                message=(
                    f"{subject}：截止日期 {entry.due.isoformat()} 已过 "
                    f"{overdue_days} 天，还没完成"
                    f"（已完成 {entry.done if entry.done is not None else '—'}"
                    f" / 计划 {entry.planned if entry.planned is not None else '—'}）。"
                ),
                evidence={
                    "due": entry.due.isoformat(),
                    "overdue_days": overdue_days,
                    "planned": entry.planned,
                    "done": entry.done,
                },
            ))
        elif kind == "stalled":
            entry = snapshot.entries[raw["entry_index"]]
            subject = _subject(entry)
            idle_days = raw["idle_days"]
            anomalies.append(Anomaly(
                kind=ANOMALY_STALLED,
                subject=subject,
                message=(
                    f"{subject}：最后活动是 {entry.last_activity.isoformat()}，"
                    f"已经 {idle_days} 天没动（停摆阈值 {threshold} 天），"
                    f"且未完成（已完成 {entry.done if entry.done is not None else '—'}"
                    f" / 计划 {entry.planned if entry.planned is not None else '—'}）。"
                ),
                evidence={
                    "last_activity": entry.last_activity.isoformat(),
                    "idle_days": idle_days,
                    "stall_threshold_days": threshold,
                    "planned": entry.planned,
                    "done": entry.done,
                },
            ))
        elif kind == "declared_planned":
            declared = raw["declared"]
            summed = raw["summed"]
            anomalies.append(Anomaly(
                kind=ANOMALY_COUNT_MISMATCH,
                subject="台账汇总",
                message=(
                    f"台账自报计划总数 {declared}，逐行加总是 "
                    f"{summed}，对不上（差 {declared - summed}）。"
                ),
                evidence={"declared_planned": declared, "summed_planned": summed},
            ))
        elif kind == "declared_done":
            declared = raw["declared"]
            summed = raw["summed"]
            anomalies.append(Anomaly(
                kind=ANOMALY_COUNT_MISMATCH,
                subject="台账汇总",
                message=(
                    f"台账自报完成总数 {declared}，逐行加总是 "
                    f"{summed}，对不上（差 {declared - summed}）。"
                ),
                evidence={"declared_done": declared, "summed_done": summed},
            ))
    return anomalies


def inspect_snapshot(
    snapshot: LedgerSnapshot,
    *,
    today: date,
    stall_threshold_days: Optional[int] = None,
) -> List[Anomaly]:
    """按成文判据查异常（见模块 docstring「异常判据」一节）。

    判定唯一权威 TS 核心（content-patrol-judgement.ts，
    IPC content.patrol）；核心不可用 fail-closed 上抛，
    绝不本地猜异常结论。"""
    threshold = content_threshold(stall_threshold_days, DEFAULT_STALL_DAYS)
    snapshot = _clean_snapshot(snapshot)
    outcome, items, _groups = _judge_patrol(
        snapshot, today=today, threshold=threshold)
    return _anomalies_from_outcome(snapshot, outcome, items, threshold)


_KIND_TITLES = {
    ANOMALY_STALLED: "停摆",
    ANOMALY_COUNT_MISMATCH: "计数对不上",
    ANOMALY_OVERDUE: "逾期未动",
}

_WEEKDAYS = "一二三四五六日"


def build_patrol_report(
    snapshot: LedgerSnapshot,
    *,
    now: Optional[datetime] = None,
    tz_name: str = BRIEFING_TIMEZONE,
    stall_threshold_days: Optional[int] = None,
    source_status: str = STATUS_OK,
) -> PatrolReport:
    """由快照算进度、查异常、拼人话报告。无异常如实报平安，不凑数。"""
    started = time.monotonic()
    tz = _judged_tz(tz_name)
    moment = (now if isinstance(now, datetime)
              else datetime.now(timezone.utc)).astimezone(tz)
    today = moment.date()
    threshold = (stall_days() if stall_threshold_days is None
                 else content_threshold(
                     stall_threshold_days, DEFAULT_STALL_DAYS))
    snapshot = _clean_snapshot(snapshot)
    if source_status not in (STATUS_OK, STATUS_DEGRADED, STATUS_ERROR):
        source_status = STATUS_OK

    # 进度/分组聚合与异常判定唯一权威 TS 核心
    # （content-patrol-judgement.ts，IPC
    # content.patrol）；分组名本地按索引回填，报告
    # 文案组装留 Python，核心不可用 fail-closed。
    outcome, items, group_names = _judge_patrol(
        snapshot, today=today, threshold=threshold)
    anomalies = _anomalies_from_outcome(
        snapshot, outcome, items, threshold)
    total_planned = outcome["total_planned"]
    total_done = outcome["total_done"]
    progress_pct = (
        float(outcome["progress_pct"])
        if outcome["progress_pct"] is not None else None)
    group_progress = [
        {
            "group": group_names[raw["group_key"]],
            "planned": raw["planned"],
            "done": raw["done"],
            "entries": raw["entries"],
        }
        for raw in outcome["group_progress"]
    ]

    stamp = moment.strftime("%H:%M")
    if progress_pct is None:
        progress_line = (
            f"内容生产进度：台账共 {len(snapshot.entries)} 条，"
            f"已完成 {total_done}（台账没给计划总数，百分比算不出来，如实留空）。"
        )
    else:
        progress_line = (
            f"内容生产进度：已完成 {total_done} / 计划 {total_planned}"
            f"（{progress_pct}%），台账共 {len(snapshot.entries)} 条。"
        )
    lines = [
        f"内容巡检 · {today.month}月{today.day}日 "
        f"周{_WEEKDAYS[today.weekday()]}（{stamp} 巡检）",
        f"数据源：{snapshot.source or '（未注明）'}（只读）",
        "",
        progress_line,
    ]
    if group_progress:
        lines.append("")
        lines.append("【分组进度】")
        for group in group_progress:
            lines.append(
                f"· {group['group']}：{group['done']} / {group['planned']}"
                f"（{group['entries']} 条）"
            )
    lines.append("")
    if anomalies:
        lines.append(f"【异常 {len(anomalies)} 条】")
        for anomaly in anomalies:
            title = _KIND_TITLES.get(anomaly.kind, anomaly.kind)
            lines.append(f"· [{title}] {anomaly.message}")
    else:
        lines.append("【异常】无——进度在走、计数对得上、没有逾期未动的条目，今天平安。")
    for note in snapshot.notes:
        lines.append(f"· 备注：{note}")
    lines.append("")
    lines.append("本 Bot 只读巡检、只报告，不改台账、不向生产线发指令。")
    return PatrolReport(
        date=today.isoformat(),
        generated_at=moment.isoformat(),
        source=snapshot.source,
        source_status=source_status,
        total_entries=len(snapshot.entries),
        total_planned=total_planned,
        total_done=total_done,
        progress_pct=progress_pct,
        group_progress=group_progress,
        anomalies=anomalies,
        text="\n".join(lines),
        elapsed_ms=int((time.monotonic() - started) * 1000),
        notes=list(snapshot.notes),
    )


def build_unreadable_report(
    reason: str,
    *,
    source: str = "",
    now: Optional[datetime] = None,
    tz_name: str = BRIEFING_TIMEZONE,
) -> PatrolReport:
    """台账读不到时的人话报告：只说读不到与原因，绝不编进度数字。"""
    tz = _judged_tz(tz_name)
    moment = (now if isinstance(now, datetime)
              else datetime.now(timezone.utc)).astimezone(tz)
    today = moment.date()
    reason = content_reason_text(reason)
    source = content_text_or_empty(source, 2000)
    text = "\n".join(
        [
            f"内容巡检 · {today.month}月{today.day}日 "
            f"周{_WEEKDAYS[today.weekday()]}（{moment.strftime('%H:%M')} 巡检）",
            "",
            f"今天的台账读不到：{reason}",
            "读不到就不报进度——没有编任何数字。台账接好或修好版式后，"
            "下一次巡检会照常出进度与异常。",
            "",
            "本 Bot 只读巡检、只报告，不改台账、不向生产线发指令。",
        ]
    )
    return PatrolReport(
        date=today.isoformat(),
        generated_at=moment.isoformat(),
        source=source,
        source_status=STATUS_ERROR,
        total_entries=0,
        total_planned=0,
        total_done=0,
        progress_pct=None,
        group_progress=[],
        anomalies=[],
        text=text,
        elapsed_ms=0,
        notes=[reason],
    )


# ==================== 存档与运行记录 ====================


def default_archive_dir() -> Path:
    raw = (os.environ.get(ARCHIVE_DIR_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser()
    return data_dir() / "content_patrols"


class ContentPatrolArchive(DatedArchive):
    """巡检报告按日存档 + 运行记录：``YYYY-MM-DD.md`` 与 ``runs.jsonl``。"""

    def __init__(self, root: Optional[Path] = None) -> None:
        super().__init__(root, default_archive_dir)

    save_report = DatedArchive.save
    load_report = DatedArchive.load


# ==================== 巡检 + 投递 + 留痕 ====================


def run_content_patrol(
    source: Optional[LedgerSource] = None,
    *,
    now: Optional[datetime] = None,
    archive: Optional[ContentPatrolArchive] = None,
    notify: Optional[Callable[[str], bool]] = None,
    stall_threshold_days: Optional[int] = None,
) -> Dict[str, Any]:
    """跑一次完整链路：只读加载台账 → 巡检 → 存档 → 投递聊天 → 记运行记录。

    台账读不到不算巡检崩溃：出「读不到」人话报告并投递，运行记录记
    source_status=error。生成/存档本身抛错时记 failed 记录，并尽力往
    聊天留一句人话说明。返回运行记录 dict（同时已落 ``runs.jsonl``）。
    """
    archive = archive or ContentPatrolArchive()
    if notify is None:
        from src.tasks.routines import notify_chat

        notify = notify_chat
    started_at = datetime.now(timezone.utc).isoformat()
    t0 = time.monotonic()
    record: Dict[str, Any] = {
        "date": None,
        "started_at": started_at,
        "status": "failed",
        "delivered": False,
        "sources": {},
        "anomalies": 0,
        "elapsed_ms": 0,
        "error": "",
        "archive_path": "",
    }
    try:
        ledger = source if source is not None else default_ledger_source()
        if ledger is None:
            report = build_unreadable_report(
                "还没设置内容巡检台账的位置，"
                "所以今天没有可巡检的台账。",
                now=now,
            )
        else:
            try:
                snapshot = ledger.load()
                report = build_patrol_report(
                    snapshot, now=now, stall_threshold_days=stall_threshold_days
                )
            except LedgerLoadError as exc:
                report = build_unreadable_report(str(exc), now=now)
        path = archive.save_report(report.date, report.text)
        record.update(
            {
                "date": report.date,
                "status": "success",
                "sources": report.sources_status(),
                "anomalies": len(report.anomalies),
                "progress": {
                    "planned": report.total_planned,
                    "done": report.total_done,
                    "pct": report.progress_pct,
                },
                "elapsed_ms": report.elapsed_ms,
                "archive_path": str(path),
            }
        )
        record["delivered"] = notify(report.text) is True
        if not record["delivered"]:
            record["error"] = "chat_notify_failed"
    except Exception as exc:  # noqa: BLE001 - 失败要留痕 + 聊天人话说明
        record["error"] = type(exc).__name__
        record["elapsed_ms"] = int((time.monotonic() - t0) * 1000)
        logger.warning("content patrol run failed", exc_info=True)
        try:
            notify(
                "内容巡检今天没跑成，原因我记在巡检的运行记录里了。"
                "台账本身没有被动过（本 Bot 只读）。你需要的话跟我说一声，我再试一次。"
            )
        except Exception:  # noqa: BLE001 - 通知本身失败也不能再抛
            logger.warning("content patrol failure notice failed", exc_info=True)
    try:
        archive.record_run(record)
    except Exception:  # noqa: BLE001 - 留痕失败只记日志，返回值仍如实带状态
        logger.warning("content patrol run record failed", exc_info=True)
    return record


# ==================== LocalScheduler 每日作业 ====================


def patrol_hour() -> int:
    return env_hour(PATROL_HOUR_ENV, DEFAULT_PATROL_HOUR)


def next_content_patrol_run(now: Optional[datetime] = None) -> datetime:
    """下一个本地时间巡检整点（aware datetime；入队时排程器自转 UTC 存库）。"""
    from src.tasks.reminder_time import next_local_hour_run

    return next_local_hour_run(patrol_hour(), now)


def content_patrol_job_key(run_at: datetime) -> str:
    """按目标日期派生幂等键：同一天重复 seed 只留一条。"""
    return daily_job_key(CONTENT_PATROL_KEY_PREFIX, run_at)


def _next_chain(now):
    """next_run + job_key 两次判定批处理（同步，run_job_blocking 用）。"""
    run_at = next_content_patrol_run(now)
    return run_at, content_patrol_job_key(run_at)


async def execute_content_patrol(scheduler: Any, **payload: Any) -> Dict[str, Any]:
    """排程器处理器：跑一次巡检链路，跑完按日自续排下一天。"""
    record = await run_job_blocking(run_content_patrol)
    scheduler.audit_event(
        "local_scheduler.content_patrol",
        "success" if record.get("status") == "success" else "failure",
        {
            "date": record.get("date"),
            "delivered": bool(record.get("delivered")),
            "anomalies": record.get("anomalies", 0),
            "sources": {
                key: value.get("status")
                for key, value in (record.get("sources") or {}).items()
            },
            "scheduler_owner": scheduler.owner,
        },
    )
    next_run_at, job_key = await run_job_blocking(
        _next_chain, scheduler.now())
    # 自调度入队走工作线程（Wave 4 P1(a)），不用同步 enqueue 堵事件循环。
    await scheduler.enqueue_async(
        CONTENT_PATROL_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={},
    )
    return {**record, "next_run_at": next_run_at.isoformat()}


def register_content_patrol_jobs(scheduler: Any) -> List[str]:
    """注册每日作业处理器（唯一判定 register_daily_job，backend-five23）；
    只读+按日存档覆盖、聊天投递不可重复，故不标 reentrant。"""
    return register_daily_job(scheduler, CONTENT_PATROL_JOB, execute_content_patrol)


def seed_content_patrol_jobs(
    scheduler: Any, *, now: Optional[datetime] = None
) -> int:
    """预约下一次每日作业（不是立刻跑）；同一天重复调用幂等。"""
    return seed_daily_job(scheduler, CONTENT_PATROL_JOB, next_content_patrol_run, content_patrol_job_key, now)
