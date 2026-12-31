"""Real job: export a folder of .enw (EndNote tagged) files to a CSV inventory.

Wiring, not a new parser: bibliography-io 0.6 (MIT, declared in
pyproject) load_enl parses EndNote tagged records; counts only:
entries by %0 type (Journal Article/Book/Conference Proceedings),
DOI (%R) / URL (%U) field presence. Authors, titles, venues and
DOI/URL values are never exported. Bad file recorded failed, never
aborts. Local only.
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
FIELDS = [
    "source",
    "entry_count",
    "journal_count",
    "book_count",
    "conference_count",
    "has_doi",
    "has_url",
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    from bibliography_io.loaders.enl import load_enl

    text = raw.decode("utf-8", errors="strict")
    records = load_enl(text, normalize=False)
    types: List[str] = []
    has_doi = has_url = False
    for record in records:
        raw_types = record.get("0")
        if raw_types is None:
            raise ValueError("not enw")
        values = raw_types if isinstance(raw_types, list) else [raw_types]
        types.extend(str(v).strip().lower() for v in values)
        for tag in ("R", "U"):
            field = record.get(tag)
            field_values = field if isinstance(field, list) else [field]
            present = any(isinstance(v, str) and v.strip() for v in field_values)
            if tag == "R":
                has_doi = has_doi or present
            else:
                has_url = has_url or present
    if not types:
        raise ValueError("not enw")
    return {
        "entry_count": str(len(types)),
        "journal_count": str(types.count("journal article")),
        "book_count": str(types.count("book")),
        "conference_count": str(types.count("conference proceedings")),
        "has_doi": "true" if has_doi else "false",
        "has_url": "true" if has_url else "false",
    }


def export_enw_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".enw":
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
        "job": "enw-to-csv",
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
