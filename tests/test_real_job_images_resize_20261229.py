"""Guard: images resize real job (Pillow direct, no judgement layer)."""
import hashlib
import io
import json

import pytest
from PIL import Image

from src.documents.image_job import resize_images


def _img(fmt, size, color=(200, 30, 30)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format=fmt)
    return buf.getvalue()


def test_resize_folder_real(tmp_path):
    src = tmp_path / "in"; src.mkdir()
    (src / "big.png").write_bytes(_img("PNG", (800, 400)))
    (src / "small.jpg").write_bytes(_img("JPEG", (100, 50)))
    (src / "bad.png").write_bytes(b"not an image")
    (src / "note.txt").write_text("x")
    out = tmp_path / "out"
    m = resize_images(src, out, max_width=200)
    assert m["job"] == "images-resize" and m["converted"] == 2
    assert m["failed"] == 1 and m["skipped"] == 1
    with Image.open(out / "big.png") as im:
        assert im.size == (200, 100)
    with Image.open(out / "small.jpg") as im:
        assert im.size == (100, 50)  # never upscale
    man = json.loads((out / "manifest.json").read_text())
    entry = [e for e in man["files"] if e["source"] == "big.png"][0]
    body = (out / "big.png").read_bytes()
    assert entry["output_sha256"] == hashlib.sha256(body).hexdigest()
    assert entry["width"] == 800 and entry["out_width"] == 200


def test_resize_rejects_bad_args(tmp_path):
    src = tmp_path / "in"; src.mkdir()
    with pytest.raises(ValueError):
        resize_images(src, src / "out", max_width=200)
    with pytest.raises(ValueError):
        resize_images(src, tmp_path / "out", max_width=0)
    with pytest.raises(ValueError):
        resize_images(src, tmp_path / "out", max_width=True)
