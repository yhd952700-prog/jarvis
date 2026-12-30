"""Real job: export a folder of .tcx fitness files to a CSV inventory.

Wiring, not a new parser: parsed via existing single exit
``src.common.xml_parse.parse_xml`` (lxml, BSD-3-Clause, already
declared; DOCTYPE/entity rejected fail-closed). Counts only:
activities, laps, trackpoints, presence flags, whitelisted sport.
Heart-rate values, coordinates and timestamps are never exported.
Bad file recorded failed, never aborts. Local only.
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
from src.common.xml_parse import parse_xml

MAX_FILES = 500
MAX_BYTES = 20 * 1024 * 1024
FIELDS = ["source", "activity_count", "lap_count",
          "trackpoint_count", "has_heart_rate", "has_position", "sport"]
SPORTS = {"Running", "Biking", "Swimming", "Walking", "Other"}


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


def _local(tag: Any) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _row(raw: bytes) -> Dict[str, str]:
    if len(raw) > MAX_BYTES:
        raise ValueError("too large")
    root = parse_xml(raw)
    if _local(root.tag) != "TrainingCenterDatabase":
        raise ValueError("not tcx")
    activities = laps = points = 0
    has_hr = has_pos = False
    sport = ""
    for elem in root.iter():
        name = _local(elem.tag)
        if name == "Activity":
            activities += 1
            raw_sport = elem.get("Sport") or ""
            if not sport:
                sport = raw_sport if raw_sport in SPORTS else "Other"
        elif name == "Lap":
            laps += 1
        elif name == "Trackpoint":
            points += 1
        elif name == "HeartRateBpm":
            has_hr = True
        elif name == "Position":
            has_pos = True
    if activities == 0 or points == 0:
        raise ValueError("empty tcx")
    return {"activity_count": str(activities),
            "lap_count": str(laps),
            "trackpoint_count": str(points),
            "has_heart_rate": "true" if has_hr else "false",
            "has_position": "true" if has_pos else "false",
            "sport": sport}


def export_tcx_csv(src_dir: Any, out_file: Any) -> Dict[str, Any]:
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
        if path.suffix.lower() != ".tcx":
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
        "job": "tcx-to-csv", "source_dir": str(src), "output": str(out),
        "output_sha256": _sha256(body), "output_bytes": len(body),
        "converted": converted, "entries_count": len(records),
        "failed": failed, "skipped": skipped, "entries": entries}
    _atomic_write(out.parent / "manifest.json",
                  json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    return manifest
