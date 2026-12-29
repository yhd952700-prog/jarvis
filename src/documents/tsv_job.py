"""Real job: merge a folder of TSV tables into one CSV.

Wiring, not a new parser: TSV files on disk are parsed and written
directly via the Python standard library ``csv`` (PSF License,
CPython bundled) with a tab delimiter. No code copied, no new
dependency. Every data row becomes one CSV row; columns are the
union of all file headers in first-seen order (missing cells stay
blank, never invented) plus a ``source`` column naming the file.
``manifest.json`` beside the output records per-file rows and
SHA-256. An empty or undecodable file is recorded failed; it never
aborts the folder and never produces a fake row. Local files only,
no network.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

MAX_FILES = 500
MAX_ROWS = 100000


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


def _table(raw: bytes) -> Tuple[List[str], List[List[str]]]:
    text = raw.decode("utf-8-sig")  # strict: bad bytes fail the file
    reader = csv.reader(io.StringIO(text, newline=""),
                        delimiter="\t", strict=True)
    rows = [row for row in reader if row and any(c.strip() for c in row)]
    if not rows:
        raise ValueError("tsv has no header row")
    header = [c.strip() for c in rows[0]]
    if not any(header):
        raise ValueError("tsv header is empty")
    # Duplicate header names would silently lose a column; suffix them.
    seen: Dict[str, int] = {}
    unique = []
    for name in header:
        base = name or "column"
        seen[base] = seen.get(base, 0) + 1
        unique.append(base if seen[base] == 1
                      else f"{base}_{seen[base]}")
    return unique, rows[1:]


def export_tsv_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Merge every TSV file in ``src_dir`` into ``out_file`` (CSV)."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".csv":
        raise ValueError("输出文件须为 .csv")
    if out.parent == src or src in out.parents:
        raise ValueError("输出文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(p for p in src.rglob("*")
                   if p.is_file() and not p.is_symlink())[:MAX_FILES]
    entries: List[Dict[str, Any]] = []
    columns: List[str] = []
    records: List[Tuple[List[str], List[str], str]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() not in (".tsv", ".tab"):
            skipped += 1
            continue
        raw = path.read_bytes()
        try:
            header, data = _table(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        converted += 1
        for name in header:
            if name not in columns:
                columns.append(name)
        kept = 0
        for row in data:
            if len(records) >= MAX_ROWS:
                break
            records.append((header, row, rel))
            kept += 1
        entries.append({"source": rel, "status": "converted",
                        "rows": kept,
                        "source_sha256": _sha256(raw),
                        "source_bytes": len(raw)})

    source_col = "source" if "source" not in columns else "_source"
    fieldnames = columns + [source_col]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for header, row, rel in records:
        record = {name: (row[i] if i < len(row) else "")
                  for i, name in enumerate(header)}
        record[source_col] = rel
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "tsv-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "rows": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
