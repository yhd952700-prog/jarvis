"""Real job: export a folder of .ris (RIS citation) files to a CSV inventory.

Wiring, not a new parser: RIS parsing goes directly through rispy
(MIT, declared in pyproject.toml and NOTICE.md; no code copied) --
the hand-rolled TY/DO/UR regex counter it replaces.
Counts only: entries by TY type (JOUR/BOOK/CONF), DOI (DO) / URL (UR)
field presence. Authors, titles, venues and DOI/URL values are never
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
    import rispy

    text = raw.decode("utf-8", errors="strict")
    records = rispy.loads(text)
    types = [str(r.get("type_of_reference", "")).upper() for r in records]
    if not records or not any(types):
        raise ValueError("not ris")
    return {
        "entry_count": str(len(records)),
        "journal_count": str(types.count("JOUR")),
        "book_count": str(types.count("BOOK")),
        "conference_count": str(types.count("CONF")),
        "has_doi": "true" if any(r.get("doi") for r in records) else "false",
        "has_url": "true" if any(r.get("urls") for r in records) else "false",
    }


def export_ris_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".ris":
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
        "job": "ris-to-csv",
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
