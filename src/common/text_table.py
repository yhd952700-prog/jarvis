"""终端文本表格唯一权威单出口（委托 rich 单元格宽度/截断/填充）。

全球扩展第二十二批分片 B 真替换：此前两处手写同一职责——
``src.artifacts.cli`` 的 ``_display_width``（``east_asian_width`` 逐码点
计宽）+ ``_pad``/``_render_table``，与 已删 pipelines sinks 的
``ConsoleSink._print_table`` 的 ``len``/``ljust``/切片截断。探针实测旧
缺陷：参差行 ``IndexError`` 崩溃；组合字（e+U+0301 计 2）、ZWJ 家族
emoji（计 8）宽度误计致列错位；ESC/控制字符直通终端，文件名/记录值可
注入终端序列；sinks 按 ``len`` 计宽，CJK 列错位且分隔线偏短，50 字
切片把 60 个汉字原样放行（显示宽 120）且可劈开组合序列；后行新增键
静默丢弃；超长表头不截断、与行宽不一致。

现单元格显示宽度、按单元格截断与填充委托 rich（MIT，锁 15.0.0，
此前仅传递依赖、src 零 import）的 ``rich.cells.cell_len`` /
``set_cell_size`` 为唯一权威，本模块只做产品契约外壳：

- 版式保两套既有契约：默认双空格分隔 + 逐列分隔线（artifacts CLI）；
  ``render_record_table`` 为 ``" | "`` 分隔 + 整行分隔线 + 列宽上限
  50 单元格 + 空记录 ``(empty)``（ConsoleSink），记录键取全行并集
  保序、缺失回空串（旧面只取首行键、后行新键静默丢弃，现治愈）。
- fail-closed：空表头、参差行、非法分隔符/列宽/分隔线样式一律
  :class:`TextTableError`，绝不崩溃或猜测补齐。
- 净化：C0/C1 控制字符、DEL、双向控制符与 BOM 一律替换为 U+FFFD，
  制表/换行/回车变空格（单元格恒单行），终端注入不直通；合法 ZWJ
  组合（家族 emoji）与组合字原样保留，宽度归 rich 判定。
- rich 延迟导入保冷启动；缺失直接 ``ImportError``，绝不回落手写
  计宽（回落即第二权威）。

判定唯一权威是 TS 核心 ``text.table``
（sidecar/src/text-table-judgement.ts，双引擎 231 批 A）：
空表头/分隔线样式/列宽上限/分隔符/参差行门、逐字净化动作、
列宽 max+上限算术、分隔线模式、记录键并集选择全归 TS；本模块
只按旧序探针并提取 typed facts（真值/成员/比较布尔、逐字字符
类码、行长、rich cell_len 数、列宽上限十进制文本），单元格/
表头/记录键值/分隔符原文与异常原文不进 IPC、本地回填。rich
计宽/截断/填充与字符串拼装留 Python 探针/执行。核心不可用
抛错 fail-closed，绝不编造判定。
"""

from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

#: ConsoleSink 既有列宽上限（旧面 cap 50 字，现按显示单元格计）。
DEFAULT_MAX_COLUMN_WIDTH = 50

_BIDI_AND_BOM = frozenset(
    "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"
)


class TextTableError(ValueError):
    """文本表格契约非法（fail-closed）。"""


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.text_table_judgement import judge

    return judge("text_table", params)


def _probe_chars(value: Any) -> tuple[list[Any], str]:
    """逐字探针：元素表 + 字符类码（typed facts，原文不进 IPC）。

    类码：W=制表/换行/回车，X=C0/C1 控制/DEL/双向控制/BOM，
    K=其余。探针运算序同旧净化面（先 ``ord`` 后成员判定），
    异常原样透传；类码到净化动作的判定归 TS 核心。
    """
    elements: list[Any] = []
    codes: list[str] = []
    if type(value) is not str:
        return elements, ""
    for ch in value:
        code = ord(ch)
        if ch in "\t\n\r":
            codes.append("W")
        elif code < 0x20 or 0x7F <= code <= 0x9F or ch in _BIDI_AND_BOM:
            codes.append("X")
        else:
            codes.append("K")
        elements.append(ch)
    return elements, "".join(codes)


def _apply_actions(elements: list[Any], actions: str) -> str:
    """按 TS 净化动作本地回填：K 保字、S 变空格、R 变 U+FFFD。"""
    out = []
    for ch, action in zip(elements, actions, strict=False):
        if action == "K":
            out.append(ch)
        elif action == "S":
            out.append(" ")
        else:
            out.append("\ufffd")
    return "".join(out)


def render_text_table(
    headers: Sequence[Any],
    rows: Sequence[Sequence[Any]],
    *,
    separator: str = "  ",
    max_column_width: Optional[int] = None,
    rule: str = "columns",
) -> str:
    """渲染终端文本表格（无尾随换行），宽度/截断/填充归 rich。"""
    # Probes staged in legacy order, stopping where
    # the old gates would have raised; TS decides.
    headers_truthy = type(headers) in (list, tuple) and bool(headers)
    rule_in: bool | None = None
    max_is_none: bool | None = None
    max_is_int: bool | None = None
    max_lt_one: bool | None = None
    separator_kind: str | None = None
    separator_classes: str | None = None
    separator_truthy: bool | None = None
    head_elements: list[list[Any]] = []
    head_classes: list[str] = []
    body_elements: list[list[list[Any]]] = []
    body_classes: list[list[str]] = []
    if headers_truthy:
        rule_in = type(rule) is str and rule in ("columns", "full")
        if rule_in:
            max_is_none = max_column_width is None
            if not max_is_none:
                max_is_int = type(max_column_width) is int
                if max_is_int:
                    max_lt_one = bool(max_column_width < 1)
            if max_is_none or (max_is_int and not max_lt_one):
                separator_kind = (
                    "str" if type(separator) is str else "other")
                _, separator_classes = _probe_chars(separator)
                if separator_kind == "str" \
                        and set(separator_classes) <= {"K"}:
                    # Legacy short-circuit: truthiness is
                    # probed only once sanitize-equality
                    # staging passes.
                    separator_truthy = bool(separator)
                if separator_kind == "str" and separator_truthy \
                        and set(separator_classes) <= {"K"}:
                    for header in headers:
                        elements, codes = _probe_chars(
                            header if type(header) is str else
                            str(header) if type(header) in (int, float, bool, type(None))
                            else type(header).__name__)
                        head_elements.append(elements)
                        head_classes.append(codes)
                    for row in rows if type(rows) in (list, tuple) else ():
                        row_elements: list[list[Any]] = []
                        row_classes: list[str] = []
                        for cell in row if type(row) in (list, tuple) else ():
                            elements, codes = _probe_chars(
                                cell if type(cell) is str else
                                str(cell) if type(cell) in (int, float, bool, type(None))
                                else type(cell).__name__)
                            row_elements.append(elements)
                            row_classes.append(codes)
                        body_elements.append(row_elements)
                        body_classes.append(row_classes)
                        if len(row_classes) != len(head_classes):
                            break
    from src.common.table_value import table_verdict_or_none

    verdict = table_verdict_or_none(_judge({
        "phase": "table",
        "headers_truthy": headers_truthy,
        "rule_in": rule_in,
        "max_is_none": max_is_none,
        "max_is_int": max_is_int,
        "max_lt_one": max_lt_one,
        "separator_kind": separator_kind,
        "separator_classes": separator_classes,
        "separator_truthy": separator_truthy,
        "head_classes": head_classes,
        "body_classes": body_classes}), head_classes, body_classes)
    if verdict is None:
        raise TextTableError("文本表格判定形状非法")
    action = verdict.get("action")
    if action == "refuse_empty":
        raise TextTableError("表头不能为空")
    if action == "refuse_rule":
        raise TextTableError(f"未知分隔线样式：{rule if type(rule) is str else type(rule).__name__}")
    if action == "refuse_max":
        raise TextTableError(f"列宽上限非法：{max_column_width if type(max_column_width) is int else type(max_column_width).__name__}")
    if action == "refuse_separator":
        raise TextTableError(f"分隔符非法：{separator if type(separator) is str else type(separator).__name__}")
    if action == "refuse_ragged":
        ragged = body_classes[verdict["row_index"]]
        raise TextTableError(
            f"参差行：表头 {len(head_classes)} 列，行 {len(ragged)} 列"
        )
    head = [
        _apply_actions(elements, actions)
        for elements, actions in zip(
            head_elements, verdict["head_actions"], strict=False)
    ]
    body = [
        [_apply_actions(elements, actions)
         for elements, actions in zip(row_elements, row_actions, strict=False)]
        for row_elements, row_actions in zip(
            body_elements, verdict["body_actions"], strict=False)
    ]

    from rich.cells import cell_len, set_cell_size

    column_cell_lens = []
    cap_lt_widths: list[bool | None] = []
    for column, header in enumerate(head):
        lens = [cell_len(header)]
        for cells in body:
            lens.append(cell_len(cells[column]))
        column_cell_lens.append(lens)
        # Legacy min(width, cap) comparison probe, staged
        # per column after that column's cell_len probes.
        cap_lt_widths.append(
            None if max_is_none
            else bool(max_column_width < max(lens)))
    from src.common.table_value import widths_verdict_or_none

    widths_verdict = widths_verdict_or_none(_judge({
        "phase": "widths",
        "column_cell_lens": column_cell_lens,
        "cap_lt_widths": cap_lt_widths,
        "max_text": None if max_is_none
        else str(int(max_column_width))}), column_cell_lens)
    if widths_verdict is None:
        raise TextTableError("文本表格列宽判定形状非法")
    # Refill capped widths with the original cap object
    # (legacy min() returned it; rich probes it as-is).
    widths = [
        max_column_width if cap_lt else width
        for width, cap_lt in zip(
            widths_verdict["widths"], cap_lt_widths, strict=False)
    ]

    def render_row(cells: Sequence[str]) -> str:
        return separator.join(
            set_cell_size(cell, widths[column])
            for column, cell in enumerate(cells)
        )

    header_line = render_row(head)
    rule_eq_columns = bool(rule == "columns")
    from src.common.table_value import rule_verdict_or_none

    rule_verdict = rule_verdict_or_none(_judge({
        "phase": "rule_line",
        "rule_eq_columns": rule_eq_columns,
        "header_line_len": None if rule_eq_columns
        else cell_len(header_line)}))
    if rule_verdict is None:
        raise TextTableError("文本表格分隔线判定形状非法")
    if rule_verdict.get("action") == "rule_columns":
        rule_line = separator.join("-" * width for width in widths)
    else:
        rule_line = "-" * rule_verdict["rule_width"]
    return "\n".join([header_line, rule_line, *(render_row(c) for c in body)])


def render_record_table(
    records: Sequence[Mapping[str, Any]],
    *,
    max_column_width: int = DEFAULT_MAX_COLUMN_WIDTH,
) -> str:
    """ConsoleSink 版式：``" | "`` 分隔、整行分隔线、列宽上限 50。"""
    # exact container (generator keeps legacy second-iteration
    # semantics): evil list/dict bool/iter hooks never run
    import types as _types

    if type(records) in (list, tuple):
        records_truthy = len(records) > 0
    elif isinstance(records, _types.GeneratorType):
        records_truthy = True
    else:
        raise TextTableError("记录须为列表")
    _records_snapshot = list(records) if type(records) in (list, tuple) else None
    staged: list[dict[str, Any]] = []
    local_records: list[Any] = []
    local_keys: list[list[Any]] = []
    if records_truthy:
        seen: set[str] = set()
        for record in (_records_snapshot if _records_snapshot is not None else records):
            if type(record) is dict and not all(
                    type(k) in (str, int, float, bool, type(None))
                    for k in record):
                raise TextTableError("记录键类型非法")
            is_mapping = type(record) is dict
            local_records.append(record)
            if not is_mapping:
                staged.append(
                    {"is_mapping": False, "key_seen": None})
                break
            keys: list[Any] = []
            key_seen: list[bool] = []
            for key in record:
                name = str(key)
                already_seen = name in seen
                if not already_seen:
                    seen.add(name)
                keys.append(key)
                key_seen.append(already_seen)
            local_keys.append(keys)
            staged.append(
                {"is_mapping": True, "key_seen": key_seen})
    from src.common.table_value import record_verdict_or_none

    verdict = record_verdict_or_none(_judge({
        "phase": "record_keys",
        "records_truthy": records_truthy,
        "records": staged}), staged, local_keys)
    if verdict is None:
        raise TextTableError("记录表格判定形状非法")
    action = verdict.get("action")
    if action == "record_empty":
        return "(empty)"
    if action == "refuse_non_mapping":
        record = local_records[verdict["record_index"]]
        raise TextTableError(
            f"记录不是映射：{type(record).__name__}")
    if action == "refuse_no_keys":
        raise TextTableError("记录无任何列")
    # 缺失键回空串（旧面 record.get(col, "") 契约）；显式 None 保
    # str(None) 旧呈现，不与缺失混同。
    keys = [
        local_keys[entry["record_index"]][entry["key_index"]]
        for entry in verdict["selected"]
    ]
    # Legacy iterates ``records`` a second time here (a
    # generator therefore yields no rows); preserve that.
    rows = [
        [record[key] if key in record else "" for key in keys]
        for record in (_records_snapshot if _records_snapshot is not None else records)
    ]
    columns = [str(key) for key in keys]
    return render_text_table(
        columns,
        rows,
        separator=" | ",
        max_column_width=max_column_width,
        rule="full",
    )
