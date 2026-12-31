import hashlib, json

def test_images_to_pdf_real_files(tmp_path):
    from PIL import Image
    from src.documents.image_job import images_to_pdf
    src = tmp_path / "src"; src.mkdir()
    Image.new("RGB", (400, 200), (255, 0, 0)).save(src / "a_red.png")
    Image.new("RGBA", (200, 400), (0, 0, 255, 128)).save(src / "b_blue.png")
    (src / "c_bad.png").write_bytes(b"not an image")
    (src / "note.txt").write_text("x")
    out = tmp_path / "album.pdf"
    m = images_to_pdf(src, out)
    assert m["pages"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    body = out.read_bytes()
    assert body.startswith(b"%PDF")
    assert body.count(b"/Type /Page") >= 2 or body.count(b"/Type/Page") >= 2
    man = json.loads((tmp_path / "album.pdf.manifest.json").read_text())
    assert hashlib.sha256(body).hexdigest() == man["output_sha256"]
    entry = {e["source"]: e for e in man["files"]}["a_red.png"]
    assert entry["status"] == "placed" and entry["page"] == 0 and entry["width"] == 400

def test_images_to_pdf_refusals(tmp_path):
    from PIL import Image
    from src.documents.image_job import images_to_pdf
    import pytest
    src = tmp_path / "src"; src.mkdir()
    Image.new("RGB", (10, 10)).save(src / "a.png")
    with pytest.raises(ValueError):
        images_to_pdf(src, src / "album.pdf")
    with pytest.raises(ValueError):
        images_to_pdf(src, tmp_path / "album.png")
    empty = tmp_path / "empty"; empty.mkdir()
    with pytest.raises(ValueError):
        images_to_pdf(empty, tmp_path / "none.pdf")
