"""Real job: export a folder of .tex (LaTeX) files to CSV.

Wiring, not a new parser: structure counting with stdlib only (PSF).
Counts only: sections, subsections, figure/table/equation environments,
citations, title/author presence. Titles, authors, section headings,
citation keys and body text are never exported. Comments are stripped
before counting. Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "section_count",
    "subsection_count",
    "figure_count",
    "table_count",
    "equation_count",
    "citation_count",
    "has_title",
    "has_author",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        cut = len(line)
        for m in re.finditer(r"%", line):
            if m.start() == 0 or line[m.start() - 1] != "\\":
                cut = m.start()
                break
        out.append(line[:cut])
    return "\n".join(out)


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = _strip_comments(raw.decode("utf-8", errors="strict"))
    if "\\documentclass" not in text and "\\begin{document}" not in text:
        raise ValueError("not tex")

    def count(pat: str) -> str:
        return str(len(re.findall(pat, text)))

    return {
        "section_count": count(r"\\section\*?\s*\{"),
        "subsection_count": count(r"\\subsection\*?\s*\{"),
        "figure_count": count(r"\\begin\{figure\*?\}"),
        "table_count": count(r"\\begin\{table\*?\}"),
        "equation_count": count(r"\\begin\{equation\*?\}"),
        "citation_count": count(r"\\cite[a-zA-Z]*\s*(?:\[[^\]]*\])?\s*\{"),
        "has_title": "true" if re.search(r"\\title\s*\{", text) else "false",
        "has_author": "true" if re.search(r"\\author\s*\{", text) else "false",
    }


def export_tex_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in src.rglob("*") if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []
    records: List[Dict[str, str]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".tex":
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            row = _row(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.append({"source": rel, **row})
        entries.append(
            {
                "source": rel,
                "status": "converted",
                "source_sha256": _sha256(raw),
                "source_bytes": len(raw),
            }
        )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "tex-to-csv",
        "source_dir": str(src),
        "output": str(out),
        "output_sha256": _sha256(body),
        "output_bytes": len(body),
        "converted": converted,
        "entries_count": len(records),
        "failed": failed,
        "skipped": skipped,
        "entries": entries,
    }
    _atomic_write(
        out.parent / "manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    return manifest
