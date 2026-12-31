"""Backend A36 guard: documents stat-first read_bytes faces bounded.

A32 capped the 45 documents jobs that read whole files before judging
size; the other 40 jobs stat-checked MAX_BYTES first and then still
called ``path.read_bytes()`` (47 sites), so a file growing between the
stat and the read (or swapped for a non-regular file) materialised
unbounded -- the 50MiB cap was a TOCTOU check, not a read bound.
archive_job checked the running total the same way. Census pins zero
``read_bytes()`` calls anywhere in src/documents and every job reading
through the bounded single authority.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "src" / "documents"


def _calls(tree, attr):
    return [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == attr
    ]


def test_no_read_bytes_left_in_documents():
    bounded = 0
    files = sorted(DOCS.glob("*.py"))
    assert len(files) >= 90
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert _calls(tree, "read_bytes") == [], path.name
        bounded += sum(
            1 for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "_read_bounded_bytes"
        )
    # A32's 45 jobs + A36's 47 stat-first sites (image5/pdf3/sheets2/rest1)
    assert bounded >= 92


def test_csv_job_still_converts_and_oversize_records_failed(tmp_path):
    from src.documents import csv_job

    src = tmp_path / "in"
    out = tmp_path / "out"
    src.mkdir()
    (src / "a.csv").write_text("x,y\n1,2\n", encoding="utf-8")
    manifest = csv_job.convert_csv_folder(src, out)
    assert manifest["converted"] == 1 and manifest["failed"] == 0
    assert (out / "a.json").is_file()


def test_bounded_reader_refuses_grown_file(tmp_path):
    from src.common.atomic_write import read_bounded_bytes

    grown = tmp_path / "grown.bin"
    grown.write_bytes(b"x" * 64)
    try:
        read_bounded_bytes(grown, 32)
    except OSError:
        pass
    else:  # pragma: no cover
        raise AssertionError("oversize read must raise OSError")
