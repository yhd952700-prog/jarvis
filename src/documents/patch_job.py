"""Real job: export a folder of .patch/.diff files to a CSV inventory.

Wiring, not an applier: stdlib ``re`` (PSF licence) counts files, hunks
and added/removed lines only. Diff body lines are never exported, so
code or secrets inside a patch cannot reach the CSV or manifest; only
the old/new paths from ---/+++ headers are listed. A bad file is
recorded failed (exception class only); never aborts. Local only.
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
from typing import Any, Dict, List, Optional

MAX_FILES = 500
FIELDS = ["source", "old_path", "new_path", "change", "hunks",
          "added_lines", "removed_lines"]
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@")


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
    rows: List[Dict[str, str]] = []
    cur: Optional[Dict[str, Any]] = None
    in_hunk = False
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("diff --git "):
            if cur is not None:
                rows.append(cur)
            cur = {"old_path": "", "new_path": "", "hunks": 0,
                   "added_lines": 0, "removed_lines": 0}
            in_hunk = False
        elif line.startswith("--- "):
            if cur is None:
                cur = {"old_path": "", "new_path": "", "hunks": 0,
                       "added_lines": 0, "removed_lines": 0}
            cur["old_path"] = _clean_path(line[4:])
            in_hunk = False
        elif line.startswith("+++ "):
            if cur is None:
                raise ValueError("patch +++ without ---")
            cur["new_path"] = _clean_path(line[4:])
            in_hunk = False
        elif _HUNK.match(line):
            if cur is None:
                raise ValueError("patch hunk without file header")
            cur["hunks"] += 1
            in_hunk = True
        elif in_hunk and cur is not None:
            if line.startswith("+"):
                cur["added_lines"] += 1
            elif line.startswith("-"):
                cur["removed_lines"] += 1
    if cur is not None:
        rows.append(cur)
    rows = [r for r in rows if r["hunks"] > 0]
    if not rows:
        raise ValueError("no patch hunks")
    out: List[Dict[str, str]] = []
    for r in rows:
        if not r["old_path"] and r["new_path"]:
            change = "added"
        elif r["old_path"] and not r["new_path"]:
            change = "deleted"
        elif r["old_path"] != r["new_path"]:
            change = "renamed"
        else:
            change = "modified"
        out.append({"old_path": r["old_path"], "new_path": r["new_path"],
                    "change": change, "hunks": str(r["hunks"]),
                    "added_lines": str(r["added_lines"]),
                    "removed_lines": str(r["removed_lines"])})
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
        raw = path.read_bytes()
        try:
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
