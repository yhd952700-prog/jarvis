"""Real job: export a folder of .adoc (AsciiDoc) files to CSV.

Wiring, not a new parser: structure counting with stdlib only (PSF).
Counts only: title/section/subsection headings, list items, table and
code blocks, link/image macros, toc presence. Heading text, link targets,
image paths and body text are never exported. Comment lines are stripped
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
    "title_count",
    "section_count",
    "subsection_count",
    "list_item_count",
    "table_count",
    "code_block_count",
    "link_count",
    "image_count",
    "has_toc",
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


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    text = raw.decode("utf-8", errors="strict")
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("//")]
    body = "\n".join(lines)
    if not re.search(r"^=+\s+\S", body, re.M) and not re.search(r"^:[a-zA-Z][\w-]*:", body, re.M):
        raise ValueError("not adoc")

    def count(pat: str) -> str:
        return str(len(re.findall(pat, body, re.M)))

    table_marks = sum(1 for ln in lines if ln.strip() == "|===")
    return {
        "title_count": count(r"^=\s+\S"),
        "section_count": count(r"^==\s+\S"),
        "subsection_count": count(r"^===\s+\S"),
        "list_item_count": count(r"^(?:\*+|\.+|-)\s+\S"),
        "table_count": str(table_marks // 2),
        "code_block_count": count(r"^\[source[,\]]"),
        "link_count": count(r"\blink:[^\s\[]+\["),
        "image_count": count(r"\bimage::?[^\s\[]+\["),
        "has_toc": "true" if re.search(r"^:toc:", body, re.M) else "false",
    }


def export_adoc_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".adoc":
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
        "job": "adoc-to-csv",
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
