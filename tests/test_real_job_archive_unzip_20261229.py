"""Guard: real archive unzip job (stdlib zipfile, zip-slip safe)."""
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from src.documents.archive_job import unzip_archive


def _make_zip(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("报告/一月.txt", "一月内容")
        zf.writestr("b.txt", "hello")
        zf.writestr("../evil.txt", "evil")
        zf.writestr("/abs.txt", "abs")


def test_unzip_extracts_and_blocks_traversal(tmp_path):
    src = tmp_path / "in.zip"
    _make_zip(src)
    out = tmp_path / "out"
    manifest = unzip_archive(src, out)
    assert manifest["job"] == "archive-unzip"
    assert manifest["extracted"] == 2
    assert manifest["blocked"] == 2
    assert (out / "报告" / "一月.txt").read_text(encoding="utf-8") == "一月内容"
    assert (out / "b.txt").read_text(encoding="utf-8") == "hello"
    assert not (tmp_path / "evil.txt").exists()
    saved = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert saved["extracted"] == 2
    entry = [e for e in saved["files"] if e["source"] == "b.txt"][0]
    assert entry["sha256"] == hashlib.sha256(b"hello").hexdigest()


def test_unzip_rejects_bad_inputs(tmp_path):
    with pytest.raises(ValueError):
        unzip_archive(tmp_path / "missing.zip", tmp_path / "out")
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"not a zip")
    with pytest.raises(ValueError):
        unzip_archive(bad, tmp_path / "out2")
    good = tmp_path / "good.zip"
    _make_zip(good)
    with pytest.raises(ValueError):
        unzip_archive(good, good)  # output is the archive itself
