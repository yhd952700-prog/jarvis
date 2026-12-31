"""文档全格式解析差分测试（全球新缺口分片 A，2026-12-19）。

单一提取出口 ``src.knowledge.extractors.extract_document`` 扩面
xlsx/pptx/odt/ods/odp/csv/eml/msg；企业 KB（``src.ai.knowledge.text``）
全委托、手写 XLSX 解析已删。样本全部由成熟库真写出（openpyxl /
python-pptx / odfpy / stdlib email），MSG 用最小 CFB 构造器拼真
OLE 容器（olefile 只读、无写出库；流填充至 miniFAT 截止以上）。
"""

from __future__ import annotations

import io
import struct
import zipfile
from datetime import date
from email.message import EmailMessage

import pytest

from src.knowledge.extractors import (
    CorruptedDocument,
    EmptyDocument,
    ExtractionLimits,
    FileTooLarge,
    UnsupportedFileType,
    extract_document,
)

# ---------------------------------------------------------------------------
# 样本构造
# ---------------------------------------------------------------------------


def xlsx_bytes() -> bytes:
    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "合同台账"
    sheet.append(["合同编号", "金额", "签订日"])
    sheet.append(["HT-2026-001", 12000, date(2026, 12, 19)])
    sheet.append(["HT-2026-002", 3.5, None])
    other = workbook.create_sheet("第二表")
    other.append(["备注甲"])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def pptx_bytes() -> bytes:
    from pptx import Presentation
    from pptx.util import Inches

    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "季度汇报甲"
    slide.placeholders[1].text = "第一点乙\n第二点丙"
    slide.notes_slide.notes_text_frame.text = "讲者备注丁"
    slide2 = presentation.slides.add_slide(presentation.slide_layouts[6])
    table_shape = slide2.shapes.add_table(
        2, 2, Inches(1), Inches(1), Inches(4), Inches(1)
    )
    table = table_shape.table
    table.cell(0, 0).text = "指标"
    table.cell(0, 1).text = "值"
    table.cell(1, 0).text = "收入"
    table.cell(1, 1).text = "100"
    buffer = io.BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def odt_bytes() -> bytes:
    from odf.opendocument import OpenDocumentText
    from odf.text import H, P

    document = OpenDocumentText()
    document.text.addElement(H(outlinelevel=1, text="标题甲"))
    document.text.addElement(P(text="正文乙"))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def ods_bytes() -> bytes:
    from odf.opendocument import OpenDocumentSpreadsheet
    from odf.table import Table, TableCell, TableRow
    from odf.text import P

    document = OpenDocumentSpreadsheet()
    table = Table(name="台账")
    for values in (("编号", "金额"), ("HT-1", "12000")):
        row = TableRow()
        for value in values:
            cell = TableCell()
            cell.addElement(P(text=value))
            row.addElement(cell)
        table.addElement(row)
    document.spreadsheet.addElement(table)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def eml_bytes() -> bytes:
    message = EmailMessage()
    message["Subject"] = "合同邮件甲"
    message["From"] = "alice@example.com"
    message["To"] = "bob@example.com"
    message.set_content("邮件正文乙，请查收附件。")
    message.add_attachment(
        xlsx_bytes(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="台账.xlsx",
    )
    message.add_attachment(
        b"MZ fake",
        maintype="application",
        subtype="octet-stream",
        filename="evil.exe",
    )
    return message.as_bytes()


_FREE, _END, _FATSECT = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD


def _cfb(streams) -> bytes:
    """最小 CFB v3 容器：streams=[(path_tuple, bytes>=4096)]。"""
    entries = [{"name": "Root Entry", "type": 5, "path": (), "data": b""}]
    seen = {()}
    for path, data in streams:
        for i in range(1, len(path)):
            if path[:i] not in seen:
                seen.add(path[:i])
                entries.append(
                    {"name": path[i - 1], "type": 1, "path": path[:i], "data": b""}
                )
        entries.append({"name": path[-1], "type": 2, "path": path, "data": data})
    index = {e["path"]: i for i, e in enumerate(entries)}
    children = {}
    for entry in entries[1:]:
        children.setdefault(entry["path"][:-1], []).append(index[entry["path"]])
    for entry in entries:
        entry["child"] = children.get(entry["path"], [_FREE])[0]
        entry["left"] = _FREE
        entry["right"] = _FREE
    for kids in children.values():
        for first, second in zip(kids, kids[1:], strict=False):
            entries[first]["right"] = second

    sector = 512
    fat: list = []
    body = bytearray()

    def alloc(data: bytes) -> int:
        start = len(fat)
        count = max(1, (len(data) + sector - 1) // sector)
        for i in range(count):
            fat.append(start + i + 1 if i < count - 1 else _END)
            chunk = data[i * sector:(i + 1) * sector]
            body.extend(chunk + b"\x00" * (sector - len(chunk)))
        return start

    for entry in entries:
        if entry["type"] == 2:
            entry["start"] = alloc(entry["data"])
            entry["size"] = len(entry["data"])
        else:
            entry["start"], entry["size"] = _END, 0
    directory = bytearray()
    for entry in entries:
        name = entry["name"].encode("utf-16-le") + b"\x00\x00"
        record = bytearray(128)
        record[:len(name)] = name
        struct.pack_into("<H", record, 64, len(name))
        record[66] = entry["type"]
        record[67] = 1
        struct.pack_into(
            "<III", record, 68, entry["left"], entry["right"], entry["child"]
        )
        struct.pack_into("<I", record, 116, entry["start"])
        struct.pack_into("<Q", record, 120, entry["size"])
        directory.extend(record)
    dir_start = alloc(bytes(directory))
    fat_start = len(fat)
    n_fat = 1
    while len(fat) + n_fat > n_fat * 128:
        n_fat += 1
    fat.extend([_FATSECT] * n_fat)
    fat_bytes = b"".join(struct.pack("<I", v) for v in fat)
    body.extend(fat_bytes + b"\xff" * (n_fat * sector - len(fat_bytes)))

    header = bytearray(512)
    header[:8] = bytes.fromhex("d0cf11e0a1b11ae1")
    struct.pack_into("<HHHHH", header, 24, 0x003E, 3, 0xFFFE, 9, 6)
    struct.pack_into("<I", header, 44, n_fat)
    struct.pack_into("<I", header, 48, dir_start)
    struct.pack_into("<I", header, 56, 4096)
    struct.pack_into("<I", header, 60, _END)
    struct.pack_into("<I", header, 68, _END)
    for i in range(109):
        struct.pack_into(
            "<I", header, 76 + i * 4, fat_start + i if i < n_fat else _FREE
        )
    return bytes(header) + bytes(body)


def _u16(text: str) -> bytes:
    data = text.encode("utf-16-le") + b"\x00\x00"
    return data + b" \x00" * max(0, (4096 - len(data)) // 2)


def msg_bytes() -> bytes:
    attachment = "附件正文丙\n".encode() * 400
    return _cfb([
        (("__substg1.0_0037001F",), _u16("MSG主题甲")),
        (("__substg1.0_1000001F",), _u16("MSG正文乙，请查收。")),
        (("__substg1.0_0C1A001F",), _u16("Alice")),
        (("__attach_version1.0_#00000000", "__substg1.0_3704001F"),
         _u16("说明.txt")),
        (("__attach_version1.0_#00000000", "__substg1.0_37010102"),
         attachment),
    ])


# ---------------------------------------------------------------------------
# XLSX / PPTX / ODF / CSV
# ---------------------------------------------------------------------------


def test_xlsx_typed_cells_and_sheets():
    document = extract_document(xlsx_bytes(), "contracts.xlsx")
    assert document.file_type == "xlsx"
    assert "# 工作表：合同台账" in document.text
    assert "合同编号 | 金额 | 签订日" in document.text
    assert "HT-2026-001 | 12000 | 2026-12-19" in document.text
    assert "HT-2026-002 | 3.5" in document.text
    assert "# 工作表：第二表" in document.text
    assert document.metadata["sheets"] == 2
    assert document.metadata["rows"] == 4


def test_xlsx_row_cap_truncates_with_visible_note():
    limits = ExtractionLimits(max_spreadsheet_rows=2)
    document = extract_document(xlsx_bytes(), "contracts.xlsx", limits=limits)
    assert document.metadata["truncated"] is True
    assert "后续行未索引" in document.text


def test_xlsx_corrupted_and_zip_bomb_fail_closed():
    with pytest.raises(CorruptedDocument):
        extract_document(b"not a zip at all", "broken.xlsx")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/worksheets/sheet1.xml", b"0" * (2 * 1024 * 1024))
    limits = ExtractionLimits(max_uncompressed_bytes=1024 * 1024)
    with pytest.raises(FileTooLarge):
        extract_document(buffer.getvalue(), "bomb.xlsx", limits=limits)


def test_pptx_slides_notes_and_table():
    document = extract_document(pptx_bytes(), "deck.pptx")
    assert document.file_type == "pptx"
    assert document.page_count == 2
    assert document.title == "季度汇报甲"
    assert document.pages[0][0] == 1
    assert "第一点乙" in document.pages[0][1]
    assert "讲者备注：讲者备注丁" in document.pages[0][1]
    assert "| 收入 | 100 |" in document.pages[1][1]


def test_pptx_corrupted_fails_closed():
    with pytest.raises(CorruptedDocument):
        extract_document(b"PK\x03\x04 garbage", "broken.pptx")


def test_odt_and_ods():
    document = extract_document(odt_bytes(), "a.odt")
    assert document.text == "# 标题甲\n\n正文乙"
    sheet = extract_document(ods_bytes(), "a.ods")
    assert "# 工作表：台账" in sheet.text
    assert "编号 | 金额" in sheet.text
    assert "HT-1 | 12000" in sheet.text
    with pytest.raises(CorruptedDocument):
        extract_document(b"not a zip", "broken.odt")


def test_csv_and_legacy_suffix_hint():
    document = extract_document("甲,乙\n1,2".encode(), "a.csv")
    assert document.file_type == "csv"
    assert "甲,乙" in document.text
    with pytest.raises(EmptyDocument):
        extract_document(b"  \n", "empty.csv")
    with pytest.raises(UnsupportedFileType) as raised:
        extract_document(b"\xd0\xcf\x11\xe0", "old.xls")
    assert "另存为新版格式" in str(raised.value)


# ---------------------------------------------------------------------------
# EML / MSG + 附件递归
# ---------------------------------------------------------------------------


def test_eml_headers_body_and_attachment_recursion():
    document = extract_document(eml_bytes(), "mail.eml")
    assert document.file_type == "eml"
    assert document.title == "合同邮件甲"
    assert "发件人：alice@example.com" in document.text
    assert "邮件正文乙" in document.text
    # xlsx 附件经同一出口真提取；exe 只列名明示未索引，不静默丢弃。
    assert "# 附件：台账.xlsx" in document.text
    assert "HT-2026-001" in document.text
    assert "evil.exe" in document.text
    assert "未索引正文" in document.text
    statuses = {r["name"]: r["status"] for r in document.metadata["attachments"]}
    assert statuses["台账.xlsx"] == "extracted"
    assert statuses["evil.exe"] == "listed_unsupported"


def test_eml_nested_depth_cap():
    inner = EmailMessage()
    inner["Subject"] = "内层邮件"
    inner.set_content("内层正文")
    outer = EmailMessage()
    outer["Subject"] = "外层邮件"
    outer.set_content("外层正文")
    outer.add_attachment(
        inner.as_bytes(), maintype="message", subtype="rfc822",
        filename="inner.eml",
    )
    document = extract_document(
        outer.as_bytes(), "outer.eml",
        limits=ExtractionLimits(max_email_depth=0),
    )
    assert "嵌套邮件深度超过上限" in document.text
    assert "内层正文" not in document.text


def test_msg_subject_body_and_attachment():
    document = extract_document(msg_bytes(), "mail.msg")
    assert document.file_type == "msg"
    assert document.title == "MSG主题甲"
    assert "发件人：Alice" in document.text
    assert "MSG正文乙" in document.text
    assert "# 附件：说明.txt" in document.text
    assert "附件正文丙" in document.text
    assert document.metadata["attachments"][0]["status"] == "extracted"


def test_msg_non_ole_fails_closed():
    with pytest.raises(CorruptedDocument):
        extract_document(b"Subject: not outlook\r\n\r\nbody", "fake.msg")


# ---------------------------------------------------------------------------
# 企业 KB 委托单一出口
# ---------------------------------------------------------------------------


def test_enterprise_kb_delegates_new_formats(tmp_path):
    from src.ai.knowledge.text import extract_content, supported_types

    # 支持集判定唯一权威是 TS 核心（dual 192A 删 Python
    # SUPPORTED_SUFFIXES）；supported_types() 回无点后缀名。
    supported = supported_types()
    for suffix in (".xlsx", ".pptx", ".odt", ".ods", ".odp", ".csv",
                   ".eml", ".msg"):
        assert suffix.lstrip(".") in supported
    deck = tmp_path / "deck.pptx"
    deck.write_bytes(pptx_bytes())
    content = extract_content(deck, "deck.pptx")
    assert content.file_type == "pptx"
    assert "季度汇报甲" in content.text
    mail = tmp_path / "mail.eml"
    mail.write_bytes(eml_bytes())
    content = extract_content(mail, "mail.eml")
    assert content.file_type == "eml"
    assert "HT-2026-001" in content.text
