#!/usr/bin/env python3
"""Document face POC: MarkItDown + Docling whole official packages.

SBOM winner batch 4 (2027-01-01). The 714 ledger already adjudicated
the document face as a division of labour, not a delete-the-loser
choose-one (docs/OSS-UNIQUE-LEDGER-20261231.md: docling + markitdown
分工): MarkItDown 0.1.10 (MIT, Microsoft) is the sole
document-to-Markdown conversion authority, docling-slim 2.159.2 /
docling-core 2.110.0 (MIT, The Docling Contributors) is the sole
DoclingDocument validation/render authority. Neither is a second
conversion authority; removing either would break a shipped
text-tools entry (doc-to-markdown / docling-doc).

This POC runs the real single exits (src/common/markdown_convert.py,
src/common/docling_doc.py) against real generated documents on a
GitHub Actions runner with exact PyPI pins. No torch/OCR/model
extras, no plugins, no cloud/Azure route, no URL fetch.
Real user documents and full PDF/OCR pipeline: NOT_VERIFIED.
"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PINNED = {"markitdown": "0.1.10", "docling-slim": "2.159.2",
          "docling-core": "2.110.0"}
SENTINEL = "jarvis-document-face-sentinel"


def make_docx() -> bytes:
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/'
        'wordprocessingml/2006/main"><w:body>'
        f"<w:p><w:r><w:t>{SENTINEL} docx heading</w:t></w:r></w:p>"
        "<w:p><w:r><w:t>second paragraph survives conversion"
        "</w:t></w:r></w:p>"
        "</w:body></w:document>")
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/'
        '2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.'
        'openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.'
        'wordprocessingml.document.main+xml"/></Types>')
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/'
        'package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.'
        'openxmlformats.org/officeDocument/2006/relationships/'
        'officeDocument" Target="word/document.xml"/>'
        "</Relationships>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", document)
    return buf.getvalue()


def make_pdf() -> bytes:
    stream = (f"BT /F1 24 Tf 72 720 Td ({SENTINEL} pdf text) Tj ET"
              .encode())
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n").encode()
    return bytes(out)


def main() -> int:
    for pkg, pin in PINNED.items():
        got = version(pkg)
        assert got == pin, f"{pkg} {got} != pinned {pin}"
    print("pins exact:", PINNED)

    from src.common.docling_doc import docling_markdown
    from src.common.markdown_convert import convert_to_markdown

    docx_md = convert_to_markdown(make_docx(), "docx")
    assert docx_md and SENTINEL in docx_md, docx_md
    print("markitdown docx PASS chars", len(docx_md))

    pdf_md = convert_to_markdown(make_pdf(), "pdf")
    assert pdf_md and SENTINEL in pdf_md, pdf_md
    print("markitdown pdf PASS chars", len(pdf_md))

    html_md = convert_to_markdown(
        f"<h1>{SENTINEL}</h1><p>html body</p>".encode(), "html")
    assert html_md and SENTINEL in html_md, html_md
    csv_md = convert_to_markdown(
        f"name,value\n{SENTINEL},42\n".encode(), "csv")
    assert csv_md and SENTINEL in csv_md, csv_md
    print("markitdown html/csv PASS")

    # Fail-closed: garbage named pdf/docx never guessed-converted.
    assert convert_to_markdown(b"not a pdf at all", "pdf") is None
    assert convert_to_markdown(b"not a zip at all", "docx") is None
    assert convert_to_markdown(b"", "html") is None
    assert convert_to_markdown(make_docx(), "exe") is None
    print("markitdown fail-closed PASS")

    payload = json.dumps({
        "schema_name": "DoclingDocument", "version": "1.13.0",
        "name": "poc", "origin": None,
        "furniture": {"self_ref": "#/furniture", "parent": None,
                      "children": [], "content_layer": "furniture",
                      "name": "_root_", "label": "unspecified"},
        "body": {"self_ref": "#/body", "parent": None,
                 "children": [{"cref": "#/texts/0"}],
                 "content_layer": "body", "name": "_root_",
                 "label": "unspecified"},
        "groups": [],
        "texts": [{"self_ref": "#/texts/0",
                   "parent": {"cref": "#/body"}, "children": [],
                   "content_layer": "body", "label": "text",
                   "prov": [], "orig": SENTINEL, "text": SENTINEL}],
        "pictures": [], "tables": [], "key_value_items": [],
        "form_items": [], "pages": {}})
    out = docling_markdown(payload)
    assert out is not None, "docling rejected valid DoclingDocument"
    assert out["provider"] == "docling-slim"
    assert out["sdk_version"] == PINNED["docling-slim"]
    assert SENTINEL in out["markdown"], out
    assert "MarkItDown stays sole conversion authority" in out["note"]
    assert docling_markdown("{not json") is None
    assert docling_markdown('{"schema_name": "Nope"}') is None
    print("docling validate/render PASS markdown chars",
          len(out["markdown"]))

    print("DOCUMENT_POC PASS markitdown", PINNED["markitdown"],
          "docling-slim", PINNED["docling-slim"],
          "docling-core", PINNED["docling-core"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
