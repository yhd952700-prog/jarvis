"""Real job: export a folder of tar archives' member inventory to CSV.

Wiring, not a new parser: tar members are read directly via the
Python standard library ``tarfile`` module (PSF License, CPython
bundled), which also handles gzip/bzip2/xz compression. No code
copied, no new dependency, no self-built tar parser. Every member
becomes one CSV row (archive/member/type/size/mtime/mode/linkname);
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
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.common.atomic_write import atomic_write_bytes as _atomic_write

MAX_FILES = 500
MAX_MEMBERS = 100000
FIELDS = ["archive", "member", "type", "size", "mtime", "mode", "linkname"]
SUFFIXES = (".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz2",
            ".tar.xz", ".txz")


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


def _member_type(info: tarfile.TarInfo) -> str:
    if info.isdir():
        return "dir"
    if info.issym():
        return "symlink"
    if info.islnk():
        return "hardlink"
    if info.isfile():
        return "file"
    return "other"


def _mtime_iso(value: float) -> str:
    try:
        return datetime.fromtimestamp(
            value, tz=timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return ""


def _members(path: Path) -> Optional[List[Dict[str, Any]]]:
    rows: List[Dict[str, Any]] = []
    with tarfile.open(path, "r:*") as tf:
        for info in tf:
            rows.append({
                "member": info.name,
                "type": _member_type(info),
                "size": info.size,
                "mtime": _mtime_iso(info.mtime),
                "mode": oct(info.mode),
                "linkname": info.linkname or "",
            })
            if len(rows) > MAX_MEMBERS:
                break
    return rows


def export_tar_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Export every tar member in ``src_dir`` inventory to ``out_file``."""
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
        if not path.name.lower().endswith(SUFFIXES):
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
                            "error": "tar has no members"})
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
        "job": "tar-to-csv", "source_dir": str(src),
        "output": str(out), "output_sha256": _sha256(body),
        "output_bytes": len(body), "converted": converted,
        "members": len(records), "failed": failed,
        "skipped": skipped, "entries": entries,
    }
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False,
                             indent=2).encode("utf-8"))
    return manifest
