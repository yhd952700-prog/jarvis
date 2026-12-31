"""Real job: scan a folder for duplicate files, report only.

Wiring, not a new hasher: content identity goes directly through the
Python standard library ``hashlib`` SHA-256 (PSF License, part of
CPython; no code copied, no new dependency). Recursive, deterministic
order, symlinks not followed. The report groups files with identical
bytes and counts reclaimable bytes (every copy past the first).
Nothing is deleted or moved: deletion stays the owner's decision.
A file that cannot be read is recorded failed; it never aborts the
scan and never fakes a group.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

from src.documents.convert_job import _atomic_write

MAX_FILES = 10000
_CHUNK = 1024 * 1024


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan_duplicates(src_dir: Any, out_file: Any) -> Dict[str, Any]:
    """Group identical files under ``src_dir`` into ``out_file`` (.json)."""
    src = Path(src_dir).resolve()
    out = Path(out_file).resolve()
    if not src.is_dir():
        raise ValueError(f"源文件夹不存在：{src}")
    if out.suffix.lower() != ".json":
        raise ValueError("报告文件须为 .json")
    if out == src or src in out.parents:
        raise ValueError("报告文件不能在源文件夹里面")
    out.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(
        p for p in src.rglob("*") if p.is_file() and not p.is_symlink()
    )[:MAX_FILES]
    by_digest: Dict[str, List[Dict[str, Any]]] = {}
    failed_entries = []
    scanned = 0
    for path in paths:
        rel = path.relative_to(src).as_posix()
        try:
            digest = _sha256_file(path)
            size = path.stat().st_size
        except Exception as exc:  # unreadable: record, never abort
            failed_entries.append({"source": rel, "status": "failed",
                                   "error": f"{type(exc).__name__}: {exc}"})
            continue
        scanned += 1
        by_digest.setdefault(digest, []).append({"file": rel, "bytes": size})

    groups = []
    duplicate_files = 0
    reclaimable = 0
    for digest in sorted(by_digest):
        members = sorted(by_digest[digest], key=lambda m: m["file"])
        if len(members) < 2:
            continue
        size = members[0]["bytes"]
        duplicate_files += len(members)
        reclaimable += size * (len(members) - 1)
        groups.append({"sha256": digest, "bytes": size,
                       "count": len(members),
                       "files": [m["file"] for m in members]})
    groups.sort(key=lambda g: (-g["bytes"] * (g["count"] - 1), g["sha256"]))

    manifest: Dict[str, Any] = {
        "job": "files-duplicates",
        "source_dir": str(src), "output": str(out),
        "scanned": scanned, "failed": len(failed_entries),
        "duplicate_groups": len(groups),
        "duplicate_files": duplicate_files,
        "reclaimable_bytes": reclaimable,
        "groups": groups, "failed_files": failed_entries,
    }
    _atomic_write(out, json.dumps(manifest, ensure_ascii=False,
                                  indent=2).encode("utf-8"))
    return manifest
