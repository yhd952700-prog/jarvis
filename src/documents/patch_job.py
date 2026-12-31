"""Real job: export a folder of .patch/.diff files to a CSV inventory.

Wiring, not an applier: unidiff (MIT, declared dependency) is the
single parsing authority counting files, hunks and added/removed
lines only; the hand-rolled regex/state machine is deleted. Diff body lines are never exported, so
code or secrets inside a patch cannot reach the CSV or manifest; only
the old/new paths from ---/+++ headers are listed. A bad file is
recorded failed (exception class only); never aborts. Local only.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List

from unidiff import PatchSet
from src.common.atomic_write import atomic_write_bytes as _atomic_write
from src.common.atomic_write import read_bounded_bytes as _read_bounded_bytes

MAX_FILES = 500
MAX_BYTES = 50 * 1024 * 1024
FIELDS = ["source", "old_path", "new_path", "change", "hunks",
          "added_lines", "removed_lines"]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _clean_path(raw: str) -> str:
    p = raw.strip().split("\t", 1)[0].strip()
    if p == "/dev/null":
        return ""
    for prefix in ("a/", "b/"):
        if p.startswith(prefix):
            return p[2:]
    return p


def _rows(raw: bytes) -> List[Dict[str, str]]:
    text = raw.decode("utf-8-sig", errors="strict")
    patch = PatchSet(text)
    out: List[Dict[str, str]] = []
    for f in patch:
        if len(f) == 0:
            continue
        old = _clean_path(f.source_file or "")
        new = _clean_path(f.target_file or "")
        if f.is_added_file or (not old and new):
            change, old = "added", ""
        elif f.is_removed_file or (old and not new):
            change, new = "deleted", ""
        elif old != new:
            change = "renamed"
        else:
            change = "modified"
        out.append({"old_path": old, "new_path": new, "change": change,
                    "hunks": str(len(f)), "added_lines": str(f.added),
                    "removed_lines": str(f.removed)})
    if not out:
        raise ValueError("no patch hunks")
    return out


def export_patch_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() not in (".patch", ".diff"):
            skipped += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ValueError("too large")
            raw = _read_bounded_bytes(path, MAX_BYTES)
            rows = _rows(raw)
        except Exception as exc:
            failed += 1
            entries.append({"source": rel, "status": "failed", "error": type(exc).__name__})
            continue
        converted += 1
        records.extend({"source": rel, **row} for row in rows)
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
        "job": "patch-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
