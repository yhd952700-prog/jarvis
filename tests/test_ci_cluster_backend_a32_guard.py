"""Backend A32: documents jobs read_bytes() faces bounded/stat-first.

42 documents jobs stat-check MAX_BYTES before read_bytes(); the other
45 read the whole file first and only judged len(raw) in _row, so one
oversize input materialised fully (OOM) before the cap fired.  Those
45 now read through read_bounded_bytes inside the per-file try, so an
oversize file is recorded failed, never aborts the export.
"""
import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_documents_read_bytes_faces_are_stat_guarded():
    found, bounded = [], 0
    for path in sorted((ROOT / "src" / "documents").glob("*_job.py")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if (isinstance(node.func, ast.Attribute)
                    and node.func.attr == "read_bytes"
                    and "st_size" not in text):
                found.append(f"{path.name}:{node.lineno}")
            if (isinstance(node.func, ast.Name)
                    and node.func.id == "_read_bounded_bytes"):
                bounded += 1
    assert found == [], found
    assert bounded >= 45, bounded


def test_read_bounded_bytes_caps(tmp_path):
    from src.common.atomic_write import read_bounded_bytes

    ok = tmp_path / "ok.bin"
    ok.write_bytes(b"abc")
    assert read_bounded_bytes(ok, 3) == b"abc"
    with pytest.raises(OSError):
        read_bounded_bytes(ok, 2)
    with pytest.raises(FileNotFoundError):
        read_bounded_bytes(tmp_path / "missing.bin", 3)


def test_oversize_document_recorded_failed_not_abort(tmp_path):
    from src.documents.m3u_job import export_m3u_csv

    src = tmp_path / "in"
    src.mkdir()
    big = src / "big.m3u"
    with open(big, "wb") as fh:
        fh.truncate(50 * 1024 * 1024 + 1)
    (src / "ok.m3u").write_text("#EXTM3U\n#EXTINF:10,Song\nsong.mp3\n", encoding="utf-8")
    manifest = export_m3u_csv(src, tmp_path / "out.csv")
    assert manifest["failed"] == 1
    assert manifest["converted"] == 1
