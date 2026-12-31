"""repay4-next4: documents jobs must not hand-roll atomic writes.

85 identical _atomic_write copies in src/documents duplicated the sole
authority src.common.atomic_write.atomic_write_bytes (fsync, parent
mkdir, permission preservation, StorageWriteError). Delete the copies.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_no_handrolled_atomic_write_in_documents():
    offenders = []
    for p in sorted((ROOT / "src" / "documents").glob("*.py")):
        if "def _atomic_write" in p.read_text(encoding="utf-8"):
            offenders.append(p.name)
    assert offenders == []


def test_documents_use_atomic_authority():
    users = [
        p.name
        for p in sorted((ROOT / "src" / "documents").glob("*.py"))
        if "atomic_write_bytes as _atomic_write" in p.read_text(encoding="utf-8")
    ]
    assert len(users) >= 85


def test_adoc_job_real_run(tmp_path):
    from src.documents.adoc_job import export_adoc_csv

    src = tmp_path / "in"
    src.mkdir()
    (src / "a.adoc").write_text("= Title\n\n== Section\n\ntext\n", encoding="utf-8")
    out = tmp_path / "out" / "rows.csv"
    result = export_adoc_csv(src, out)
    assert out.exists()
    assert "a.adoc" in out.read_text(encoding="utf-8")
    assert result
