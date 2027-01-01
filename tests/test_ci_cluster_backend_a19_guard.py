"""Backend A19 guard: documents jobs stat-cap before whole-file read.

A18 capped the archive inventory jobs; 41 documents jobs still did
``path.read_bytes()`` with no size bound at all, while 45 siblings
already carry MAX_BYTES (50 MiB house cap).  The 27 jobs whose read
sits directly before their per-file ``try`` (plus markdown/text,
whose read was already inside it) now check ``path.stat().st_size``
against MAX_BYTES before reading, so an oversize source is recorded
failed and never loaded whole; the batch continues.  Backend A20 capped those 14 (archive by cumulative total cap);
the count pin now holds the uncapped surface at archive alone.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPPED_JOBS = (
    "bookmarks", "calendar", "cert", "contacts", "contacts_merge",
    "cron", "desktop", "env", "feeds", "geojson", "gpx", "har",
    "hosts", "json", "log", "mail", "mbox", "opml", "patch", "reg",
    "service", "shortcut", "subtitles", "tsv", "wav", "markdown",
    "text",
)
MAX_UNCAPPED_JOBS = 1


def _job_paths():
    return sorted((ROOT / "src" / "documents").glob("*_job.py"))


def test_capped_jobs_stat_check_before_read():
    for name in CAPPED_JOBS:
        path = ROOT / "src" / "documents" / f"{name}_job.py"
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "MAX_BYTES = 50 * 1024 * 1024" in text, name
        check = text.index("path.stat().st_size > MAX_BYTES")
        # Reads now go through the bounded-read authority
        # (read_bounded_bytes(path, MAX_BYTES)) after the stat
        # cap; a whole-file read_bytes must not come back.
        read = text.index("_read_bounded_bytes(path, MAX_BYTES)")
        assert check < read, name
        tree = ast.parse(text)
        reads = [node for node in ast.walk(tree)
                 if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute)
                 and node.func.attr == "read_bytes"]
        assert reads == [], name
        bounded = [node for node in ast.walk(tree)
                   if isinstance(node, ast.Call)
                   and isinstance(node.func, ast.Name)
                   and node.func.id == "_read_bounded_bytes"]
        assert len(bounded) == 1, name


def test_uncapped_documents_jobs_do_not_grow():
    uncapped = []
    for path in _job_paths():
        text = path.read_text(encoding="utf-8", errors="replace")
        if "MAX_BYTES" not in text and (
                "read_bytes()" in text or "read_text(" in text):
            uncapped.append(path.name)
    assert len(uncapped) <= MAX_UNCAPPED_JOBS, uncapped
