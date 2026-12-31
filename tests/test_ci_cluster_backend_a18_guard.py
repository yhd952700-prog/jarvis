"""Backend A18 guard: archive inventory jobs never load whole archives.

zip/tar/epub jobs read each source archive whole into memory
(``path.read_bytes()``) only to hash it, and the epub job decompressed
``META-INF/container.xml`` / the OPF member unbounded -- a tiny EPUB
with a zip-bomb OPF member expands arbitrarily in memory.  Siblings
already cap (documents jobs MAX_BYTES 50 MiB, archive_job
MAX_TOTAL_BYTES on extraction).  Sources are now stream-hashed in
1 MiB chunks (large legit archives still inventory fine) and epub
container/OPF members are capped at MAX_MEMBER_BYTES by declared
``file_size`` before any decompression.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_JOBS = (
    "src/documents/zip_job.py",
    "src/documents/tar_job.py",
    "src/documents/epub_job.py",
)


def _calls(path, attr):
    tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    return [node.lineno for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == attr]


def test_archive_jobs_never_read_whole_source():
    offenders = {}
    for rel in ARCHIVE_JOBS:
        hits = _calls(ROOT / rel, "read_bytes")
        if hits:
            offenders[rel] = hits
    assert offenders == {}, offenders


def test_archive_jobs_stream_hash_and_epub_member_cap():
    for rel in ARCHIVE_JOBS:
        text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        assert "_sha256_file" in text, rel
        assert "handle.read(1024 * 1024)" in text, rel
    epub = (ROOT / "src/documents/epub_job.py").read_text(
        encoding="utf-8", errors="replace")
    assert "MAX_MEMBER_BYTES = 10 * 1024 * 1024" in epub
    assert "zf.getinfo(name).file_size > MAX_MEMBER_BYTES" in epub
    assert "_book(path)" in epub
