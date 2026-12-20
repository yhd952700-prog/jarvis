"""终端文本表格唯一权威单出口（委托 rich 单元格宽度/截断/填充）。

全球扩展第二十二批分片 B 真替换：此前两处手写同一职责——
``src.artifacts.cli`` 的 ``_display_width``（``east_asian_width`` 逐码点
计宽）+ ``_pad``/``_render_table``，与 ``src.pipelines.sinks``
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


def _sanitize(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if ch in "\t\n\r":
            out.append(" ")
        elif code < 0x20 or 0x7F <= code <= 0x9F or ch in _BIDI_AND_BOM:
            out.append("\ufffd")
        else:
            out.append(ch)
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
    if not headers:
        raise TextTableError("表头不能为空")
    if rule not in ("columns", "full"):
        raise TextTableError(f"未知分隔线样式：{rule!r}")
    if max_column_width is not None and (
        not isinstance(max_column_width, int) or max_column_width < 1
    ):
        raise TextTableError(f"列宽上限非法：{max_column_width!r}")
    if _sanitize(separator) != separator or not separator:
        raise TextTableError(f"分隔符非法：{separator!r}")

    head = [_sanitize(str(header)) for header in headers]
    body: list[list[str]] = []
    for row in rows:
        cells = [_sanitize(str(cell)) for cell in row]
        if len(cells) != len(head):
            raise TextTableError(
                f"参差行：表头 {len(head)} 列，行 {len(cells)} 列"
            )
        body.append(cells)

    from rich.cells import cell_len, set_cell_size

    widths = []
    for column, header in enumerate(head):
        width = cell_len(header)
        for cells in body:
            width = max(width, cell_len(cells[column]))
        if max_column_width is not None:
            width = min(width, max_column_width)
        widths.append(width)

    def render_row(cells: Sequence[str]) -> str:
        return separator.join(
            set_cell_size(cell, widths[column])
            for column, cell in enumerate(cells)
        )

    header_line = render_row(head)
    if rule == "columns":
        rule_line = separator.join("-" * width for width in widths)
    else:
        rule_line = "-" * cell_len(header_line)
    return "\n".join([header_line, rule_line, *(render_row(c) for c in body)])


def render_record_table(
    records: Sequence[Mapping[str, Any]],
    *,
    max_column_width: int = DEFAULT_MAX_COLUMN_WIDTH,
) -> str:
    """ConsoleSink 版式：``" | "`` 分隔、整行分隔线、列宽上限 50。"""
    if not records:
        return "(empty)"
    keys: list[Any] = []
    seen: set[str] = set()
    for record in records:
        if not isinstance(record, Mapping):
            raise TextTableError(f"记录不是映射：{type(record).__name__}")
        for key in record:
            name = str(key)
            if name not in seen:
                seen.add(name)
                keys.append(key)
    if not keys:
        raise TextTableError("记录无任何列")
    # 缺失键回空串（旧面 record.get(col, "") 契约）；显式 None 保
    # str(None) 旧呈现，不与缺失混同。
    rows = [
        [record[key] if key in record else "" for key in keys]
        for record in records
    ]
    columns = [str(key) for key in keys]
    return render_text_table(
        columns,
        rows,
        separator=" | ",
        max_column_width=max_column_width,
        rule="full",
    )
