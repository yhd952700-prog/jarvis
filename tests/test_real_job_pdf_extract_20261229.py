import hashlib, json

def _make_text_pdf(path, lines):
    # Minimal one-page PDF with a real text layer (Helvetica, uncompressed).
    content = "BT /F1 18 Tf 40 700 Td " + " ".join(
        f"({line}) Tj 0 -30 Td" for line in lines) + " ET"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content.encode()),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += (b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (len(objs) + 1, xref))
    path.write_bytes(bytes(out))

def test_pdf_extract_real_files(tmp_path):
    from src.documents.pdf_job import extract_pdfs_text
    src = tmp_path / "src"; src.mkdir()
    _make_text_pdf(src / "invoice.pdf", ["Hello Jarvis", "Total 42"])
    _make_text_pdf(src / "notes.pdf", ["Second doc"])
    (src / "bad.pdf").write_bytes(b"not a pdf")
    (src / "note.txt").write_text("x")
    out = tmp_path / "out"
    m = extract_pdfs_text(src, out)
    assert m["extracted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["total_pages"] == 2
    text = (out / "invoice.txt").read_text(encoding="utf-8")
    assert "Hello Jarvis" in text and "Total 42" in text
    assert "Second doc" in (out / "notes.txt").read_text(encoding="utf-8")
    man = json.loads((out / "manifest.json").read_text())
    entry = {e["source"]: e for e in man["files"]}["invoice.pdf"]
    assert entry["status"] == "extracted" and entry["pages"] == 1
    assert hashlib.sha256((out / "invoice.txt").read_bytes()).hexdigest() == entry["output_sha256"]
    assert entry["chars"] == len(text)

def test_pdf_extract_out_inside_src_refused(tmp_path):
    from src.documents.pdf_job import extract_pdfs_text
    import pytest
    src = tmp_path / "src"; src.mkdir()
    _make_text_pdf(src / "a.pdf", ["x"])
    with pytest.raises(ValueError):
        extract_pdfs_text(src, src / "out")
