"""Real job: export a folder of .bib (BibTeX) files to a CSV inventory.

Wiring, not a new parser: BibTeX parsing goes directly through
bibtexparser (MIT, declared in pyproject.toml and NOTICE.md; no code
copied) -- the hand-rolled regex counter it replaces counted
commented/fake entries and missed field spellings. Counts only:
entries by common type, DOI/URL field presence.
Citation keys, authors, titles, venues and DOI/URL values are never
exported. Bad file recorded failed, never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "entry_count", "article_count", "book_count",
          "inproceedings_count", "has_doi", "has_url"]
_NON_ENTRY = {"string", "preamble", "comment"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    import bibtexparser

    text = raw.decode("utf-8", errors="strict")
    library = bibtexparser.parse_string(text)
    entries = [e for e in library.entries
               if e.entry_type.lower() not in _NON_ENTRY]
    if not entries:
        raise ValueError("not bib")
    types = [e.entry_type.lower() for e in entries]
    fields = [{k.lower() for k in e.fields_dict} for e in entries]
    return {"entry_count": str(len(entries)),
            "article_count": str(types.count("article")),
            "book_count": str(types.count("book")),
            "inproceedings_count": str(types.count("inproceedings")),
            "has_doi": "true" if any("doi" in f for f in fields) else "false",
            "has_url": "true" if any("url" in f for f in fields) else "false"}


def export_bib_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".bib":
            skipped += 1
            continue
        try:
            raw = _read_bounded_bytes(path, MAX_BYTES)
            row = _row(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.append({"source": rel, **row})
        entries.append({"source": rel, "status": "converted",
                        "source_sha256": _sha256(raw), "source_bytes": len(raw)})
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "bib-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
