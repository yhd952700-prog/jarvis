"""Real job: export a folder of .cue sheets to a CSV inventory.

Wiring: stdlib only (PSF licence) minimal cue reader counts album
title/performer, track and file counts and first track title.
REM comments and FILE paths are never exported. A bad file is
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
from typing import Any, Dict, List

MAX_FILES = 500
MAX_BYTES = 10 * 1024 * 1024
FIELDS = ["source", "title", "performer", "track_count", "file_count",
          "first_track_title"]
_QUOTED = re.compile(r'^\s*(TITLE|PERFORMER)\s+"([^"]*)"', re.I)
_TRACK = re.compile(r"^\s*TRACK\s+\d+\s+", re.I)
_FILE = re.compile(r"^\s*FILE\s+", re.I)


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
    text = raw.decode("utf-8-sig", errors="strict")
    title = performer = first_track = ""
    tracks = files = 0
    in_track = False
    for line in text.splitlines():
        if _FILE.match(line):
            files += 1
            continue
        if _TRACK.match(line):
            tracks += 1
            in_track = True
            continue
        m = _QUOTED.match(line)
        if m:
            key, val = m.group(1).upper(), m.group(2).strip()
            if key == "TITLE" and in_track and not first_track:
                first_track = val
            elif key == "TITLE" and not in_track and not title:
                title = val
            elif key == "PERFORMER" and not in_track and not performer:
                performer = val
    if tracks == 0 or files == 0:
        raise ValueError("not a cue sheet")
    return {"title": title, "performer": performer,
            "track_count": str(tracks), "file_count": str(files),
            "first_track_title": first_track}


def export_cue_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".cue":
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
        "job": "cue-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
