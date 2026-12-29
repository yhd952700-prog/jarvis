import hashlib, json

def test_contact_sheet_real_files(tmp_path):
    from PIL import Image
    from src.documents.image_job import contact_sheet_images
    src = tmp_path / "src"; src.mkdir()
    Image.new("RGB", (400, 200), (255, 0, 0)).save(src / "red.png")
    Image.new("RGB", (200, 400), (0, 0, 255)).save(src / "blue.jpg")
    Image.new("RGBA", (100, 100), (0, 255, 0, 128)).save(src / "green.png")
    (src / "bad.png").write_bytes(b"not an image")
    (src / "note.txt").write_text("x")
    out = tmp_path / "sheet.png"
    m = contact_sheet_images(src, out, cols=2, thumb=100)
    assert m["placed"] == 3 and m["failed"] == 1 and m["skipped"] == 1
    assert m["cols"] == 2 and m["rows"] == 2
    with Image.open(out) as im:
        assert im.size == (200, 200)
        # sorted order: bad(failed), blue, green, red -> cells blue,green / red,empty
        assert im.convert("RGB").getpixel((50, 50))[2] > 200
        assert im.convert("RGB").getpixel((50, 150))[0] > 200
    man = json.loads((tmp_path / "sheet.png.manifest.json").read_text())
    assert hashlib.sha256(out.read_bytes()).hexdigest() == man["output_sha256"]
    entry = {e["source"]: e for e in man["files"]}["red.png"]
    assert entry["status"] == "placed" and entry["width"] == 400

def test_contact_sheet_out_inside_src_refused(tmp_path):
    from PIL import Image
    from src.documents.image_job import contact_sheet_images
    import pytest
    src = tmp_path / "src"; src.mkdir()
    Image.new("RGB", (10, 10)).save(src / "a.png")
    with pytest.raises(ValueError):
        contact_sheet_images(src, src / "sheet.png")
    with pytest.raises(ValueError):
        contact_sheet_images(src, tmp_path / "sheet.jpg")
