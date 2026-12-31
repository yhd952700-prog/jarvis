"""Guard: CSV list batch-generates QR PNGs (real job 5)."""
import hashlib
import json

import pytest
from PIL import Image

from src.documents.qr_job import batch_qr


def test_batch_qr_from_csv(tmp_path):
    src = tmp_path / "list.csv"
    src.write_text(
        "name,content\n官网,https://example.com\nWiFi,WIFI:T:WPA;S:home;;\n坏行,\n官网,https://example.org\n",
        encoding="utf-8")
    out = tmp_path / "qr"
    manifest = batch_qr(src, out)
    assert manifest["generated"] == 3
    assert manifest["failed"] == 1
    names = sorted(p.name for p in out.glob("*.png"))
    assert names == ["WiFi.png", "官网.png", "官网_2.png"]
    img = Image.open(out / "官网.png")
    assert img.format == "PNG" and img.size[0] > 100
    saved = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [f for f in saved["files"] if f["status"] == "generated"][0]
    body = (out / entry["output"]).read_bytes()
    assert hashlib.sha256(body).hexdigest() == entry["output_sha256"]


def test_batch_qr_rejects_missing_and_empty(tmp_path):
    with pytest.raises(ValueError):
        batch_qr(tmp_path / "nope.csv", tmp_path / "qr")
    src = tmp_path / "empty.csv"
    src.write_text("name,content\n", encoding="utf-8")
    with pytest.raises(ValueError):
        batch_qr(src, tmp_path / "qr2")
