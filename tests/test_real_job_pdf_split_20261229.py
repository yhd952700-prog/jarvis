"""Guard: folder PDFs split into single-page PDFs (real job 6)."""
import hashlib
import io
import json

import pytest
from pypdf import PdfReader, PdfWriter

from src.documents.pdf_job import split_pdfs


def _pdf_bytes(pages):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_split_pdfs_folder(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    (src / "报告.pdf").write_bytes(_pdf_bytes(3))
    (src / "a.pdf").write_bytes(_pdf_bytes(1))
    (src / "bad.pdf").write_bytes(b"not a pdf")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    manifest = split_pdfs(src, out)
    assert manifest["split"] == 2
    assert manifest["failed"] == 1
    assert manifest["skipped"] == 1
    assert manifest["total_pages"] == 4
    names = sorted(p.name for p in out.glob("*.pdf"))
    assert names == ["a_p001.pdf", "报告_p001.pdf", "报告_p002.pdf", "报告_p003.pdf"]
    reader = PdfReader(str(out / "报告_p002.pdf"))
    assert len(reader.pages) == 1
    saved = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [f for f in saved["files"] if f["status"] == "split"][0]
    body = (out / entry["outputs"][0]["output"]).read_bytes()
    assert hashlib.sha256(body).hexdigest() == entry["outputs"][0]["output_sha256"]


def test_split_pdfs_rejects_missing_empty_and_inside(tmp_path):
    with pytest.raises(ValueError):
        split_pdfs(tmp_path / "nope", tmp_path / "out")
    src = tmp_path / "in"
    src.mkdir()
    (src / "bad.pdf").write_bytes(b"junk")
    with pytest.raises(ValueError):
        split_pdfs(src, tmp_path / "out2")
    with pytest.raises(ValueError):
        split_pdfs(src, src / "out")
