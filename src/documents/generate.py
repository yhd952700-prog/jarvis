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

限额/结构校验判定（标题/段落/表格/工作表/幻灯片的上限、
表名合法与重名、校验与引擎检查的先后序）唯一权威是 TS 核心
``sidecar/src/document-limits.ts``（双引擎 119A，IPC
``documents.limits``，global_legacy 信封）；本模块只做适配：
提取 typed facts（长度/计数/种类/坏字符布尔/表名不透明码/
提取错误标记）过 IPC，文档原文留本地回填，核心不可用
fail-closed 抛错、不编造文件。超限/非法抛 ``ValueError``
人话（文案本地渲染）；引擎包缺失抛 ``EngineUnavailableError``
（503 人话），绝不回退手写格式——回退即第二权威。
"""

from __future__ import annotations

import io
from typing import Any, List, Optional, Sequence

from src.common.document_value import (
    document_verdict_or_none,
    judged_document_cell,
    judged_document_sequence,
    judged_document_sheet_bad,
    judged_document_sheet_key,
    judged_document_text,
    judged_document_title,
)
from src.common.engines import EngineUnavailableError
from src.dual_engine import document_limits as _limits

_HINT = (
    "文档生成组件没装好：重装 Jarvis 随包依赖即可"
    "（reportlab / openpyxl / python-pptx），装好后重试。"
)

_MESSAGES = {
    "title_empty": "文档标题不能为空。",
    "title_too_long": "文档标题太长（上限 200 字）。",
    "paragraphs_too_many": "段落太多（上限 200 段）。",
    "paragraph_too_long": "单段太长（上限 5000 字）。",
    "table_rows_too_many": "表格行数太多（上限 500 行）。",
    "table_cols_too_many": "表格列数太多（上限 32 列）。",
    "table_cell_too_long": "单元格太长（上限 5000 字）。",
    "sheets_empty": "至少要有一张工作表。",
    "sheets_too_many": "工作表太多（上限 20 张）。",
    "sheet_not_object": "每张工作表必须是 {name, rows} 对象。",
    "sheet_rows_too_many": "工作表行数太多（上限 5000 行）。",
    "sheet_cols_too_many": "工作表列数太多（上限 64 列）。",
    "sheet_cell_too_long": "单元格太长（上限 5000 字）。",
    "slides_too_many": "幻灯片太多（上限 100 页）。",
    "slide_not_object": "每页幻灯片必须是 {title, bullets} 对象。",
    "bullets_too_many": "单页要点太多（上限 50 条）。",
    "bullet_too_long": "单条要点太长（上限 5000 字）。",
}


def _require(module: str) -> Any:
    try:
        __import__(module)
    except Exception as exc:  # noqa: BLE001 - 缺引擎如实报 503，不编结果
        raise EngineUnavailableError(
            "文档生成组件没装好，这份文档生成不了。", _HINT
        ) from exc
    import sys

    return sys.modules[module]


def _judge(method: str, params: dict, errors: Optional[dict] = None) -> dict:
    """One TS judgement call; refusal reasons render to the
    legacy ValueError messages locally, extraction errors
    replay the original local exception in legacy order.
    Core unavailable raises (fail-closed), never a local
    fallback verdict."""
    try:
        verdict = _limits.judge(method, _limits.GLOBAL_SPACE, params)
        expected = len(params.get("sheets") or []) \
            if method == "xlsx_sheets" else None
        judged = document_verdict_or_none(
            method, verdict, expected, facts=params)
        if judged is None:
            raise ValueError("文档判定结果不合法。")
        return judged
    except _limits.DocumentLimitsRefusalError as exc:
        if exc.reason == "extraction_error" and errors is not None:
            key = (exc.params.get("stage"), exc.params.get("sheet", -1),
                   exc.params.get("row", -1))
            original = errors.get(key)
            if original is None:
                # Tampered refusal naming no staged extraction:
                # neutral refusal, never a KeyError crash.
                raise ValueError("文档判定结果不合法。") from None
            raise original from None
        message = _MESSAGES.get(exc.reason)
        if message is not None:
            raise ValueError(message) from exc
        raise


def _extract(fn, errors: dict, key: tuple, default):
    try:
        return fn(), False
    except Exception as exc:  # noqa: BLE001 - 提取错误标记回放
        errors[key] = exc
        return default, True


def _title_fact(title: Any) -> str:
    # 形状判定归 document_value：容器绝不 repr、非法字符判坏；
    # 提取错误仍走标记回放，限额先后序归 TS 核心不变。
    return judged_document_title(title)


def generate_pdf(
    title: str,
    paragraphs: Sequence[str] = (),
    table: Optional[Sequence[Sequence[Any]]] = None,
) -> bytes:
    """标题 + 段落 + 可选表格 -> PDF 字节（reportlab 唯一权威）。"""
    errors: dict = {}
    title, title_error = _extract(
        lambda: _title_fact(title), errors, ("title", -1, -1), "")
    items, para_error = _extract(
        lambda: [judged_document_text(p) for p in
                 judged_document_sequence(paragraphs, "段落")],
        errors, ("paragraphs", -1, -1), [])
    rows, table_error = _extract(
        lambda: [[judged_document_text(c) for c in
                  judged_document_sequence(row, "表格行")]
                 for row in judged_document_sequence(table, "表格")],
        errors, ("table", -1, -1), [])
    _judge("pdf", {
        "title_error": title_error,
        "title_len": len(title),
        "para_error": para_error,
        "para_count": len(items),
        "para_max_len": max((len(p) for p in items), default=0),
        "table_error": table_error,
        "table_rows": [
            {"cols": len(row),
             "max_cell_len": max((len(c) for c in row), default=0)}
            for row in rows
        ],
    }, errors)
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
    for para in items:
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


def _sheet_rows_facts(rows: list) -> tuple:
    """Extract per-row facts + cleaned cells. Conversion
    errors are recorded as markers for the TS core to
    order against the limit gates; the original exception
    is replayed locally only if the core verdict says so."""
    facts = []
    cleaned_rows = []
    errors = {}
    for index, row in enumerate(rows):
        try:
            cells = judged_document_sequence(row, "工作表行")
        except Exception as exc:  # noqa: BLE001 - 提取错误标记回放
            facts.append({"row_error": True})
            cleaned_rows.append([])
            errors[index] = exc
            continue
        cleaned = []
        pre_error_max = 0
        has_error = False
        for cell in cells:
            try:
                judged = judged_document_cell(cell)
            except Exception as exc:  # noqa: BLE001 - 提取错误标记回放
                has_error = True
                errors.setdefault(index, exc)
                cleaned.append("")
                continue
            if not has_error and isinstance(judged, str):
                pre_error_max = max(pre_error_max, len(judged))
            cleaned.append(judged)
        facts.append({
            "cols": len(cells),
            "pre_error_max_len": pre_error_max,
            "has_error": has_error,
        })
        cleaned_rows.append(cleaned)
    return facts, cleaned_rows, errors


def generate_xlsx(sheets: Sequence[dict]) -> bytes:
    """工作表列表 -> XLSX 字节（openpyxl 唯一权威）。

    ``sheets`` 每项 ``{"name": str, "rows": [[cell, ...], ...]}``；
    cell 为数字/布尔/空/文本，文本以 ``=`` 开头即公式（如
    ``=SUM(A1:A3)``），打开时由表格软件计算。
    """
    if sheets is not None and type(sheets) not in (list, tuple):
        raise ValueError("每张工作表必须是 {name, rows} 对象。")
    items = list(sheets or [])
    _judge("xlsx_count", {"count": len(items)})
    _require("openpyxl")
    from openpyxl import Workbook

    codes: dict = {}

    def code(text: str) -> int:
        # Excel compares sheet names case-insensitively; the
        # opaque code fact must too (document-check d).
        key = judged_document_sheet_key(text)
        if key not in codes:
            codes[key] = len(codes)
        return codes[key]

    errors: dict = {}
    facts = []
    planned = []
    for index, sheet in enumerate(items):
        is_dict = type(sheet) is dict
        stripped, name_error = _extract(
            lambda sheet=sheet: _title_fact(sheet.get("name")),
            errors, ("name", index, -1), "") if is_dict else ("", False)
        default_name = f"Sheet{index + 1}"
        raw_rows, rows_error = _extract(
            lambda sheet=sheet: judged_document_sequence(
                sheet.get("rows"), "工作表行"),
            errors, ("rows", index, -1), []) if is_dict else ([], False)
        row_facts, cleaned_rows, row_errors = _sheet_rows_facts(raw_rows)
        for row_index, exc in row_errors.items():
            stage = "row" if row_facts[row_index].get("row_error") else "cell"
            errors[(stage, index, row_index)] = exc
        facts.append({
            "is_dict": is_dict,
            "name_error": name_error,
            "name_len": len(stripped),
            "name_bad_char": judged_document_sheet_bad(stripped),
            "code_stripped": code(stripped),
            "code_default": code(default_name),
            "rows_error": rows_error,
            "rows_count": len(raw_rows),
            "rows": row_facts,
        })
        planned.append([stripped, default_name, cleaned_rows])
    try:
        verdict = _judge("xlsx_sheets", {"sheets": facts}, errors)
    except _limits.DocumentLimitsRefusalError as exc:
        index = exc.params.get("sheet", 0)
        if type(index) is not int or not 0 <= index < len(planned):
            raise
        stripped, default_name = planned[index][0], planned[index][1]
        name = default_name if exc.params.get("use_default") else stripped
        if exc.reason == "sheet_name_invalid":
            raise ValueError(
                "工作表名不合法（最多 31 字，且不能含 [ ] : * ? / \\）："
                f"{name!r}"
            ) from exc
        if exc.reason == "sheet_name_duplicate":
            raise ValueError(f"工作表名重复：{name}") from exc
        raise
    for plan, name_plan in zip(planned, verdict["name_plans"], strict=True):
        plan[0] = plan[1] if name_plan["use_default"] else plan[0]
    planned = [(plan[0], plan[2]) for plan in planned]

    wb = Workbook()
    for index, (name, cleaned_rows) in enumerate(planned):
        ws = wb.active if index == 0 else wb.create_sheet()
        ws.title = name
        for cleaned in cleaned_rows:
            ws.append(cleaned)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def write_xlsx_workbook(sheets: Sequence[tuple]) -> bytes:
    """Job-scale XLSX writer under the same openpyxl authority.

    ``sheets`` is ``[(name, rows), ...]`` with cell values written
    unconverted; unlike :func:`generate_xlsx` there are no document
    limits here -- the calling job caps file count and sheet names
    (folder merge legitimately exceeds the 20-sheet document cap).
    """
    _require("openpyxl")
    from openpyxl import Workbook

    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets:
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(list(row))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_pptx(title: str, slides: Sequence[dict] = ()) -> bytes:
    """标题 + 幻灯片列表 -> PPTX 字节（python-pptx 唯一权威）。

    ``slides`` 每项 ``{"title": str, "bullets": [str, ...]}``。
    """
    errors: dict = {}
    title, title_error = _extract(
        lambda: _title_fact(title), errors, ("title", -1, -1), "")
    items, slides_error = _extract(
        lambda: judged_document_sequence(slides, "幻灯片"),
        errors, ("slides", -1, -1), [])
    _judge("pptx_head", {
        "title_error": title_error,
        "title_len": len(title),
        "slides_error": slides_error,
        "slides_count": len(items),
    }, errors)
    _require("pptx")
    from pptx import Presentation

    facts = []
    planned = []
    for index, item in enumerate(items):
        is_dict = type(item) is dict
        slide_title, slide_title_error = (
            _extract(
                lambda item=item: _title_fact(item.get("title")),
                errors,
                ("slide_title", index, -1),
                "",
            )
            if is_dict
            else ("", False)
        )
        bullets, bullets_error = (
            _extract(
                lambda item=item: [
                    judged_document_text(b)
                    for b in judged_document_sequence(item.get("bullets"), "要点")
                ],
                errors,
                ("bullets", index, -1),
                [],
            )
            if is_dict
            else ([], False)
        )
        facts.append({
            "is_dict": is_dict,
            "title_error": slide_title_error,
            "title_len": len(slide_title),
            "bullets_error": bullets_error,
            "bullet_count": len(bullets),
            "bullet_max_len": max((len(b) for b in bullets), default=0),
        })
        planned.append((slide_title, bullets))
    _judge("pptx_slides", {"slides": facts}, errors)

    prs = Presentation()
    cover = prs.slides.add_slide(prs.slide_layouts[0])
    cover.shapes.title.text = title
    for slide_title, bullets in planned:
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
