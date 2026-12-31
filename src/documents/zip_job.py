"""Real job: export a folder of ZIP archives' member inventory to CSV.

Wiring, not a new parser: ZIP members are read directly via the
Python standard library ``zipfile`` module (PSF License, CPython
bundled). No code copied, no new dependency, no self-built ZIP
parser. Every member becomes one CSV row
(archive/member/type/size/compressed_size/modified/mode);
``manifest.json`` beside the output records per-archive status and
SHA-256. Nothing is extracted and member contents are never
exported. A bad archive is recorded failed; it never aborts the
folder and never produces a fake row. Local files only, no network.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from src.common.atomic_write import atomic_write_bytes as _atomic_write

MAX_FILES = 500
MAX_MEMBERS = 100000
FIELDS = ["archive", "member", "type", "size", "compressed_size",
          "modified", "mode"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path):
    """Stream-hash a source archive; never load it whole into memory."""
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def _members(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            mode = (info.external_attr >> 16) & 0o7777
            rows.append({
                "member": info.filename,
                "type": "dir" if info.is_dir() else "file",
                "size": info.file_size,
                "compressed_size": info.compress_size,
                "modified": datetime(*info.date_time).isoformat(),
                "mode": oct(mode) if mode else "",
            })
            if len(rows) > MAX_MEMBERS:
                break
    return rows


def export_zip_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every ZIP member in ``src_dir`` inventory to ``out_file``."""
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
    records: List[Dict[str, Any]] = []
    converted = failed = skipped = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        if path.suffix.lower() != ".zip":
            skipped += 1
            continue
        source_sha256, source_bytes = _sha256_file(path)
        try:
            members = _members(path)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}"})
            continue
        if not members:
            failed += 1
            entries.append({"source": rel, "status": "failed",
                            "error": "zip has no members"})
            continue
        converted += 1
        for member in members:
            if len(records) >= MAX_MEMBERS:
                break
            record = {"archive": rel}
            record.update(member)
            records.append(record)
        entries.append({"source": rel, "status": "converted",
                        "members": len(members),
                        "source_sha256": source_sha256,
                        "source_bytes": source_bytes})

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    body = buffer.getvalue().encode("utf-8")
    _atomic_write(out, body)
    manifest: Dict[str, Any] = {
        "job": "zip-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "members": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
