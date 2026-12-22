"""lxml XML 解析唯一权威等价/负测（全球扩展第十七批分片 A）。

旧面 src 内四处标准库 ``xml.etree.ElementTree.fromstring`` 解析不可信
XML（knowledge/text 与 content_patrol 两套 XLSX 部件、pipelines/sources
XML 记录、web_research arXiv Atom 响应）：
- 内部实体展开无上限：探针实测三层嵌套实体被 ET 展开为 3300 字符
  （billion-laughs 形态，层数/倍率再加即内存放大）；
- 深嵌套无上限：5000 层 ET 照收，pipelines 递归转 dict 随之深递归；
- 外部 DTD 声明被静默忽略（``<!DOCTYPE r SYSTEM "http://...">``
  照常解析），文档自带外部引用不报错、不留痕。

新单出口 ``src.common.xml_parse`` 委托 lxml（BSD-3-Clause，锁 6.1.3，
此前 python-docx 传递依赖、src 零 import）硬化解析器：
resolve_entities=False / no_network=True / load_dtd=False /
huge_tree=False / recover=False、注释与处理指令移除（保 ET 契约）。
fail-closed 收紧：任何 DOCTYPE（内部/外部实体、外部 DTD 一律）、
实体节点、空输入、非 bytes/str、畸形 XML 一律 XmlParseError；
预定义实体（&amp; 等）与 CDATA、命名空间、属性、findtext 保旧契约。
str 输入按已解码文本处理（编码声明不二次解码，保 ET str 语义）；
bytes 输入尊重声明/BOM。
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from src.common.xml_parse import XmlParseError, parse_xml

ROOT = Path(__file__).resolve().parents[1]
ATOM = {"atom": "http://www.w3.org/2005/Atom"}


def test_atom_namespace_findtext_contract():
    doc = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        "<entry><title>标题 &amp; A</title><id>http://x/1</id>"
        "<published>2026-12-19T00:00:00Z</published>"
        "<summary><![CDATA[<b>摘要</b>]]></summary></entry></feed>"
    )
    root = parse_xml(doc)
    entries = root.findall("atom:entry", ATOM)
    assert len(entries) == 1
    assert entries[0].findtext("atom:title", default="", namespaces=ATOM) == "标题 & A"
    assert entries[0].findtext("atom:summary", default="", namespaces=ATOM) == "<b>摘要</b>"
    assert entries[0].findtext("atom:missing", default="d", namespaces=ATOM) == "d"


def test_str_encoding_declaration_not_redecoded():
    # ET str 语义：已解码文本的编码声明被忽略，不得按 ISO-8859-1 二次解码乱码
    root = parse_xml('<?xml version="1.0" encoding="ISO-8859-1"?><r>中文</r>')
    assert root.text == "中文"


def test_bytes_encoding_declaration_respected():
    root = parse_xml('<?xml version="1.0" encoding="GBK"?><r>中文</r>'.encode("gbk"))
    assert root.text == "中文"
    root = parse_xml(b"\xef\xbb\xbf<r>\xe4\xb8\xad\xe6\x96\x87</r>")
    assert root.text == "中文"


def test_attributes_children_text_tail_contract():
    root = parse_xml(b'<r a="1"><c x="2">t</c>tail<c>y</c></r>')
    assert dict(root.attrib) == {"a": "1"}
    assert [child.tag for child in root] == ["c", "c"]
    assert root[0].attrib.get("x") == "2"
    assert root[0].text == "t"
    assert root[0].tail == "tail"
    assert [node.tag for node in root.iter()] == ["r", "c", "c"]


def test_comments_and_pis_removed_like_et():
    root = parse_xml(b"<r><!-- note --><?pi data?><c>x</c></r>")
    assert [child.tag for child in root] == ["c"]


def test_xlsx_parts_shape():
    shared = parse_xml(
        b'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="2" uniqueCount="2">'
        b"<si><t>one</t></si><si><r><t>tw</t></r><r><t>o</t></r></si></sst>"
    )
    values = [
        "".join(n.text or "" for n in item.iter() if n.tag.rsplit("}", 1)[-1] == "t")
        for item in shared
    ]
    assert values == ["one", "two"]


@pytest.mark.parametrize("doc", [
    # billion laughs：旧 ET 展开， 新面必须拒绝而非展开
    '<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lollollol">'
    '<!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">]>'
    "<r>&lol2;</r>",
    # 外部实体（XXE）
    '<!DOCTYPE r [<!ENTITY x SYSTEM "file:///etc/passwd">]><r>&x;</r>',
    # 外部 DTD：旧 ET 静默忽略
    '<!DOCTYPE r SYSTEM "http://127.0.0.1:9/x.dtd"><r>x</r>',
    # 参数实体
    '<!DOCTYPE r [<!ENTITY % p "<!ENTITY x \'y\'>"> %p;]><r>&x;</r>',
    # 无实体 DOCTYPE 同样拒绝（不可信文档不带 DTD）
    "<!DOCTYPE r><r>x</r>",
    # 未定义实体
    "<r>&nope;</r>",
])
def test_doctype_and_entities_fail_closed(doc):
    with pytest.raises(XmlParseError):
        parse_xml(doc)
    with pytest.raises(XmlParseError):
        parse_xml(doc.encode())


def test_deep_nesting_fail_closed():
    with pytest.raises(XmlParseError):
        parse_xml("<r>" * 5000 + "x" + "</r>" * 5000)


@pytest.mark.parametrize("doc", [b"", "", b"   ", b"not xml", b"<r>", b"<r></q>",
                                 None, 123, ["<r/>"], b"<r>\x00</r>"])
def test_malformed_and_wrong_type_fail_closed(doc):
    with pytest.raises(XmlParseError):
        parse_xml(doc)


def test_no_elementtree_left_in_src():
    offenders = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "from xml.etree" in text or "import xml.etree" in text:
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []


def test_xlsx_extract_end_to_end(tmp_path):
    from src.ai.knowledge.text import extract_content

    path = tmp_path / "book.xlsx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
            "</Types>",
        )
        archive.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        archive.writestr(
            "xl/sharedStrings.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="2" uniqueCount="2">'
            "<si><t>名称</t></si><si><t>甲</t></si></sst>",
        )
        archive.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="表一" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        archive.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        )
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c>'
            '<c r="B1"><v>42</v></c></row>'
            '<row r="2"><c r="A2" t="s"><v>1</v></c></row></sheetData></worksheet>',
        )
    result = extract_content(path, "book.xlsx")
    assert "名称" in result.text
    assert "甲" in result.text
    assert "42" in result.text


def test_pipelines_xml_records_and_error_contract(tmp_path):
    from src.pipelines import FileSource, PipelineContext, PipelineError

    good = tmp_path / "data.xml"
    good.write_text(
        "<root><item id='1'><name>甲</name></item>"
        "<item id='2'><name>乙</name><name>丙</name></item></root>",
        encoding="utf-8",
    )
    records = FileSource(str(good)).process(None, PipelineContext())
    assert records[0]["id"] == "1"
    assert records[0]["name"]["_text"] == "甲"
    assert [n["_text"] for n in records[1]["name"]] == ["乙", "丙"]

    bad = tmp_path / "bad.xml"
    bad.write_text("<!DOCTYPE r [<!ENTITY x 'y'>]><r><i>&x;</i></r>",
                   encoding="utf-8")
    with pytest.raises(PipelineError):
        FileSource(str(bad)).process(None, PipelineContext())


def test_web_research_arxiv_and_safe_error(monkeypatch):
    from src.ai import web_research as wr

    body = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
        "<title>Paper A</title><id>http://arxiv.org/abs/1</id>"
        "<published>2026-12-01T00:00:00Z</published>"
        "<summary>Sum</summary></entry></feed>"
    )
    monkeypatch.setattr(wr, "http_get", lambda url, timeout: body)
    results = wr._arxiv("AI", 5, 3.0, None)
    assert [r.title for r in results] == ["Paper A"]
    assert wr._safe_error(XmlParseError("x")) == "invalid response"


def test_malformed_xlsx_error_contracts(tmp_path):
    from src.ai.knowledge.text import TextExtractionError, extract_content
    from src.tasks.content_patrol import FileLedgerSource, LedgerLoadError

    path = tmp_path / "bad.xlsx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/sharedStrings.xml", "<sst><si>")
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/'
            'spreadsheetml/2006/main"><sheetData/></worksheet>',
        )
    with pytest.raises(TextExtractionError):
        extract_content(path, "bad.xlsx")
    with pytest.raises(LedgerLoadError):
        FileLedgerSource(path).load()
