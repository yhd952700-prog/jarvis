import hashlib, json
from pypdf import PdfWriter, PdfReader

def _make_pdf(path, pages):
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=200, height=200)
    with open(path, "wb") as fh:
        w.write(fh)

def test_pdf_merge_real_files(tmp_path):
    from src.documents.pdf_job import merge_pdfs
    src = tmp_path / "src"; src.mkdir()
    _make_pdf(src / "a.pdf", 2)
    _make_pdf(src / "b.pdf", 3)
    (src / "bad.pdf").write_bytes(b"not a pdf")
    (src / "note.txt").write_text("x")
    out = tmp_path / "merged.pdf"
    m = merge_pdfs(src, out)
    assert m["merged"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["total_pages"] == 5
    data = out.read_bytes()
    assert data[:5] == b"%PDF-"
    assert len(PdfReader(str(out)).pages) == 5
    man = json.loads((tmp_path / "manifest.json").read_text())
    assert hashlib.sha256(data).hexdigest() == man["output_sha256"]
    pages = {e["source"]: e["pages"] for e in man["files"] if e["status"] == "merged"}
    assert pages == {"a.pdf": 2, "b.pdf": 3}

def test_pdf_merge_out_inside_src_refused(tmp_path):
    from src.documents.pdf_job import merge_pdfs
    import pytest
    src = tmp_path / "src"; src.mkdir()
    _make_pdf(src / "a.pdf", 1)
    with pytest.raises(ValueError):
        merge_pdfs(src, src / "merged.pdf")
