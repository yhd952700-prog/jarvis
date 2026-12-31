"""Backend A20 guard: last 14 documents jobs capped before whole read.

A19 capped 27 jobs and pinned the remaining 14 uncapped by count.
These were the entry/sha-first shapes (read before the per-file try,
entry carries source_sha256), qr (single input file), and archive
(delivery ZIP).  Now: the 12 folder jobs stat-check each source
against the house MAX_BYTES (50 MiB) before reading and record an
oversize file failed without loading it, normal files keep their
sha entry; qr raises ValueError before reading its list; archive
keeps the family total cap (MAX_TOTAL_BYTES, same 2 GiB as unzip)
as a cumulative stat check so a legit large delivery file still
packs, and the manifest hashes the in-memory ZIP instead of
re-reading the output whole.  No documents job is left with an
unbounded whole-file read.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "src" / "documents"
CAPPED_JOBS = (
    "calendar_merge", "convert", "csv", "image", "ini", "pdf",
    "plist", "sheets", "sqlite", "toml", "xml", "yaml",
)


def _text(name):
    return (DOCS / f"{name}_job.py").read_text(
        encoding="utf-8", errors="replace")


def test_folder_jobs_stat_check_before_every_read():
    for name in CAPPED_JOBS:
        text = _text(name)
        assert "MAX_BYTES = 50 * 1024 * 1024" in text, name
        checks = [i for i in range(len(text))
                  if text.startswith("path.stat().st_size > MAX_BYTES", i)]
        # Bounded-read authority spelling (stronger than the old
        # stat+read_bytes pair: the cap is enforced in the read).
        reads = [i for i in range(len(text))
                 if text.startswith(
                     "_read_bounded_bytes(path, MAX_BYTES)", i)]
        assert "path.read_bytes()" not in text, name
        assert len(checks) == len(reads) >= 1, name
        assert all(c < r for c, r in zip(checks, reads)), name


def test_qr_and_archive_caps():
    qr = _text("qr")
    assert "MAX_BYTES = 50 * 1024 * 1024" in qr
    assert qr.index("src.stat().st_size > MAX_BYTES") < qr.index(
        "read_bounded_text(src, MAX_BYTES")
    assert "src.read_text(" not in qr
    archive = _text("archive")
    assert "MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024" in archive
    assert archive.index(
        "total + size > MAX_TOTAL_BYTES") < archive.index(
            "_read_bounded_bytes(path, MAX_TOTAL_BYTES - total)")
    assert "path.read_bytes()" not in archive
    assert "out.read_bytes()" not in archive


def test_no_unbounded_documents_job_remains():
    # A19 definition: no MAX_BYTES yet a whole-file read.  Archive
    # carries MAX_TOTAL_BYTES, so no uncapped job remains.
    uncapped = sorted(
        p.name for p in DOCS.glob("*_job.py")
        if "MAX_BYTES" not in p.read_text(encoding="utf-8",
                                          errors="replace")
        and "MAX_TOTAL_BYTES" not in p.read_text(encoding="utf-8",
                                          errors="replace")
        and ("read_bytes()" in p.read_text(encoding="utf-8",
                                           errors="replace")
             or "read_text(" in p.read_text(encoding="utf-8",
                                            errors="replace")))
    assert uncapped == [], uncapped
