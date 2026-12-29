"""Guard: archive zip real job (stdlib zipfile direct, no judgement)."""
import hashlib
import json
import zipfile

import pytest

from src.documents.archive_job import zip_folder


def test_zip_folder_real(tmp_path):
    src = tmp_path / "in"; (src / "子目录").mkdir(parents=True)
    (src / "报告.txt").write_text("你好 Jarvis", encoding="utf-8")
    (src / "子目录" / "data.bin").write_bytes(b"\x00\x01\x02" * 100)
    out = tmp_path / "交付.zip"
    m = zip_folder(src, out)
    assert m["job"] == "archive-zip" and m["archived"] == 2 and m["failed"] == 0
    with zipfile.ZipFile(out) as zf:
        assert zf.testzip() is None
        assert sorted(zf.namelist()) == ["子目录/data.bin", "报告.txt"]
        assert zf.read("报告.txt").decode("utf-8") == "你好 Jarvis"
    man = json.loads((tmp_path / "交付.zip.manifest.json").read_text())
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    entry = [e for e in man["files"] if e["source"] == "报告.txt"][0]
    assert entry["sha256"] == hashlib.sha256("你好 Jarvis".encode()).hexdigest()


def test_zip_rejects_bad_args(tmp_path):
    src = tmp_path / "in"; src.mkdir()
    with pytest.raises(ValueError):
        zip_folder(src, src / "out.zip")  # output inside source
    with pytest.raises(ValueError):
        zip_folder(tmp_path / "missing", tmp_path / "out.zip")
    with pytest.raises(ValueError):
        zip_folder(src, tmp_path / "out.rar")
