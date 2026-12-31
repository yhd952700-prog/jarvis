"""文档生成成熟核心验证（后端建议 D 分片 A）。

差分/可打开口径：生成文件必须能被既有解析权威重新打开读回
（PDF 走 pypdf、XLSX 走 openpyxl 读回、PPTX 走 python-pptx
读回），内容逐项对得上；公式单元格必须是公式而非预计算值。
"""

from __future__ import annotations

import io

import pytest

from src.documents.generate import generate_pdf, generate_pptx, generate_xlsx


def test_pdf_opens_and_text_roundtrips():
    data = generate_pdf(
        "季度报告",
        ["第一段：营收增长。", "Second paragraph."],
        table=[["项目", "金额"], ["营收", "100"], ["成本", "60"]],
    )
    assert data.startswith(b"%PDF")
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    assert len(reader.pages) >= 1
    text = "".join(page.extract_text() or "" for page in reader.pages)
    assert "季度报告" in text
    assert "营收增长" in text
    assert "Second paragraph" in text
    assert "100" in text


def test_pdf_rejects_empty_title_and_oversize():
    with pytest.raises(ValueError):
        generate_pdf("  ")
    with pytest.raises(ValueError):
        generate_pdf("t", ["x" * 5001])
    with pytest.raises(ValueError):
        generate_pdf("t", table=[["c"] * 33])


def test_xlsx_opens_formula_preserved():
    data = generate_xlsx(
        [
            {
                "name": "报价",
                "rows": [
                    ["品名", "单价", "数量", "小计"],
                    ["A", 2.5, 4, "=B2*C2"],
                    ["B", 3, 2, "=B3*C3"],
                    ["合计", None, None, "=SUM(D2:D3)"],
                ],
            },
            {"name": "说明", "rows": [["EXW 价"]]},
        ]
    )
    assert data[:2] == b"PK"
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(data))
    assert wb.sheetnames == ["报价", "说明"]
    ws = wb["报价"]
    assert ws["A1"].value == "品名"
    assert ws["B2"].value == 2.5
    # 公式必须是公式（打开时由表格软件算），不是预计算的假值。
    assert ws["D2"].value == "=B2*C2"
    assert ws["D2"].data_type == "f"
    assert ws["D4"].value == "=SUM(D2:D3)"
    assert wb["说明"]["A1"].value == "EXW 价"


def test_xlsx_rejects_bad_sheet_names():
    with pytest.raises(ValueError):
        generate_xlsx([])
    with pytest.raises(ValueError):
        generate_xlsx([{"name": "a/b", "rows": []}])
    with pytest.raises(ValueError):
        generate_xlsx(
            [{"name": "x", "rows": []}, {"name": "x", "rows": []}]
        )


def test_pptx_opens_slides_roundtrip():
    data = generate_pptx(
        "产品介绍",
        [
            {"title": "卖点", "bullets": ["便宜", "好用"]},
            {"title": "价格", "bullets": ["$1.00/pc EXW"]},
        ],
    )
    assert data[:2] == b"PK"
    from pptx import Presentation

    prs = Presentation(io.BytesIO(data))
    assert len(prs.slides) == 3  # 封面 + 2 页
    assert prs.slides[0].shapes.title.text == "产品介绍"
    assert prs.slides[1].shapes.title.text == "卖点"
    body = prs.slides[1].placeholders[1].text_frame.text
    assert "便宜" in body and "好用" in body
    assert "$1.00/pc EXW" in prs.slides[2].placeholders[1].text_frame.text


def test_pptx_rejects_oversize():
    with pytest.raises(ValueError):
        generate_pptx("t", [{"title": "s", "bullets": ["b"] * 51}])


def test_single_authority_no_handwritten_formats():
    """生成面单出口：生成只在 documents/generate.py、字幕只在
    voice/subtitles.py；knowledge/extractors.py 是解析面单出口
    （全球新缺口线，load_workbook/Presentation 只读提取），
    与生成面分工不双写。"""
    import pathlib
    import re

    root = pathlib.Path(__file__).resolve().parents[2] / "src"
    offenders = []
    pattern = re.compile(
        r"^\s*(from|import)\s+(reportlab|openpyxl|pptx|pysubs2)\b", re.M
    )
    allowed = {
        root / "documents" / "generate.py",
        root / "voice" / "subtitles.py",
        root / "knowledge" / "extractors.py",
    }
    for path in root.rglob("*.py"):
        if path in allowed:
            continue
        if pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
            offenders.append(str(path.relative_to(root)))
    assert offenders == []


def test_job_workbook_authorities_roundtrip():
    """真活合并面走单权威：generate 写、extractors 读，值不转换。"""
    from src.documents.generate import write_xlsx_workbook
    from src.knowledge.extractors import read_xlsx_sheets

    body = write_xlsx_workbook([
        ("sales", [["name", "qty"], ["apple", 3]]),
        ("notes", [["city"], ["Taipei"]]),
    ])
    data = read_xlsx_sheets(body)
    assert [title for title, _ in data["sheets"]] == ["sales", "notes"]
    assert data["sheets"][0][1] == [["name", "qty"], ["apple", 3]]
    assert data["sheets"][data["active_index"]][0] == "sales"
