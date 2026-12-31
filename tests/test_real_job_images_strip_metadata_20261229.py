import hashlib, io, json
from PIL import Image
from src.documents.image_job import strip_images_metadata

def _jpeg_with_exif():
    im = Image.new("RGB", (40, 20), (200, 30, 30))
    exif = Image.Exif()
    exif[271] = "SecretCamera"      # Make
    exif[274] = 6                   # Orientation: rotate 90 CW to display
    exif[315] = "Hughes"            # Artist
    buf = io.BytesIO(); im.save(buf, format="JPEG", exif=exif)
    return buf.getvalue()

def test_strip_metadata_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "照片2026.jpg").write_bytes(_jpeg_with_exif())
    png = Image.new("RGBA", (10, 10), (0, 128, 255, 255))
    buf = io.BytesIO(); png.save(buf, format="PNG")
    (src / "图.png").write_bytes(buf.getvalue())
    (src / "坏图.jpg").write_bytes(b"not an image")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = strip_images_metadata(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["stripped_exif"] == 1
    with Image.open(out / "照片2026.jpg") as im:
        assert len(im.getexif()) == 0
        assert im.size == (20, 40)  # orientation applied before stripping
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["files"] if e["source"] == "照片2026.jpg"][0]
    assert entry["had_exif"] is True
    assert entry["output_sha256"] == hashlib.sha256(
        (out / "照片2026.jpg").read_bytes()).hexdigest()

def test_strip_metadata_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        strip_images_metadata(src, src / "out"); assert False
    except ValueError:
        pass
