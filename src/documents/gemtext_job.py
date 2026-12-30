"""Real job: export a folder of .gmi/.gemini (Gemtext) files to CSV.

Wiring, not a new parser: line-type counting with stdlib only (PSF).
Counts only: #/##/### headings, => links, * list items, > quotes,
``` preformatted blocks, plain text lines. Preformatted content is not
counted as headings/links. Heading/link URL/label/quote/body text is
never exported. Bad file recorded failed, never aborts. Local only.
"""

from __future__ import annotations
import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = [
    "source",
    "heading1_count",
    "heading2_count",
    "heading3_count",
    "link_count",
    "list_count",
    "quote_count",
    "preformatted_count",
    "text_count",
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
    counts = {k: 0 for k in FIELDS[1:]}
    in_pre = False
    for line in text.splitlines():
        if line.startswith("```"):
            if not in_pre:
                counts["preformatted_count"] += 1
            in_pre = not in_pre
            continue
        if in_pre or not line.strip():
            continue
        if line.startswith("###"):
            counts["heading3_count"] += 1
        elif line.startswith("##"):
            counts["heading2_count"] += 1
        elif line.startswith("#"):
            counts["heading1_count"] += 1
        elif line.startswith("=>"):
            counts["link_count"] += 1
        elif line.startswith("* "):
            counts["list_count"] += 1
        elif line.startswith(">"):
            counts["quote_count"] += 1
        else:
            counts["text_count"] += 1
    if not (
        counts["heading1_count"]
        or counts["heading2_count"]
        or counts["heading3_count"]
        or counts["link_count"]
    ):
        raise ValueError("not gemtext")
    return {k: str(v) for k, v in counts.items()}


def export_gemtext_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() not in (".gmi", ".gemini"):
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
        "job": "gemtext-to-csv",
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
