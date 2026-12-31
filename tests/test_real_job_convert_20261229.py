"""Real job: folder of documents -> Markdown deliverables + manifest.

Uses mature libraries directly (python-docx MIT, openpyxl MIT via the
single extraction authority); this test creates real files and verifies
real output bytes and hashes -- not a judgement-only check.
"""
import hashlib
import json

import pytest


def _make_inputs(src):
    import docx
    from openpyxl import Workbook

    d = docx.Document()
    d.add_heading("季度报告", level=1)
    d.add_paragraph("营收增长百分之十二。")
    d.save(src / "report.docx")

    wb = Workbook()
    ws = wb.active
    ws.append(["产品", "数量"])
    ws.append(["罐子", 1000])
    wb.save(src / "stock.xlsx")

    (src / "notes.csv").write_text("name,qty\njar,5\n", encoding="utf-8")
    (src / "broken.docx").write_bytes(b"not a real docx")


def test_convert_folder_real_files(tmp_path):
    from src.documents.convert_job import convert_folder

    src = tmp_path / "in"
    out = tmp_path / "out"
    src.mkdir()
    _make_inputs(src)

    manifest = convert_folder(src, out)

    assert manifest["converted"] == 3
    assert manifest["failed"] == 1
    report = (out / "report.md").read_text(encoding="utf-8")
    assert "季度报告" in report and "营收增长" in report
    stock = (out / "stock.md").read_text(encoding="utf-8")
    assert "罐子" in stock and "1000" in stock
    assert "jar" in (out / "notes.md").read_text(encoding="utf-8")

    saved = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert saved == manifest
    for entry in manifest["files"]:
        if entry["status"] != "converted":
            assert entry["error"]
            continue
        data = (out / entry["output"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["output_sha256"]
        src_data = (src / entry["source"]).read_bytes()
        assert hashlib.sha256(src_data).hexdigest() == entry["source_sha256"]


def test_convert_refuses_output_inside_source(tmp_path):
    from src.documents.convert_job import convert_folder

    src = tmp_path / "in"
    src.mkdir()
    with pytest.raises(ValueError):
        convert_folder(src, src / "out")


def test_cli_docs_convert(tmp_path, capsys):
    from src.cli import main

    src = tmp_path / "in"
    out = tmp_path / "out"
    src.mkdir()
    _make_inputs(src)
    rc = main(["docs", "convert", "--src", str(src), "--out", str(out)])
    assert rc == 0
    assert (out / "report.md").exists()
    assert "converted" in capsys.readouterr().out
