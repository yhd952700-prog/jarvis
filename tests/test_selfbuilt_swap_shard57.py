import hashlib
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/documents/archive_job.py"


def test_archive_zip_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "_atomic_write(out" in text
    assert "mkstemp" not in text
    assert "tempfile" not in text
    assert ".replace(out)" not in text


def test_archive_zip_contents_manifest_and_perm_preserved(tmp_path):
    from src.documents.archive_job import zip_folder

    src = tmp_path / "src"
    (src / "sub").mkdir(parents=True)
    (src / "a.txt").write_text("甲", encoding="utf-8")
    (src / "sub" / "b.bin").write_bytes(b"\x00\xff")
    out = tmp_path / "out.zip"
    manifest = zip_folder(src, out)
    assert manifest["archived"] == 2
    assert manifest["failed"] == 0
    body = out.read_bytes()
    assert manifest["output_sha256"] == hashlib.sha256(body).hexdigest()
    with zipfile.ZipFile(out) as zf:
        assert sorted(zf.namelist()) == ["a.txt", "sub/b.bin"]
        assert zf.read("a.txt").decode("utf-8") == "甲"
        assert zf.read("sub/b.bin") == b"\x00\xff"
    assert Path(str(out) + ".manifest.json").is_file()
    os.chmod(out, 0o644)
    zip_folder(src, out)
    assert out.stat().st_mode & 0o777 == 0o644
