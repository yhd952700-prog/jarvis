import hashlib
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/documents/sqlite_job.py"


def _make_db(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(directory / "a.db")
    con.execute("CREATE TABLE t (id INTEGER, name TEXT, blob BLOB)")
    con.executemany(
        "INSERT INTO t VALUES (?,?,?)",
        [(1, "甲", b"\x00\xff"), (2, None, None)],
    )
    con.commit()
    con.close()


def test_sqlite_csv_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    assert "atomic_write_bytes" in text
    assert "mkstemp" not in text
    assert "os.replace" not in text
    assert "tempfile" not in text


def test_sqlite_csv_symlink_safe_and_perm_preserved(tmp_path):
    from src.documents.sqlite_job import export_sqlite_csv

    src, out = tmp_path / "src", tmp_path / "out"
    _make_db(src)
    out.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    (out / "a__t.csv").symlink_to(victim)
    manifest = export_sqlite_csv(src, out)
    assert manifest["converted"] == 1
    assert victim.read_text(encoding="utf-8") == "keep"
    assert not (out / "a__t.csv").is_symlink()
    body = (out / "a__t.csv").read_bytes()
    assert body.startswith(b"id,name,blob\r\n")
    assert b"base64:AP8=" in body
    table = manifest["files"][0]["table_files"][0]
    assert table["output_sha256"] == hashlib.sha256(body).hexdigest()
    assert table["rows"] == 2
    os.chmod(out / "a__t.csv", 0o644)
    export_sqlite_csv(src, out)
    assert (out / "a__t.csv").stat().st_mode & 0o777 == 0o644
