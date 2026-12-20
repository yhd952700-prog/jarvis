"""文档生成唯一权威（2026-12-19 后端建议 D 分片 A）。

此前仓内只有文档**解析**面（``src/ai/knowledge/text.py`` 的
zipfile+xml_parse 等），没有任何文档生成面，更没有手写生成旧面；
本模块是生成侧的单出口，全仓生成 PDF/XLSX/PPTX 只许走这里，
不许再手写文件格式、不许引入第二套生成库。

成熟核心选型（许可已核 wheel METADATA，见 pyproject 注释与
NOTICE.md）：

* PDF — reportlab（BSD-3-Clause）Platypus 排版；中文走 reportlab
  内置 CID 字体 ``STSong-Light``（不随包带字体文件，阅读器渲染）。
* XLSX — openpyxl（MIT）；字符串单元格以 ``=`` 开头即公式，
  由 Excel/LibreOffice 打开时计算，本模块不预计算、不造假值。
* PPTX — python-pptx（MIT）默认模板标题/标题+正文版式。

输入一律先过限额校验（防超大文档把内存撑爆），超限/非法抛
``ValueError`` 人话；引擎包缺失抛 ``EngineUnavailableError``
（503 人话），绝不回退手写格式——回退即第二权威。
"""

from __future__ import annotations

import io
import re
from typing import Any, List, Optional, Sequence

from src.common.engines import EngineUnavailableError

MAX_TITLE_CHARS = 200
MAX_PARAGRAPHS = 200
MAX_PARAGRAPH_CHARS = 5000
MAX_TABLE_ROWS = 500
MAX_TABLE_COLS = 32
MAX_SHEETS = 20
MAX_SHEET_ROWS = 5000
MAX_SHEET_COLS = 64
MAX_CELL_CHARS = 5000
MAX_SLIDES = 100
MAX_BULLETS = 50

_HINT = (
    "文档生成组件没装好：重装 Jarvis 随包依赖即可"
    "（reportlab / openpyxl / python-pptx），装好后重试。"
)

_SHEET_BAD_CHARS = re.compile(r"[\[\]:*?/\\]")


def _require(module: str) -> Any:
    try:
        __import__(module)
    except Exception as exc:  # noqa: BLE001 - 缺引擎如实报 503，不编结果
        raise EngineUnavailableError(
            "文档生成组件没装好，这份文档生成不了。", _HINT
        ) from exc
    import sys

    return sys.modules[module]


def _clean_title(title: Any) -> str:
    text = str(title or "").strip()
    if not text:
        raise ValueError("文档标题不能为空。")
    if len(text) > MAX_TITLE_CHARS:
        raise ValueError(f"文档标题太长（上限 {MAX_TITLE_CHARS} 字）。")
    return text


def _clean_paragraphs(paragraphs: Sequence[Any]) -> List[str]:
    items = [str(p) for p in (paragraphs or [])]
    if len(items) > MAX_PARAGRAPHS:
        raise ValueError(f"段落太多（上限 {MAX_PARAGRAPHS} 段）。")
    for item in items:
        if len(item) > MAX_PARAGRAPH_CHARS:
            raise ValueError(f"单段太长（上限 {MAX_PARAGRAPH_CHARS} 字）。")
    return items


def _clean_table(table: Optional[Sequence[Sequence[Any]]]) -> List[List[str]]:
    rows = [[str(c) for c in row] for row in (table or [])]
    if len(rows) > MAX_TABLE_ROWS:
        raise ValueError(f"表格行数太多（上限 {MAX_TABLE_ROWS} 行）。")
    for row in rows:
        if len(row) > MAX_TABLE_COLS:
            raise ValueError(f"表格列数太多（上限 {MAX_TABLE_COLS} 列）。")
        for cell in row:
            if len(cell) > MAX_CELL_CHARS:
                raise ValueError(f"单元格太长（上限 {MAX_CELL_CHARS} 字）。")
    return rows


def generate_pdf(
    title: str,
    paragraphs: Sequence[str] = (),
    table: Optional[Sequence[Sequence[Any]]] = None,
) -> bytes:
    """标题 + 段落 + 可选表格 -> PDF 字节（reportlab 唯一权威）。"""
    title = _clean_title(title)
    paragraphs = _clean_paragraphs(paragraphs)
    rows = _clean_table(table)
    _require("reportlab")
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from xml.sax.saxutils import escape

    # 内置 CID 中文字体：不带字体文件，中文在阅读器里真渲染，
    # 不用 Helvetica 把中文打成黑框。
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    except Exception:  # noqa: BLE001 - 重复注册抛错，字体已在册即可
        pass
    font = "STSong-Light"
    title_style = ParagraphStyle(
        "jarvis-title", fontName=font, fontSize=20, leading=26, spaceAfter=6 * mm
    )
    body_style = ParagraphStyle(
        "jarvis-body", fontName=font, fontSize=11, leading=16, spaceAfter=3 * mm
    )
    cell_style = ParagraphStyle(
        "jarvis-cell", fontName=font, fontSize=10, leading=13
    )
    story: List[Any] = [Paragraph(escape(title), title_style)]
    for para in paragraphs:
        if para.strip():
            story.append(Paragraph(escape(para), body_style))
    if rows:
        story.append(Spacer(1, 4 * mm))
        data = [[Paragraph(escape(cell), cell_style) for cell in row] for row in rows]
        grid = Table(data, repeatRows=1)
        grid.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(grid)
    buf = io.BytesIO()
    SimpleDocTemplate(
        buf, pagesize=A4, title=title, author="JARVIS",
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
    ).build(story)
    return buf.getvalue()


def _clean_sheet_name(name: Any, index: int) -> str:
    text = str(name or "").strip() or f"Sheet{index + 1}"
    if len(text) > 31 or _SHEET_BAD_CHARS.search(text):
        raise ValueError(
            "工作表名不合法（最多 31 字，且不能含 [ ] : * ? / \\）："
            f"{text!r}"
        )
    return text


def _clean_cell(cell: Any) -> Any:
    if cell is None or isinstance(cell, (int, float, bool)):
        return cell
    text = str(cell)
    if len(text) > MAX_CELL_CHARS:
        raise ValueError(f"单元格太长（上限 {MAX_CELL_CHARS} 字）。")
    return text


def generate_xlsx(sheets: Sequence[dict]) -> bytes:
    """工作表列表 -> XLSX 字节（openpyxl 唯一权威）。

    ``sheets`` 每项 ``{"name": str, "rows": [[cell, ...], ...]}``；
    cell 为数字/布尔/空/文本，文本以 ``=`` 开头即公式（如
    ``=SUM(A1:A3)``），打开时由表格软件计算。
    """
    items = list(sheets or [])
    if not items:
        raise ValueError("至少要有一张工作表。")
    if len(items) > MAX_SHEETS:
        raise ValueError(f"工作表太多（上限 {MAX_SHEETS} 张）。")
    _require("openpyxl")
    from openpyxl import Workbook

    wb = Workbook()
    seen = set()
    for index, sheet in enumerate(items):
        if not isinstance(sheet, dict):
            raise ValueError("每张工作表必须是 {name, rows} 对象。")
        name = _clean_sheet_name(sheet.get("name"), index)
        if name in seen:
            raise ValueError(f"工作表名重复：{name}")
        seen.add(name)
        rows = list(sheet.get("rows") or [])
        if len(rows) > MAX_SHEET_ROWS:
            raise ValueError(f"工作表行数太多（上限 {MAX_SHEET_ROWS} 行）。")
        ws = wb.active if index == 0 else wb.create_sheet()
        ws.title = name
        for row in rows:
            cells = list(row or [])
            if len(cells) > MAX_SHEET_COLS:
                raise ValueError(f"工作表列数太多（上限 {MAX_SHEET_COLS} 列）。")
            ws.append([_clean_cell(c) for c in cells])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_pptx(title: str, slides: Sequence[dict] = ()) -> bytes:
    """标题 + 幻灯片列表 -> PPTX 字节（python-pptx 唯一权威）。

    ``slides`` 每项 ``{"title": str, "bullets": [str, ...]}``。
    """
    title = _clean_title(title)
    items = list(slides or [])
    if len(items) > MAX_SLIDES:
        raise ValueError(f"幻灯片太多（上限 {MAX_SLIDES} 页）。")
    _require("pptx")
    from pptx import Presentation

    prs = Presentation()
    cover = prs.slides.add_slide(prs.slide_layouts[0])
    cover.shapes.title.text = title
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("每页幻灯片必须是 {title, bullets} 对象。")
        slide_title = _clean_title(item.get("title"))
        bullets = [str(b) for b in (item.get("bullets") or [])]
        if len(bullets) > MAX_BULLETS:
            raise ValueError(f"单页要点太多（上限 {MAX_BULLETS} 条）。")
        for bullet in bullets:
            if len(bullet) > MAX_PARAGRAPH_CHARS:
                raise ValueError(f"单条要点太长（上限 {MAX_PARAGRAPH_CHARS} 字）。")
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = slide_title
        body = slide.placeholders[1].text_frame
        body.clear()
        for i, bullet in enumerate(bullets):
            para = body.paragraphs[0] if i == 0 else body.add_paragraph()
            para.text = bullet
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
